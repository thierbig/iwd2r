// Hit point rules (CRuleTables), the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. CRuleTables::GetStartingHitPoints (0x542FA0) reads the class
// levels of two CDerivedStats (CDerivedStats::GetClassLevel, 0x447990: the
// byte at 0x46 + class), the five hit point tables of CRuleTables (0x310
// HPWAR, 0x334 HPWIZ, 0x358 HPPRS, 0x37C HPROG, 0x3C4 HPMONK, through
// sub_542CB0 and sub_542B40) and, once per level, the game option "maximum
// hit points": g_pBaldurChitin (0x8CF6DC) -> m_pObjectGame (0x1C54) ->
// m_cOptions.m_bMaxHP (0x448A). The original's objects are zeroed blocks from
// its operator new with only those members filled in: the tables as
// tables.cpp builds them (our parse of the extracted 2DA text, laid out as
// the original's C2DArray), the class levels, and a CBaldurChitin and a
// CInfGame holding only the pointer and the option. The runner restores
// .data, and so g_pBaldurChitin, before every case. Ours gets the same:
// zeroed storage with only the tables constructed and our g_pBaldurChitin
// pointing at zeroed storage whose m_pObjectGame holds the option; it is put
// back to null when the case ends. Original objects are never freed.
//
// Calling conventions (objdump of the vanilla exe): __thiscall, called here
// through __fastcall pointers whose edx argument is unused.
// The engine headers' anonymous unions (C4201) and packed members (C4121)
// are as the original lays them out; the runner's warning level does not
// hold them.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "C2DArray.h"
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CDerivedStats.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CRuleTables.h"
#include "msvc_rand.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <initializer_list>
#include <iterator>
#include <new>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using Srand = void(__cdecl*)(unsigned int);
using Rand = int(__cdecl*)();
// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
// CString::CString(LPCSTR) (0x7FCC88): this in ecx, the text at [esp+4],
// ret 4.
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

// CRuleTables::GetStartingHitPoints(typeAI, oldDStats, newDStats, nCON)
// (0x542FA0): four stack arguments, `ret 0x10` at 0x542FDD; it reads only
// the second and third (CompleteCharacterAbilities' call at 0x6129EB pushes
// the CON byte as a dword). INT in eax.
using StartingHitPointsFn = int32_t(__fastcall*)(const void* self, void* edx, const void* typeAI,
    void* oldDStats, void* newDStats, uint32_t nCON);
constexpr uintptr_t kGetStartingHitPoints = 0x542FA0;
// CRuleTables::RollHitPoints (0x542A90): (nSides, nRolls, nLevel, nMinRoll,
// nModifier), `ret 0x14` at 0x542B30; ecx is never read or written. INT in
// eax. nSides 0 is asserted (CUtil::UtilAssert, 0x780C00) and divides by
// zero, so it is not an input.
using RollHitPointsFn = int32_t(__fastcall*)(const void* self, void* edx, int32_t nSides, int32_t nRolls,
    int32_t nLevel, int32_t nMinRoll, int32_t nModifier);
constexpr uintptr_t kRollHitPoints = 0x542A90;

// CRuleTables::sub_545EB0(BYTE nLevel, BYTE nIndex) (0x545EB0): returns a
// CResRef through the hidden pointer pushed first, `ret 0xc` at 0x545FCB; it
// writes the eight bytes itself (0x545FA4) and returns the pointer in eax.
// Reads only this+0x1858, the C2DArray m_tSpellAutomaticPicker.
using SpellPickFn = void*(__fastcall*)(const void* self, void* edx, void* result, uint32_t nLevel, uint32_t nIndex);
constexpr uintptr_t kSpellPick = 0x545EB0;
constexpr size_t kSpellPickerOffset = 0x1858;

// g_pBaldurChitin, CBaldurChitin::m_pObjectGame and CInfGame's
// m_cOptions.m_bMaxHP (sub_542B40 at 0x542C0E).
constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kMaxHpOffset = 0x448A;
// CInfGame::m_ruleTables runs from 0 to 0x1B58 (CInfGame.h).
constexpr size_t kRuleTablesSize = 0x1B58;
// The original C2DArray: m_pNamesX at 0x10, m_pNamesY 0x14, m_pArray 0x18,
// m_default 0x1C, m_nSizeX 0x20, m_nSizeY 0x22 (tables.cpp).
constexpr size_t kC2DArraySize = 0x24;
// CDerivedStats: the eleven class levels from 0x47 (GetClassLevel reads
// [this + class + 0x46]).
constexpr size_t kDerivedStatsSize = 0x100;
constexpr size_t kClassLevelsOffset = 0x47;

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<Srand>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<Rand>(static_cast<uintptr_t>(kVanillaRand))();
}

void* OriginalNew(size_t size)
{
    return reinterpret_cast<OriginalNewFn>(kOriginalNew)(size);
}

// A zeroed block from the original's operator new, leaked.
uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(OriginalNew(size));
    std::memset(at, 0, size);
    return at;
}

void OriginalCString(void* at, const std::string& text)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at, nullptr, text.c_str());
}

std::string ReadTable(const CaseContext& ctx, const char* name)
{
    if (ctx.tables.empty()) {
        throw std::runtime_error(std::string("no --tables folder for ") + name);
    }
    const std::string path = ctx.tables + "\\" + name;
    std::ifstream in(path, std::ios::binary);
    if (!in) {
        throw std::runtime_error("cannot read " + path + " (tools/oracle.py run extracts it)");
    }
    return std::string((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
}

// Our C2DArray's parse as plain data, read directly.
struct Members : C2DArray {
    static const CString* NamesX(const C2DArray& t) { return t.*(&Members::m_pNamesX); }
    static const CString* NamesY(const C2DArray& t) { return t.*(&Members::m_pNamesY); }
    static const CString* Cells(const C2DArray& t) { return t.*(&Members::m_pArray); }
    static const CString& Default(const C2DArray& t) { return t.*(&Members::m_default); }
    static int SizeX(const C2DArray& t) { return t.*(&Members::m_nSizeX); }
    static int SizeY(const C2DArray& t) { return t.*(&Members::m_nSizeY); }
};

// new CString[n] as the original lays it out: the count, then n strings.
uint32_t OriginalStringArray(const CString* texts, int count)
{
    auto* block = static_cast<uint32_t*>(OriginalNew(4 + 4 * static_cast<size_t>(count)));
    block[0] = static_cast<uint32_t>(count);
    for (int i = 0; i < count; ++i) {
        OriginalCString(&block[1 + i], static_cast<const char*>(texts[i]));
    }
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(block + 1));
}

// Fills the original C2DArray at `at` (zeroed) with what our parse made.
void FillOriginalTable(uint8_t* at, const C2DArray& ours)
{
    const int sizeX = Members::SizeX(ours);
    const int sizeY = Members::SizeY(ours);
    const uint32_t namesX = OriginalStringArray(Members::NamesX(ours), sizeX);
    const uint32_t namesY = OriginalStringArray(Members::NamesY(ours), sizeY);
    const uint32_t cells = OriginalStringArray(Members::Cells(ours), sizeX * sizeY);
    std::memcpy(at + 0x10, &namesX, 4);
    std::memcpy(at + 0x14, &namesY, 4);
    std::memcpy(at + 0x18, &cells, 4);
    OriginalCString(at + 0x1C, static_cast<const char*>(Members::Default(ours)));
    const int16_t x = static_cast<int16_t>(sizeX);
    const int16_t y = static_cast<int16_t>(sizeY);
    std::memcpy(at + 0x20, &x, 2);
    std::memcpy(at + 0x22, &y, 2);
}

// The hit point tables sub_542CB0 picks, by member and offset.
struct HitPointTable {
    const char* name;
    C2DArray CRuleTables::*member;
    size_t offset;
};
const HitPointTable kHitPointTables[] = {
    { "HPWAR.2DA", &CRuleTables::m_tHitPointsWarrior, 0x310 },
    { "HPWIZ.2DA", &CRuleTables::m_tHitPointsWizard, 0x334 },
    { "HPPRS.2DA", &CRuleTables::m_tHitPointsPriest, 0x358 },
    { "HPROG.2DA", &CRuleTables::m_tHitPointsRogue, 0x37C },
    { "HPMONK.2DA", &CRuleTables::m_tHitPointsMonk, 0x3C4 },
};

struct Fixture {
    CRuleTables* ours = nullptr;
    const uint8_t* original = nullptr;
    uint8_t* originalGame = nullptr; // the original CInfGame g_pBaldurChitin reaches
    CInfGame* oursGame = nullptr;
};

// Both sides' rule tables with the hit point tables loaded, and both
// g_pBaldurChitin pointing at a game whose options say bMaxHP. Ours is never
// freed: CRuleTables' destructor would destroy members never constructed.
Fixture MakeFixture(CaseContext& ctx)
{
    Fixture f;
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CRuleTables)));
    std::memset(storage, 0, sizeof(CRuleTables));
    f.ours = reinterpret_cast<CRuleTables*>(storage);
    for (const HitPointTable& table : kHitPointTables) {
        C2DArray* member = new (&(f.ours->*table.member)) C2DArray();
        member->LoadText(CString(ReadTable(ctx, table.name).c_str()));
    }

    auto* chitin = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    auto* game = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(game, 0, sizeof(CInfGame));
    f.oursGame = reinterpret_cast<CInfGame*>(game);
    reinterpret_cast<CBaldurChitin*>(chitin)->m_pObjectGame = f.oursGame;
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitin);

    ctx.SetInputs("building the original's CRuleTables and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        uint8_t* rules = OriginalBlock(kRuleTablesSize);
        for (const HitPointTable& table : kHitPointTables) {
            uint8_t* at = rules + table.offset;
            std::memset(at, 0, kC2DArraySize);
            FillOriginalTable(at, f.ours->*table.member);
        }
        f.original = rules;
        uint8_t* originalChitin = OriginalBlock(kObjectGameOffset + 4);
        f.originalGame = OriginalBlock(kMaxHpOffset + 4);
        const uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(f.originalGame));
        std::memcpy(originalChitin + kObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalChitin));
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
    });
    return f;
}

void SetMaxHp(Fixture& f, int32_t bMaxHp)
{
    std::memcpy(f.originalGame + kMaxHpOffset, &bMaxHp, 4);
    f.oursGame->m_cOptions.m_bMaxHP = bMaxHp;
}

// Puts our g_pBaldurChitin back when the case ends, however it ends.
struct OurChitinReset {
    ~OurChitinReset() { g_pBaldurChitin = nullptr; }
};

// Picks inputs and seeds from the run's --seed, apart from other streams by
// a salt.
struct Picks {
    Picks(uint64_t seed, uint64_t salt)
        : state(seed ^ salt)
        , bits(oracle::SplitMix64(&state))
    {
    }
    uint32_t Bits() { return *bits.Next(); }
    int32_t Between(int32_t lo, int32_t hi)
    {
        const uint32_t span = static_cast<uint32_t>(hi) - static_cast<uint32_t>(lo) + 1u;
        return static_cast<int32_t>(static_cast<uint32_t>(lo) + (span ? Bits() % span : Bits()));
    }

    uint64_t state;
    oracle::RandomGen<uint32_t> bits;
};

std::string Levels(const uint8_t (&levels)[CAIOBJECT_CLASS_MAX])
{
    std::string text = "[";
    for (int i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
        text += (i ? " " : "") + std::to_string(levels[i]);
    }
    return text + "]";
}

// One call on each side from srand(seed): the result and the rand value
// drawn after it.
void CompareStartingHitPoints(CaseContext& ctx, Fixture& f, const uint8_t (&oldLevels)[CAIOBJECT_CLASS_MAX],
    const uint8_t (&newLevels)[CAIOBJECT_CLASS_MAX], int32_t bMaxHp, unsigned int seed)
{
    ctx.SetInputs("srand(" + std::to_string(seed) + "), bMaxHP " + std::to_string(bMaxHp)
        + ", GetStartingHitPoints(old levels " + Levels(oldLevels) + ", new levels " + Levels(newLevels) + ")");
    SetMaxHp(f, bMaxHp);

    int32_t original = 0;
    int originalNext = 0;
    ctx.CallOriginal([&] {
        uint8_t* oldStats = OriginalBlock(kDerivedStatsSize);
        uint8_t* newStats = OriginalBlock(kDerivedStatsSize);
        std::memcpy(oldStats + kClassLevelsOffset, oldLevels, CAIOBJECT_CLASS_MAX);
        std::memcpy(newStats + kClassLevelsOffset, newLevels, CAIOBJECT_CLASS_MAX);
        const uint8_t* typeAI = OriginalBlock(0x40);
        OriginalSrand(seed);
        original = reinterpret_cast<StartingHitPointsFn>(kGetStartingHitPoints)(f.original, nullptr, typeAI,
            oldStats, newStats, 10);
        originalNext = OriginalRand();
    });

    CDerivedStats oldDStats;
    CDerivedStats newDStats;
    for (int i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
        oldDStats.m_nClassLevels[i] = oldLevels[i];
        newDStats.m_nClassLevels[i] = newLevels[i];
    }
    CAIObjectType typeAI;
    iwd2r_srand(seed);
    const int32_t ours = f.ours->GetStartingHitPoints(typeAI, oldDStats, newDStats, 10);
    const int oursNext = iwd2r_rand();

    ctx.CountInputs(1);
    oracle::Compare(ctx, original, ours);
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", the following rand");
    oracle::Compare(ctx, originalNext, oursNext);
    ctx.SetInputs(inputs);
}

// CRuleTables::GetStartingHitPoints (0x542FA0) with the game's hit point
// tables: every class 1-11 alone at every level 1-30 from level 0, with
// maximum hit points off and on; then --iterations random multiclass level
// sets, each from random lower old levels.
void StartingHitPoints(CaseContext& ctx)
{
    OurChitinReset reset;
    Fixture f = MakeFixture(ctx);
    Picks picks(ctx.seed, 0x5374617274485000ull); // "StartHP"
    for (int nClass = 1; nClass <= CAIOBJECT_CLASS_MAX; ++nClass) {
        for (int level = 1; level <= 30; ++level) {
            uint8_t oldLevels[CAIOBJECT_CLASS_MAX] = {};
            uint8_t newLevels[CAIOBJECT_CLASS_MAX] = {};
            newLevels[nClass - 1] = static_cast<uint8_t>(level);
            for (const int32_t bMaxHp : { 0, 1 }) {
                CompareStartingHitPoints(ctx, f, oldLevels, newLevels, bMaxHp, picks.Bits());
            }
        }
    }
    for (int i = 0; i < ctx.iterations; ++i) {
        uint8_t oldLevels[CAIOBJECT_CLASS_MAX] = {};
        uint8_t newLevels[CAIOBJECT_CLASS_MAX] = {};
        const int classes = picks.Between(1, 3);
        for (int c = 0; c < classes; ++c) {
            const int index = picks.Between(0, CAIOBJECT_CLASS_MAX - 1);
            newLevels[index] = static_cast<uint8_t>(picks.Between(1, 30));
            oldLevels[index] = static_cast<uint8_t>(picks.Between(0, newLevels[index]));
        }
        CompareStartingHitPoints(ctx, f, oldLevels, newLevels, picks.Between(0, 1), picks.Bits());
    }
}

std::string Args(std::initializer_list<int32_t> values)
{
    std::string text;
    for (const int32_t v : values) {
        text += (text.empty() ? "" : ", ") + std::to_string(v);
    }
    return text;
}

// CRuleTables::RollHitPoints (0x542A90): nSides 1, 2, 3, 4, 6, 8, 10, 12, 20
// and 100 by nRolls -1, 0, 1, 2, 5 and 20 by nLevel 0, 1, 2 and 30 by
// nMinRoll 0, 1, 4 and 21 by nModifier -3, 0 and 5, then --iterations random
// tuples, each from its own srand seed; the result and the following rand
// value. Neither side reads `this`; the original gets a zeroed block.
void RollHitPoints(CaseContext& ctx)
{
    const uint8_t* original = nullptr;
    ctx.CallOriginal([&] { original = OriginalBlock(kRuleTablesSize); });
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CRuleTables)));
    std::memset(storage, 0, sizeof(CRuleTables));
    const CRuleTables* ours = reinterpret_cast<const CRuleTables*>(storage);

    Picks picks(ctx.seed, 0x526F6C6C48500000ull); // "RollHP"
    auto check = [&](int32_t sides, int32_t rolls, int32_t level, int32_t minRoll, int32_t modifier) {
        const unsigned int seed = picks.Bits();
        ctx.SetInputs("srand(" + std::to_string(seed) + "), RollHitPoints("
            + Args({ sides, rolls, level, minRoll, modifier }) + ")");
        int32_t originalResult = 0;
        int originalNext = 0;
        ctx.CallOriginal([&] {
            OriginalSrand(seed);
            originalResult = reinterpret_cast<RollHitPointsFn>(kRollHitPoints)(original, nullptr, sides, rolls,
                level, minRoll, modifier);
            originalNext = OriginalRand();
        });
        iwd2r_srand(seed);
        const int32_t oursResult = ours->RollHitPoints(sides, rolls, level, minRoll, modifier);
        const int oursNext = iwd2r_rand();
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
        const std::string inputs = ctx.Inputs();
        ctx.SetInputs(inputs + ", the following rand");
        oracle::Compare(ctx, originalNext, oursNext);
    };
    for (const int32_t sides : { 1, 2, 3, 4, 6, 8, 10, 12, 20, 100 }) {
        for (const int32_t rolls : { -1, 0, 1, 2, 5, 20 }) {
            for (const int32_t level : { 0, 1, 2, 30 }) {
                for (const int32_t minRoll : { 0, 1, 4, 21 }) {
                    for (const int32_t modifier : { -3, 0, 5 }) {
                        check(sides, rolls, level, minRoll, modifier);
                    }
                }
            }
        }
    }
    for (int i = 0; i < ctx.iterations; ++i) {
        const int32_t sides = picks.Between(1, 100);
        const int32_t rolls = picks.Between(-2, 40);
        const int32_t level = picks.Between(-1, 40);
        const int32_t minRoll = picks.Between(-2, 101);
        check(sides, rolls, level, minRoll, picks.Between(-10, 10));
    }
    ::operator delete(storage);
}

std::string ResRefText(const uint8_t* bytes)
{
    std::string text;
    for (int i = 0; i < 8; ++i) {
        char hex[4];
        std::snprintf(hex, sizeof(hex), "%02X", bytes[i]);
        text += hex;
    }
    return text;
}

// CRuleTables::sub_545EB0 (0x545EB0), the automatic spell picker's lookup,
// with the game's SPLAUTOP.2DA: every nLevel and nIndex byte (the level
// clamped to the nine columns, the index past the rows reading the default).
// Both sides' rule tables hold only that table; the eight bytes of the
// CResRef are compared.
void SpellAutomaticPicker(CaseContext& ctx)
{
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CRuleTables)));
    std::memset(storage, 0, sizeof(CRuleTables));
    auto* ours = reinterpret_cast<CRuleTables*>(storage);
    new (&ours->m_tSpellAutomaticPicker) C2DArray();
    ours->m_tSpellAutomaticPicker.LoadText(CString(ReadTable(ctx, "SPLAUTOP.2DA").c_str()));

    const uint8_t* original = nullptr;
    ctx.SetInputs("building the original's CRuleTables");
    ctx.CallOriginal([&] {
        uint8_t* rules = OriginalBlock(kRuleTablesSize);
        FillOriginalTable(rules + kSpellPickerOffset, ours->m_tSpellAutomaticPicker);
        original = rules;
    });

    for (uint32_t level = 0; level <= 255; ++level) {
        for (uint32_t index = 0; index <= 255; ++index) {
            ctx.SetInputs("sub_545EB0(" + std::to_string(level) + ", " + std::to_string(index) + ")");
            uint8_t originalBytes[8] = {};
            ctx.CallOriginal([&] {
                reinterpret_cast<SpellPickFn>(kSpellPick)(original, nullptr, originalBytes, level, index);
            });
            const CResRef result = ours->sub_545EB0(static_cast<BYTE>(level), static_cast<BYTE>(index));
            uint8_t oursBytes[8];
            std::memcpy(oursBytes, result.GetResRef(), 8);
            ctx.CountInputs(1);
            const std::string a = ResRefText(originalBytes);
            const std::string b = ResRefText(oursBytes);
            if (a != b) {
                ctx.Fail(ctx.Inputs(), a, b);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// rules/check_limits

// CDerivedStats::CheckLimits() (0x4468F0), plain ret at 0x446DC9: clamps the
// fields below in place. Fixture (R10b): the original's side is a zeroed
// block from its operator new, large enough for the last field read
// (0x153); ours is a CDerivedStats from our constructor. Every field the
// function reads is set on both sides by offset there and by name here, and
// compared after the call.
using CheckLimitsFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kCheckLimits = 0x4468F0;
constexpr size_t kDerivedStatsBlock = 0x200;

struct LimitField {
    const char* name;
    size_t offset;
    int size; // 1, 2 or 4 bytes
};

const LimitField kLimitFields[] = {
    { "generalState", 0x0, 4 },
    { "maxHitPoints", 0x4, 2 },
    { "acCrushing", 0xE, 2 },
    { "acMissile", 0x10, 2 },
    { "acPiercing", 0x12, 2 },
    { "acSlashing", 0x14, 2 },
    { "thac0", 0x18, 2 },
    { "attacks", 0x1A, 2 },
    { "saveFortitude", 0x1C, 2 },
    { "saveReflex", 0x1E, 2 },
    { "saveWill", 0x20, 2 },
    { "fatigue", 0x38, 2 },
    { "intoxication", 0x3A, 2 },
    { "luck", 0x3C, 2 },
    { "level", 0x46, 1 },
    { "str", 0x54, 2 },
    { "int", 0x56, 2 },
    { "wis", 0x58, 2 },
    { "dex", 0x5A, 2 },
    { "con", 0x5C, 2 },
    { "chr", 0x5E, 2 },
    { "xpValue", 0x60, 4 },
    { "xp", 0x64, 4 },
    { "gold", 0x68, 4 },
    { "moraleBreak", 0x6C, 4 },
    { "moraleRecovery", 0x70, 4 },
    { "reputation", 0x74, 2 },
    { "damageBonus", 0x86, 2 },
    { "spellFailureArcane", 0x88, 2 },
    { "spellFailureDivine", 0x8A, 2 },
    { "durationMage", 0x8C, 2 },
    { "durationPriest", 0x8E, 2 },
    { "turnUndead", 0x90, 2 },
    { "backstab", 0x92, 2 },
    { "layOnHands", 0x94, 2 },
    { "translucent", 0xB2, 2 },
    { "skill6", 0x14A, 1 },
    { "skill9", 0x14D, 1 },
    { "skill10", 0x14E, 1 },
    { "skill11", 0x14F, 1 },
    { "skill12", 0x150, 1 },
    { "skill14", 0x152, 1 },
    { "skill15", 0x153, 1 },
};
constexpr size_t kLimitFieldCount = sizeof(kLimitFields) / sizeof(kLimitFields[0]);

// Our field i, as the bits of its type, through a reference to it.
template <typename F>
void OurLimitField(CDerivedStats& stats, size_t i, F f)
{
    switch (i) {
    case 0:
        f(stats.m_generalState);
        break;
    case 1:
        f(stats.m_nMaxHitPoints);
        break;
    case 2:
        f(stats.m_nACCrushingMod);
        break;
    case 3:
        f(stats.m_nACMissileMod);
        break;
    case 4:
        f(stats.m_nACPiercingMod);
        break;
    case 5:
        f(stats.m_nACSlashingMod);
        break;
    case 6:
        f(stats.m_nTHAC0);
        break;
    case 7:
        f(stats.m_nNumberOfAttacks);
        break;
    case 8:
        f(stats.m_nSaveVSFortitude);
        break;
    case 9:
        f(stats.m_nSaveVSReflex);
        break;
    case 10:
        f(stats.m_nSaveVSWill);
        break;
    case 11:
        f(stats.m_nFatigue);
        break;
    case 12:
        f(stats.m_nIntoxication);
        break;
    case 13:
        f(stats.m_nLuck);
        break;
    case 14:
        f(stats.m_nLevel);
        break;
    case 15:
        f(stats.m_nSTR);
        break;
    case 16:
        f(stats.m_nINT);
        break;
    case 17:
        f(stats.m_nWIS);
        break;
    case 18:
        f(stats.m_nDEX);
        break;
    case 19:
        f(stats.m_nCON);
        break;
    case 20:
        f(stats.m_nCHR);
        break;
    case 21:
        f(stats.m_nXPValue);
        break;
    case 22:
        f(stats.m_nXP);
        break;
    case 23:
        f(stats.m_nGold);
        break;
    case 24:
        f(stats.m_nMoraleBreak);
        break;
    case 25:
        f(stats.m_nMoraleRecoveryTime);
        break;
    case 26:
        f(stats.m_nReputation);
        break;
    case 27:
        f(stats.m_nDamageBonus);
        break;
    case 28:
        f(stats.m_nSpellFailureArcane);
        break;
    case 29:
        f(stats.m_nSpellFailureDivine);
        break;
    case 30:
        f(stats.m_nSpellDurationModMage);
        break;
    case 31:
        f(stats.m_nSpellDurationModPriest);
        break;
    case 32:
        f(stats.m_nTurnUndeadLevel);
        break;
    case 33:
        f(stats.m_nBackstabDamageMultiplier);
        break;
    case 34:
        f(stats.m_nLayOnHandsAmount);
        break;
    case 35:
        f(stats.m_nTranslucent);
        break;
    case 36:
        f(stats.m_nSkills[6]);
        break;
    case 37:
        f(stats.m_nSkills[9]);
        break;
    case 38:
        f(stats.m_nSkills[10]);
        break;
    case 39:
        f(stats.m_nSkills[11]);
        break;
    case 40:
        f(stats.m_nSkills[12]);
        break;
    case 41:
        f(stats.m_nSkills[14]);
        break;
    case 42:
        f(stats.m_nSkills[15]);
        break;
    }
}

// The values a field is set to: the clamps' bounds and their neighbours,
// the sign boundaries and the type's extremes, then random bits.
uint32_t LimitValue(std::mt19937& rng, int size)
{
    static const int32_t kEdges[] = { 0, 1, -1, 2, 5, 9, 10, 11, 19, 20, 21, 39, 40, 41, 49, 50, 51, 99, 100, 101,
        127, 128, 199, 200, 201, 254, 255, 256, -20, -21, -40, -41, -128, -129, -255, -256, 0x7FFF, -0x8000,
        0x7FFFFFFF, static_cast<int32_t>(0x80000000), static_cast<int32_t>(0xFFFFFFFF),
        static_cast<int32_t>(0xFFFFFFFE) };
    uint32_t value = (rng() % 3 == 0) ? rng() : static_cast<uint32_t>(kEdges[rng() % (sizeof(kEdges) / sizeof(kEdges[0]))]);
    if (size == 1) {
        value &= 0xFF;
    } else if (size == 2) {
        value &= 0xFFFF;
    }
    return value;
}

void CheckLimitsCase(CaseContext& ctx)
{
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0x4468F0u));
    uint8_t* block = nullptr;
    ctx.CallOriginal([&] {
        block = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(kDerivedStatsBlock));
    });
    CDerivedStats ours;

    // A death state: the dead bit and others (0x800 and 0xFFFFFFFF).
    const int rounds = ctx.iterations < 200 ? 200 : ctx.iterations;
    for (int round = 0; round < rounds; ++round) {
        uint32_t values[kLimitFieldCount];
        std::string inputs = "round " + std::to_string(round) + ":";
        for (size_t i = 0; i < kLimitFieldCount; ++i) {
            values[i] = LimitValue(rng, kLimitFields[i].size);
            if (i == 0 && round % 4 == 0) {
                values[i] |= 0x800;
            }
            inputs += std::string(" ") + kLimitFields[i].name + "=" + std::to_string(values[i]);
        }
        ctx.SetInputs(inputs);

        uint32_t original[kLimitFieldCount];
        ctx.CallOriginal([&] {
            std::memset(block, 0, kDerivedStatsBlock);
            for (size_t i = 0; i < kLimitFieldCount; ++i) {
                std::memcpy(block + kLimitFields[i].offset, &values[i], kLimitFields[i].size);
            }
            reinterpret_cast<CheckLimitsFn>(kCheckLimits)(block, nullptr);
            for (size_t i = 0; i < kLimitFieldCount; ++i) {
                original[i] = 0;
                std::memcpy(&original[i], block + kLimitFields[i].offset, kLimitFields[i].size);
            }
        });

        for (size_t i = 0; i < kLimitFieldCount; ++i) {
            OurLimitField(ours, i, [&](auto& field) {
                std::memcpy(&field, &values[i], sizeof(field));
            });
        }
        ours.CheckLimits();
        ctx.CountInputs(1);
        for (size_t i = 0; i < kLimitFieldCount; ++i) {
            uint32_t value = 0;
            OurLimitField(ours, i, [&](auto& field) {
                std::memcpy(&value, &field, sizeof(field));
            });
            if (!oracle::Compare(ctx, std::string(kLimitFields[i].name) + "=" + std::to_string(original[i]),
                    std::string(kLimitFields[i].name) + "=" + std::to_string(value))) {
                break;
            }
        }
    }
}

// The exe's CDerivedStats constructor zeroes the two 10-entry
// decrementing arrays at +0x328 and +0x378 (0x443CA3, 0x443CB9) and, after
// BonusInit, empties them again (0x4E7050 at 0x443FD5, 0x443FE0).  Our
// header declares both now (field_328/field_378, src/CDerivedStats.h:620-621)
// and our ctor zero-initializes them and calls ClearValue8Array on them at
// the same points (src/CDerivedStats.cpp:47-49), so the state is comparable;
// what keeps the case original-only is that nobody has written the ours-side
// half (construct a real CDerivedStats and compare the same 160 bytes).  It
// checks the original's contract, not a comparison, until that half exists.
//
// The fixture is the raw pre-construction bytes of the object: a full-size
// block from the original's operator new (0xE58 bytes, the exe's sizeof
// CDerivedStats -- m_disabledSpellTypes[3] ends at 0xE58), filled with a
// deterministic poison so a skipped region cannot pass by the luck of a
// zeroing allocator.  The ctor never reads pre-construction bytes, so the
// poison is safe to leave under every member it initializes.
constexpr uintptr_t kDStatsCtor = 0x443B30;
constexpr size_t kDStatsFullSize = 0xE58;
constexpr uintptr_t kDStatsSpellLevelVtable = 0x84852c;
constexpr size_t kDecrementingBegin = 0x328;
constexpr size_t kDecrementingEnd = 0x3C8;
using DStatsCtorFn = void(__fastcall*)(void* self, void* edx);

void DStatsCtorZeroesDecrementing(CaseContext& ctx)
{
    uint8_t* block = nullptr;
    ctx.CallOriginal([&] {
        block = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(kDStatsFullSize));
    });

    const int rounds = ctx.iterations < 8 ? 8 : ctx.iterations;
    for (int round = 0; round < rounds; ++round) {
        std::mt19937 poison(static_cast<uint32_t>(ctx.seed ^ (0xC0DEC7E5u + static_cast<uint32_t>(round))));
        for (size_t i = 0; i < kDStatsFullSize; ++i) {
            block[i] = static_cast<uint8_t>(0x01 + (poison() >> 24) % 0xFF);
        }
        ctx.SetInputs("round " + std::to_string(round));
        ctx.CallOriginal([&] {
            reinterpret_cast<DStatsCtorFn>(kDStatsCtor)(block, nullptr);
        });
        ctx.CountInputs(1);

        // The ctor ran: it installed the spell-level list vtable at +0x188.
        uintptr_t vtable = 0;
        std::memcpy(&vtable, block + 0x188, sizeof(vtable));
        if (!oracle::Compare(ctx, kDStatsSpellLevelVtable, vtable)) {
            break;
        }
        // The disagreement: both arrays are zero after construction, not
        // pre-construction garbage.
        for (size_t off = kDecrementingBegin; off < kDecrementingEnd; off += 4) {
            uint32_t value = 0;
            std::memcpy(&value, block + off, sizeof(value));
            if (!oracle::Compare(ctx, 0u, value)) {
                break;
            }
        }
    }
}

// ---------------------------------------------------------------------------
// rules/dstats_operator_assign, rules/dstats_bonus_init and
// rules/dstats_sum_sorcerer_wizard_levels share the fixture the ctor case
// above uses: the original's object is a full-size block (0xE58) from its
// operator new, constructed by its ctor (0x443B30), which is what makes the
// empty container sentinels the calls reach valid and installs the +0x188
// vtable. Ours is a real CDerivedStats whose ctor runs our BonusInit. The
// compared members are set by raw offset on the original and by name on ours;
// +0x188 (the vtable: ours points into our engine's table) and the container
// internals are never compared.

// CDerivedStats::operator= (0x445330): __thiscall, `ret 4` at 0x445E33; ecx
// is the destination, the source is the one stack argument.
using DStatsAssignFn = void(__fastcall*)(void* self, void* edx, const void* src);
constexpr uintptr_t kDStatsAssign = 0x445330;
// CDerivedStats::BonusInit (0x445E40): __thiscall, no arguments (plain `ret`
// at 0x446492).
using DStatsBonusInitFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kDStatsBonusInit = 0x445E40;
// CDerivedStats::SumSorcererWizardLevels (0x4478C0): __thiscall, no
// arguments. The exe sums into a 32-bit eax, but its only caller (0x571A60)
// reads al (`movzx di, al`), so BYTE is the honest return width here; a dword
// comparison would report a false mismatch for sums past 255.
using DStatsSumLevelsFn = uint8_t(__fastcall*)(const void* self, void* edx);
constexpr uintptr_t kDStatsSumLevels = 0x4478C0;

// CDerivedStats::m_classMask (+0x42) and the two 10-entry Value8 arrays
// (+0x328 and +0x378, ending at +0x3C8: kDecrementingBegin/kDecrementingEnd).
constexpr size_t kClassMaskOffset = 0x42;
constexpr size_t kValue8EntryCount = 10;
constexpr size_t kValue8ArrayBytes = kValue8EntryCount * 8;

uint32_t RawValue(const uint8_t* block, size_t offset, int size)
{
    uint32_t value = 0;
    std::memcpy(&value, block + offset, size);
    return value;
}

void StoreRawValue(uint8_t* block, size_t offset, int size, uint32_t value)
{
    std::memcpy(block + offset, &value, size);
}

// One round's values for the members the cases set by offset on the original
// and by name on ours: the kLimitFields scalars, the class mask, the eleven
// class-level bytes and the twenty Value8 entries (two dwords each).
struct StatsValues {
    uint32_t limit[kLimitFieldCount] = {};
    uint32_t classMask = 0;
    uint8_t levels[CAIOBJECT_CLASS_MAX] = {};
    uint32_t value8[2][kValue8EntryCount][2] = {};
};

void SetOriginalStats(uint8_t* block, const StatsValues& values)
{
    for (size_t i = 0; i < kLimitFieldCount; ++i) {
        StoreRawValue(block, kLimitFields[i].offset, kLimitFields[i].size, values.limit[i]);
    }
    StoreRawValue(block, kClassMaskOffset, 4, values.classMask);
    std::memcpy(block + kClassLevelsOffset, values.levels, CAIOBJECT_CLASS_MAX);
    for (size_t array = 0; array < 2; ++array) {
        for (size_t entry = 0; entry < kValue8EntryCount; ++entry) {
            const size_t at = kDecrementingBegin + array * kValue8ArrayBytes + entry * 8;
            StoreRawValue(block, at, 4, values.value8[array][entry][0]);
            StoreRawValue(block, at + 4, 4, values.value8[array][entry][1]);
        }
    }
}

CDerivedStatsValue8& OurValue8(CDerivedStats& stats, size_t array, size_t entry)
{
    return array == 0 ? stats.field_328[entry] : stats.field_378[entry];
}

void SetOursStats(CDerivedStats& stats, const StatsValues& values)
{
    for (size_t i = 0; i < kLimitFieldCount; ++i) {
        OurLimitField(stats, i, [&](auto& field) {
            std::memcpy(&field, &values.limit[i], sizeof(field));
        });
    }
    stats.m_classMask = values.classMask;
    std::memcpy(stats.m_nClassLevels, values.levels, CAIOBJECT_CLASS_MAX);
    for (size_t array = 0; array < 2; ++array) {
        for (size_t entry = 0; entry < kValue8EntryCount; ++entry) {
            CDerivedStatsValue8& value8 = OurValue8(stats, array, entry);
            value8.field_0 = values.value8[array][entry][0];
            value8.field_4 = values.value8[array][entry][1];
        }
    }
}

StatsValues ReadOriginalStats(const uint8_t* block)
{
    StatsValues values;
    for (size_t i = 0; i < kLimitFieldCount; ++i) {
        values.limit[i] = RawValue(block, kLimitFields[i].offset, kLimitFields[i].size);
    }
    values.classMask = RawValue(block, kClassMaskOffset, 4);
    std::memcpy(values.levels, block + kClassLevelsOffset, CAIOBJECT_CLASS_MAX);
    for (size_t array = 0; array < 2; ++array) {
        for (size_t entry = 0; entry < kValue8EntryCount; ++entry) {
            const size_t at = kDecrementingBegin + array * kValue8ArrayBytes + entry * 8;
            values.value8[array][entry][0] = RawValue(block, at, 4);
            values.value8[array][entry][1] = RawValue(block, at + 4, 4);
        }
    }
    return values;
}

StatsValues ReadOursStats(CDerivedStats& stats)
{
    StatsValues values;
    for (size_t i = 0; i < kLimitFieldCount; ++i) {
        OurLimitField(stats, i, [&](auto& field) {
            std::memcpy(&values.limit[i], &field, sizeof(field));
        });
    }
    values.classMask = stats.m_classMask;
    std::memcpy(values.levels, stats.m_nClassLevels, CAIOBJECT_CLASS_MAX);
    for (size_t array = 0; array < 2; ++array) {
        for (size_t entry = 0; entry < kValue8EntryCount; ++entry) {
            const CDerivedStatsValue8& value8 = OurValue8(stats, array, entry);
            values.value8[array][entry][0] = value8.field_0;
            values.value8[array][entry][1] = value8.field_4;
        }
    }
    return values;
}

// Compares the members the cases poison: kLimitFields by name, the class mask,
// the eleven level bytes and the twenty Value8 entries.
bool CompareStats(CaseContext& ctx, const StatsValues& original, const StatsValues& ours)
{
    for (size_t i = 0; i < kLimitFieldCount; ++i) {
        const std::string label = std::string(kLimitFields[i].name) + " = ";
        if (!oracle::Compare(ctx, label + std::to_string(original.limit[i]), label + std::to_string(ours.limit[i]))) {
            return false;
        }
    }
    if (!oracle::Compare(ctx, "classMask = " + std::to_string(original.classMask),
            "classMask = " + std::to_string(ours.classMask))) {
        return false;
    }
    for (size_t i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
        const std::string label = "m_nClassLevels[" + std::to_string(i) + "] = ";
        if (!oracle::Compare(ctx, label + std::to_string(original.levels[i]), label + std::to_string(ours.levels[i]))) {
            return false;
        }
    }
    for (size_t array = 0; array < 2; ++array) {
        for (size_t entry = 0; entry < kValue8EntryCount; ++entry) {
            for (size_t dword = 0; dword < 2; ++dword) {
                const std::string label = std::string("field_") + (array == 0 ? "328" : "378")
                    + "[" + std::to_string(entry) + "].field_" + (dword == 0 ? "0" : "4") + " = ";
                if (!oracle::Compare(ctx, label + std::to_string(original.value8[array][entry][dword]),
                        label + std::to_string(ours.value8[array][entry][dword]))) {
                    return false;
                }
            }
        }
    }
    return true;
}

// A nonzero edge value for a field of `size` bytes: LimitValue's clamps and
// sign boundaries, but never 0, so it cannot pass for a cleared field.
uint32_t NonZeroLimitValue(std::mt19937& rng, int size)
{
    uint32_t value = LimitValue(rng, size);
    if (value == 0) {
        value = size == 1 ? 0x5A : (size == 2 ? 0x5A5A : 0x5A5A5A5A);
    }
    return value;
}

// Every kLimitFields member, the class mask, the eleven level bytes and every
// dword of the twenty Value8 entries, poisoned with a nonzero value.
void FillDirtyStats(std::mt19937& rng, StatsValues& values)
{
    for (size_t i = 0; i < kLimitFieldCount; ++i) {
        values.limit[i] = NonZeroLimitValue(rng, kLimitFields[i].size);
    }
    static const uint32_t kClassMasks[] = { 0, 1, 0x200, 0x400, 0x600, 0x7FF, 0x800, 0x1000, 0xFFFFFFFE, 0xFFFFFFFF };
    values.classMask = kClassMasks[rng() % (sizeof(kClassMasks) / sizeof(kClassMasks[0]))];
    for (size_t i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
        values.levels[i] = static_cast<uint8_t>(1 + rng() % 0xFF);
    }
    for (size_t array = 0; array < 2; ++array) {
        for (size_t entry = 0; entry < kValue8EntryCount; ++entry) {
            values.value8[array][entry][0] = rng() | 1;
            values.value8[array][entry][1] = rng() | 1;
        }
    }
}

// The operator='s source: FillDirtyStats plus a distinctive tenth entry in
// each Value8 array. The original's copy (0x4E7070) writes nine entries only,
// so a destination whose entry 9 stays 0 proves the tenth is not copied.
void FillSourceStats(std::mt19937& rng, StatsValues& values)
{
    FillDirtyStats(rng, values);
    for (size_t array = 0; array < 2; ++array) {
        values.value8[array][kValue8EntryCount - 1][0] = 0xDEADBEEF;
        values.value8[array][kValue8EntryCount - 1][1] = 0xFEEDFACE;
    }
}

// The operator='s destination: dirty everywhere except entry 9 of each Value8
// array, which stays 0 so a tenth-entry copy would show.
void FillDestinationStats(std::mt19937& rng, StatsValues& values)
{
    FillDirtyStats(rng, values);
    for (size_t array = 0; array < 2; ++array) {
        values.value8[array][kValue8EntryCount - 1][0] = 0;
        values.value8[array][kValue8EntryCount - 1][1] = 0;
    }
}

// The input line for a round: every value the case set, so the report's seed
// plus the round reproduces it.
std::string DescribeStats(const StatsValues& values)
{
    std::string text;
    for (size_t i = 0; i < kLimitFieldCount; ++i) {
        text += std::string(" ") + kLimitFields[i].name + "=" + std::to_string(values.limit[i]);
    }
    text += " classMask=" + std::to_string(values.classMask);
    text += " levels=";
    for (size_t i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
        text += (i ? "," : "") + std::to_string(values.levels[i]);
    }
    text += " value8=";
    for (size_t array = 0; array < 2; ++array) {
        for (size_t entry = 0; entry < kValue8EntryCount; ++entry) {
            for (size_t dword = 0; dword < 2; ++dword) {
                char hex[16];
                std::snprintf(hex, sizeof(hex), "%08X", values.value8[array][entry][dword]);
                text += (array == 0 && entry == 0 && dword == 0) ? "" : ",";
                text += hex;
            }
        }
    }
    return text;
}

// CDerivedStats::operator= (0x445330) against ours. Both operands are built
// by the original's ctor so their containers hold valid empty sentinels; the
// source's compared members and both Value8 arrays are then poisoned, the
// destination's dirtied, and the copy's result compared. Edges: an all-zero
// source overwriting a dirty destination, the class-mask/level-byte sweep,
// seeded LimitValue edges, a poisoned tenth Value8 entry in the source (the
// copy writes nine) and dst = dst self-assignment. The container-copy half
// (0x4E7680/0x4E7720) only ever runs on empty containers: the original's
// list nodes cannot be hand-built, which is stated in the evidence.
void DStatsOperatorAssign(CaseContext& ctx)
{
    uint8_t* source = nullptr;
    uint8_t* destination = nullptr;
    ctx.SetInputs("constructing both operands with the original's CDerivedStats constructor (0x443B30)");
    ctx.CallOriginal([&] {
        source = OriginalBlock(kDStatsFullSize);
        reinterpret_cast<DStatsCtorFn>(kDStatsCtor)(source, nullptr);
        destination = OriginalBlock(kDStatsFullSize);
        reinterpret_cast<DStatsCtorFn>(kDStatsCtor)(destination, nullptr);
    });
    // The fixture is only honest if the ctor ran: it installs the spell-level
    // list vtable at +0x188 (the check the pending ctor case makes).
    uintptr_t vtable = 0;
    std::memcpy(&vtable, source + 0x188, sizeof(vtable));
    ctx.SetInputs("checking the original's constructor installed the +0x188 vtable");
    if (!oracle::Compare(ctx, static_cast<uintptr_t>(kDStatsSpellLevelVtable), vtable)) {
        return;
    }

    CDerivedStats ourSource;
    CDerivedStats ourDestination;
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0x445330u));

    auto check = [&](const StatsValues& sourceValues, const StatsValues& destinationValues,
                     const std::string& inputs) {
        ctx.SetInputs(inputs + " src:" + DescribeStats(sourceValues));
        StatsValues original;
        ctx.CallOriginal([&] {
            SetOriginalStats(source, sourceValues);
            SetOriginalStats(destination, destinationValues);
            reinterpret_cast<DStatsAssignFn>(kDStatsAssign)(destination, nullptr, source);
            original = ReadOriginalStats(destination);
        });
        SetOursStats(ourSource, sourceValues);
        SetOursStats(ourDestination, destinationValues);
        ourDestination = ourSource;
        const StatsValues ours = ReadOursStats(ourDestination);
        ctx.CountInputs(1);
        CompareStats(ctx, original, ours);
    };

    // The ctor-state (all-zero) source overwriting a dirty destination.
    StatsValues zeros;
    StatsValues dirty;
    FillDestinationStats(rng, dirty);
    check(zeros, dirty, "ctor-state source onto a dirty destination;");

    // The class mask and the eleven level bytes, over the bits the copy must
    // keep intact.
    for (const uint32_t mask : { 0u, 0x200u, 0x400u, 0x600u, 0x800u, 0x1000u, 0xFFFFFFFFu }) {
        StatsValues sourceValues;
        StatsValues destinationValues;
        FillSourceStats(rng, sourceValues);
        FillDestinationStats(rng, destinationValues);
        sourceValues.classMask = mask;
        for (size_t i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
            sourceValues.levels[i] = static_cast<uint8_t>(mask == 0 ? 0xFF : 0x11 + i);
        }
        check(sourceValues, destinationValues, "class mask " + std::to_string(mask) + ";");
    }

    // Seeded rounds of the LimitValue edges and random bits, with the tenth
    // entry of each Value8 array poisoned in the source only.
    const int rounds = ctx.iterations < 200 ? 200 : ctx.iterations;
    for (int round = 0; round < rounds; ++round) {
        StatsValues sourceValues;
        StatsValues destinationValues;
        FillSourceStats(rng, sourceValues);
        FillDestinationStats(rng, destinationValues);
        check(sourceValues, destinationValues, "round " + std::to_string(round) + ";");
    }

    // dst = dst: self-assignment leaves the object as it was.
    {
        StatsValues dirtyValues;
        FillDestinationStats(rng, dirtyValues);
        ctx.SetInputs("self-assignment dst = dst, dst:" + DescribeStats(dirtyValues));
        StatsValues original;
        ctx.CallOriginal([&] {
            SetOriginalStats(destination, dirtyValues);
            reinterpret_cast<DStatsAssignFn>(kDStatsAssign)(destination, nullptr, destination);
            original = ReadOriginalStats(destination);
        });
        SetOursStats(ourDestination, dirtyValues);
        ourDestination = ourDestination;
        const StatsValues ours = ReadOursStats(ourDestination);
        ctx.CountInputs(1);
        CompareStats(ctx, original, ours);
    }
}

// CDerivedStats::BonusInit (0x445E40) against ours: the field-reset half. The
// original object is ctor-built so the empty containers the ~30 clears
// dereference are valid; every compared member and all twenty Value8 entries
// are poisoned, BonusInit is called (twice on every third round, for
// idempotence), and the cleared values compared. Container contents beyond
// empty are not observable here: the original's nodes cannot be hand-built, so
// the deleting ClearAll vs our RemoveAll on the six +0x4AC..+0x538 lists stays
// a stated limit of the evidence.
void DStatsBonusInit(CaseContext& ctx)
{
    uint8_t* block = nullptr;
    ctx.SetInputs("constructing the original's CDerivedStats (0x443B30)");
    ctx.CallOriginal([&] {
        block = OriginalBlock(kDStatsFullSize);
        reinterpret_cast<DStatsCtorFn>(kDStatsCtor)(block, nullptr);
    });
    uintptr_t vtable = 0;
    std::memcpy(&vtable, block + 0x188, sizeof(vtable));
    ctx.SetInputs("checking the original's constructor installed the +0x188 vtable");
    if (!oracle::Compare(ctx, static_cast<uintptr_t>(kDStatsSpellLevelVtable), vtable)) {
        return;
    }

    CDerivedStats ours;
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0x445E40u));

    auto check = [&](const StatsValues& values, int calls, const std::string& inputs) {
        ctx.SetInputs(inputs + DescribeStats(values));
        StatsValues original;
        ctx.CallOriginal([&] {
            SetOriginalStats(block, values);
            for (int call = 0; call < calls; ++call) {
                reinterpret_cast<DStatsBonusInitFn>(kDStatsBonusInit)(block, nullptr);
            }
            original = ReadOriginalStats(block);
        });
        SetOursStats(ours, values);
        for (int call = 0; call < calls; ++call) {
            ours.BonusInit();
        }
        const StatsValues oursValues = ReadOursStats(ours);
        ctx.CountInputs(1);
        CompareStats(ctx, original, oursValues);
    };

    // A freshly constructed pair: everything compared is already 0, so this
    // is the no-op guard.
    check(StatsValues {}, 1, "ctor-fresh pair;");

    // Every compared member poisoned with a nonzero edge, plus every dword of
    // both Value8 arrays (80 distinct nonzero bytes).
    const int rounds = ctx.iterations < 200 ? 200 : ctx.iterations;
    for (int round = 0; round < rounds; ++round) {
        StatsValues values;
        FillDirtyStats(rng, values);
        check(values, round % 3 == 0 ? 2 : 1, "round " + std::to_string(round) + ";");
    }

    // A ctor-fresh object after the dirty rounds: a second original block
    // constructed now, and a second CDerivedStats constructed here.
    {
        StatsValues original;
        CDerivedStats freshOurs;
        ctx.SetInputs("a second ctor-fresh object after the dirty rounds;");
        ctx.CallOriginal([&] {
            uint8_t* fresh = OriginalBlock(kDStatsFullSize);
            reinterpret_cast<DStatsCtorFn>(kDStatsCtor)(fresh, nullptr);
            reinterpret_cast<DStatsBonusInitFn>(kDStatsBonusInit)(fresh, nullptr);
            original = ReadOriginalStats(fresh);
        });
        freshOurs.BonusInit();
        ctx.CountInputs(1);
        CompareStats(ctx, original, ReadOursStats(freshOurs));
    }
}

// CDerivedStats::SumSorcererWizardLevels (0x4478C0) against ours: pure (no
// callees, no state), reading only m_classMask (+0x42) and the eleven level
// bytes (+0x47..+0x51), so a ctor-built block pins it. The BYTE return is
// compared: the exe leaves the full sum in eax, its caller reads al, and the
// two hints below (150+150, 128+128, 255+255) are the sums past a byte.
void DStatsSumSorcererWizardLevels(CaseContext& ctx)
{
    uint8_t* block = nullptr;
    ctx.SetInputs("constructing the original's CDerivedStats (0x443B30)");
    ctx.CallOriginal([&] {
        block = OriginalBlock(kDStatsFullSize);
        reinterpret_cast<DStatsCtorFn>(kDStatsCtor)(block, nullptr);
    });
    CDerivedStats ours;

    auto check = [&](uint32_t classMask, const uint8_t(&levels)[CAIOBJECT_CLASS_MAX]) {
        ctx.SetInputs("m_classMask=" + std::to_string(classMask) + ", m_nClassLevels=" + Levels(levels));
        uint8_t original = 0;
        ctx.CallOriginal([&] {
            std::memcpy(block + kClassMaskOffset, &classMask, 4);
            std::memcpy(block + kClassLevelsOffset, levels, CAIOBJECT_CLASS_MAX);
            original = reinterpret_cast<DStatsSumLevelsFn>(kDStatsSumLevels)(block, nullptr);
        });
        ours.m_classMask = classMask;
        std::memcpy(ours.m_nClassLevels, levels, CAIOBJECT_CLASS_MAX);
        const uint8_t oursLevel = ours.SumSorcererWizardLevels();
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, oursLevel);
    };

    uint8_t noLevels[CAIOBJECT_CLASS_MAX] = {};
    uint8_t allLevels[CAIOBJECT_CLASS_MAX];
    std::memset(allLevels, 0xFF, sizeof(allLevels));
    auto checkClasses = [&](uint32_t classMask, int sorcerer, int wizard) {
        uint8_t levels[CAIOBJECT_CLASS_MAX] = {};
        levels[9] = static_cast<uint8_t>(sorcerer);
        levels[10] = static_cast<uint8_t>(wizard);
        check(classMask, levels);
    };

    check(0, noLevels); // no class bits, no levels: floor 1
    check(0, allLevels); // no class bits, every level byte set: still 1
    checkClasses(0x200, 0, 0); // sorcerer bit, level 0: floor 1
    checkClasses(0x400, 0, 0); // wizard bit, level 0: floor 1
    checkClasses(0x800, 255, 255); // bits outside 0x600 are ignored: 1
    checkClasses(0x1000, 255, 255); // same
    checkClasses(0x200, 1, 0); // a sum of 1
    checkClasses(0x200, 7, 0); // sorcerer only
    checkClasses(0x400, 0, 7); // wizard only
    checkClasses(0x400, 0, 255); // wizard only, largest byte
    checkClasses(0x600, 1, 1); // sorcerer + wizard
    checkClasses(0x600, 3, 0); // wizard bit set, wizard byte 0
    checkClasses(0x600, 0, 3); // sorcerer bit set, sorcerer byte 0
    checkClasses(0x200, 1, 9); // wizard byte set but its bit is not
    checkClasses(0x400, 9, 1); // sorcerer byte set but its bit is not
    checkClasses(0x600, 255, 0); // a sum of 255
    checkClasses(0x600, 0, 255);
    checkClasses(0x600, 128, 128); // a sum of 256: low byte 0
    checkClasses(0x600, 150, 150); // a sum of 300: low byte 44
    checkClasses(0x600, 255, 255); // a sum of 510: low byte 254
    check(0x600, allLevels); // only the two class bits count: 255 + 255
    check(0xFFFFFFFFu, allLevels); // every class bit: 11 * 255 = 2805
    check(0xFFFFFFFFu, noLevels); // every class bit, no levels: 1

    // Seeded rounds of random masks and level bytes, with the 0x600 bits set
    // on half of them.
    std::mt19937 rng(static_cast<uint32_t>(ctx.seed ^ 0x4478C0u));
    for (int round = 0; round < ctx.iterations; ++round) {
        uint32_t classMask = rng();
        if (rng() % 2 == 0) {
            classMask |= 0x600;
        }
        uint8_t levels[CAIOBJECT_CLASS_MAX];
        for (size_t i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
            levels[i] = static_cast<uint8_t>(rng() % 3 == 0 ? 0 : (rng() >> 24));
        }
        check(classMask, levels);
    }
}

// ---------------------------------------------------------------------------
// rules/effective_character_level, rules/racial_favored_class

// CGameSprite's fields as the two functions read them, from the exe:
// CGameObject's m_typeAI at +0x20 holds the race byte at +0x26, the subrace
// at +0x27 and the gender at +0x34; CDerivedStats at +0x920 holds m_nLevel at
// +0x966 and the eleven class levels from +0x967.
constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kSpriteRaceOffset = 0x26;
constexpr size_t kSpriteSubRaceOffset = 0x27;
constexpr size_t kSpriteGenderOffset = 0x34;
constexpr size_t kSpriteLevelOffset = 0x966;
constexpr size_t kSpriteClassLevelsOffset = 0x967;

// 0x764520 CGameSprite::GetEffectiveCharacterLevel: m_derivedStats.m_nLevel
// plus the race/subrace switch (human aasimar and tiefling +1, drow +2, gray
// dwarf +2, deep gnome +3). Three byte reads, no callees and no globals: both
// sides are zeroed CGameSprite storage with only those bytes set, since
// neither side's constructor can run without the game's resources.
using EffectiveCharacterLevelFn = int32_t(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kGetEffectiveCharacterLevel = 0x764520;

void EffectiveCharacterLevel(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's sprite block");
    ctx.CallOriginal([&] { original = OriginalBlock(kSpriteBlockSize); });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);

    // Every race byte by every subrace the switch tells apart and the level
    // byte's edges (the level is a BYTE, so 0..255; the five adjusting
    // combinations and their near misses are all in the product).
    const uint8_t subRaces[] = { 0, 1, 2, 3, 4, 255 };
    const uint8_t levels[] = { 0, 1, 2, 127, 128, 254, 255 };
    for (int race = 0; race <= 0xFF; ++race) {
        for (const uint8_t subRace : subRaces) {
            for (const uint8_t level : levels) {
                ctx.SetInputs("GetEffectiveCharacterLevel(race " + std::to_string(race) + ", subrace "
                    + std::to_string(subRace) + ", level " + std::to_string(level) + ")");
                int32_t originalResult = 0;
                ctx.CallOriginal([&] {
                    original[kSpriteRaceOffset] = static_cast<uint8_t>(race);
                    original[kSpriteSubRaceOffset] = subRace;
                    original[kSpriteLevelOffset] = level;
                    originalResult = reinterpret_cast<EffectiveCharacterLevelFn>(kGetEffectiveCharacterLevel)(
                        original, nullptr);
                });
                ours->m_typeAI.m_nRace = static_cast<BYTE>(race);
                ours->m_typeAI.m_nSubRace = subRace;
                ours->m_derivedStats.m_nLevel = level;
                const INT oursResult = ours->GetEffectiveCharacterLevel();
                ctx.CountInputs(1);
                oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
            }
        }
    }
    ::operator delete(storage);
}

// 0x764590 CGameSprite::GetRacialFavoredClass: the race/subrace/gender switch
// into the class constants, plus CDerivedStats::GetBestClass (0x447AD0) and
// m_nLevel for the pure human and half-elf arms; the DWORD out-parameter is
// written (0 for every arm but the pure gnome's 0x400).
using RacialFavoredClassFn = int32_t(__fastcall*)(void* self, void* edx, uint32_t* specialization);
constexpr uintptr_t kGetRacialFavoredClass = 0x764590;

// One (race, subrace, gender) the exe's switch handles without falling into
// the UtilAssert at 0x764611/0x76469B (ours' UTIL_ASSERT_MSG mirrors it):
// race 1..7, human and halfling subrace 0..2, elf subrace 0..2, and drow
// gender 1 or 2.
struct RaceArm {
    uint8_t race;
    uint8_t subRace;
    uint8_t gender;
};

void CompareRacialFavoredClass(CaseContext& ctx, uint8_t* original, CGameSprite* ours, const RaceArm& arm,
    const uint8_t (&levels)[CAIOBJECT_CLASS_MAX], uint8_t level)
{
    ctx.SetInputs("GetRacialFavoredClass(race " + std::to_string(arm.race) + ", subrace "
        + std::to_string(arm.subRace) + ", gender " + std::to_string(arm.gender) + "), level "
        + std::to_string(level) + ", class levels " + Levels(levels));
    int32_t originalResult = 0;
    uint32_t originalSpecialization = 0xDEADBEEF;
    ctx.CallOriginal([&] {
        original[kSpriteRaceOffset] = arm.race;
        original[kSpriteSubRaceOffset] = arm.subRace;
        original[kSpriteGenderOffset] = arm.gender;
        original[kSpriteLevelOffset] = level;
        std::memcpy(original + kSpriteClassLevelsOffset, levels, CAIOBJECT_CLASS_MAX);
        originalResult = reinterpret_cast<RacialFavoredClassFn>(kGetRacialFavoredClass)(
            original, nullptr, &originalSpecialization);
    });
    ours->m_typeAI.m_nRace = arm.race;
    ours->m_typeAI.m_nSubRace = arm.subRace;
    ours->m_typeAI.m_nGender = arm.gender;
    ours->m_derivedStats.m_nLevel = level;
    for (int i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
        ours->m_derivedStats.m_nClassLevels[i] = levels[i];
    }
    DWORD oursSpecialization = 0xDEADBEEF;
    const INT oursResult = ours->GetRacialFavoredClass(oursSpecialization);
    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
    oracle::Compare(ctx, originalSpecialization, static_cast<uint32_t>(oursSpecialization));
}

void RacialFavoredClass(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    ctx.SetInputs("allocating the original's sprite block");
    ctx.CallOriginal([&] { original = OriginalBlock(kSpriteBlockSize); });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);

    // Every arm of the switch, with the gender bytes the arm ignores too.
    const RaceArm arms[] = {
        { 1, 0, 0 },
        { 1, 0, 1 },
        { 1, 0, 2 },
        { 1, 0, 255 },
        { 1, 1, 1 },
        { 1, 2, 2 },
        { 2, 0, 0 },
        { 2, 0, 1 },
        { 2, 0, 255 },
        { 2, 1, 1 },
        { 2, 1, 2 },
        { 2, 2, 0 },
        { 2, 2, 1 },
        { 2, 2, 255 },
        { 3, 0, 0 },
        { 3, 0, 1 },
        { 3, 0, 2 },
        { 3, 1, 1 },
        { 4, 0, 1 },
        { 4, 1, 1 },
        { 4, 2, 1 },
        { 5, 0, 1 },
        { 5, 1, 1 },
        { 5, 2, 1 },
        { 6, 0, 1 },
        { 6, 1, 1 },
        { 6, 2, 1 },
        { 6, 255, 1 },
        { 7, 0, 1 },
        { 7, 1, 2 },
    };
    const int armCount = static_cast<int>(sizeof(arms) / sizeof(arms[0]));

    // The class-level arrays: none (with m_nLevel 0 and not 0, which the pure
    // arms branch on), each class alone at the byte's edges, all eleven, the
    // two ties GetBestClass settles by first index, and an ascending and a
    // descending set; then --iterations random ones.
    struct LevelSet {
        uint8_t levels[CAIOBJECT_CLASS_MAX];
        uint8_t level;
    };
    std::vector<LevelSet> sets;
    auto addSet = [&](const uint8_t(&levels)[CAIOBJECT_CLASS_MAX], uint8_t level) {
        LevelSet set = {};
        std::memcpy(set.levels, levels, CAIOBJECT_CLASS_MAX);
        set.level = level;
        sets.push_back(set);
    };
    const uint8_t noLevels[CAIOBJECT_CLASS_MAX] = {};
    addSet(noLevels, 0);
    addSet(noLevels, 1);
    addSet(noLevels, 255);
    for (int nClass = 1; nClass <= CAIOBJECT_CLASS_MAX; ++nClass) {
        for (const int level : { 1, 30, 255 }) {
            uint8_t levels[CAIOBJECT_CLASS_MAX] = {};
            levels[nClass - 1] = static_cast<uint8_t>(level);
            addSet(levels, static_cast<uint8_t>(level));
        }
    }
    for (const int level : { 1, 2, 30, 127, 128, 254, 255 }) {
        uint8_t levels[CAIOBJECT_CLASS_MAX];
        std::memset(levels, level, CAIOBJECT_CLASS_MAX);
        addSet(levels, static_cast<uint8_t>(CAIOBJECT_CLASS_MAX * level));
    }
    uint8_t tieFirst[CAIOBJECT_CLASS_MAX] = {};
    tieFirst[0] = 5;
    tieFirst[1] = 5;
    addSet(tieFirst, 10);
    uint8_t tieLate[CAIOBJECT_CLASS_MAX] = {};
    tieLate[4] = 3;
    tieLate[8] = 3;
    addSet(tieLate, 6);
    uint8_t ascending[CAIOBJECT_CLASS_MAX];
    uint8_t descending[CAIOBJECT_CLASS_MAX];
    for (int i = 0; i < CAIOBJECT_CLASS_MAX; ++i) {
        ascending[i] = static_cast<uint8_t>(i + 1);
        descending[i] = static_cast<uint8_t>(CAIOBJECT_CLASS_MAX - i);
    }
    addSet(ascending, 66);
    addSet(descending, 66);

    for (const LevelSet& set : sets) {
        for (const RaceArm& arm : arms) {
            CompareRacialFavoredClass(ctx, original, ours, arm, set.levels, set.level);
        }
    }
    Picks picks(ctx.seed, 0x52616369616C4600ull); // "RacialF"
    for (int i = 0; i < ctx.iterations; ++i) {
        uint8_t levels[CAIOBJECT_CLASS_MAX];
        for (uint8_t& level : levels) {
            level = static_cast<uint8_t>(picks.Between(0, 255));
        }
        const RaceArm& arm = arms[picks.Between(0, armCount - 1)];
        CompareRacialFavoredClass(ctx, original, ours, arm, levels, static_cast<uint8_t>(picks.Between(0, 255)));
    }
    ::operator delete(storage);
}

// ---------------------------------------------------------------------------
// rules/skill_cost

// CGameSprite's skill bytes: CCreatureFileHeader's m_skills at +0x210 puts
// m_baseStats.m_skills[i] at +0x7B4 + i. CRuleTables::m_tSkillCosts sits at
// 0xD78 in CInfGame (the rule tables start at 0); the inlined GetAt at
// 0x764371 reads the original C2DArray's m_pArray at +0x18, m_default at
// +0x1C, m_nSizeX at +0x20 and m_nSizeY at +0x22.
constexpr size_t kSpriteSkillOffset = 0x7B4;
constexpr size_t kSkillCostsOffset = 0xD78;
constexpr size_t kSkillCostSpriteBlockSize = 0x7800;
constexpr size_t kSkillCostSpriteClassLevelsOffset = 0x967;

// 0x764310 CGameSprite::GetSkillCost: the class loop's HasClass reads and
// SKILCOST.2DA cell parses, the two cost-1 early exits, the cost-2 match flag
// and the level-sum tail's (nLevels + 3) / v3 compare against the base skill
// byte. The fixture is that table in both sides' CInfGame,
// g_pBaldurChitin pointing at it, and the sprite's class levels and skill
// bytes.
//
// NOTE: the exe sign-extends the skill byte at 0x7644EA (movsx ecx, BYTE PTR
// [edi+eax+0x7B4]) before `cmp ecx,esi; jl`, while a plain BYTE compare is
// unsigned. For stored values 0x80..0xFF the exe's negative value is always
// below the tail's threshold and returns v2, so the sweep deliberately
// includes that range and pins the sign extension src/CGameSprite.cpp now
// makes.
using SkillCostFn = int32_t(__fastcall*)(void* self, void* edx, uint32_t skill, uint32_t nClass);
constexpr uintptr_t kGetSkillCost = 0x764310;

// The synthetic SKILCOST.2DA: eleven class columns by sixteen skill rows, the
// cell at (class - 1, skill) = (class + skill) % 3, so only the 0, 1 and 2
// costs the function accepts occur (a cost above 2 asserts at 0x764413).
std::string SyntheticSkillCosts()
{
    std::string text = "2DA V1.0\r\n0\r\n  ";
    for (int column = 1; column <= CAIOBJECT_CLASS_MAX; ++column) {
        text += column > 1 ? " " : "";
        text += "CLASS" + std::to_string(column);
    }
    text += "\r\n";
    for (int skill = 0; skill < CGAMESPRITE_SKILL_NUMSKILLS; ++skill) {
        text += "SKILL" + std::to_string(skill);
        for (int column = 1; column <= CAIOBJECT_CLASS_MAX; ++column) {
            text += " " + std::to_string((column - 1 + skill) % 3);
        }
        text += "\r\n";
    }
    return text;
}

void CompareSkillCost(CaseContext& ctx, uint8_t* original, CGameSprite* ours,
    const uint8_t (&levels)[CAIOBJECT_CLASS_MAX], uint8_t skillIndex, uint8_t skillValue, uint32_t nClass)
{
    ctx.SetInputs("GetSkillCost(" + std::to_string(skillIndex) + ", " + std::to_string(nClass)
        + "), class levels " + Levels(levels) + ", m_baseStats.m_skills[" + std::to_string(skillIndex)
        + "] = " + std::to_string(skillValue));
    int32_t originalResult = 0;
    ctx.CallOriginal([&] {
        std::memcpy(original + kSkillCostSpriteClassLevelsOffset, levels, CAIOBJECT_CLASS_MAX);
        std::memset(original + kSpriteSkillOffset, 0, CGAMESPRITE_SKILL_NUMSKILLS);
        original[kSpriteSkillOffset + skillIndex] = skillValue;
        originalResult = reinterpret_cast<SkillCostFn>(kGetSkillCost)(original, nullptr, skillIndex, nClass);
    });
    std::memcpy(ours->m_derivedStats.m_nClassLevels, levels, CAIOBJECT_CLASS_MAX);
    std::memset(ours->m_baseStats.m_skills, 0, CGAMESPRITE_SKILL_NUMSKILLS);
    ours->m_baseStats.m_skills[skillIndex] = skillValue;
    const INT oursResult = ours->GetSkillCost(skillIndex, static_cast<BYTE>(nClass));
    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
}

void SkillCost(CaseContext& ctx)
{
    // Ours: a zeroed CInfGame whose m_tSkillCosts alone is constructed and
    // parsed, a zeroed CBaldurChitin whose m_pObjectGame is that game, and a
    // zeroed CGameSprite.
    auto* gameStorage = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(gameStorage, 0, sizeof(CInfGame));
    auto* oursGame = reinterpret_cast<CInfGame*>(gameStorage);
    C2DArray* skillCosts = new (&oursGame->m_ruleTables.m_tSkillCosts) C2DArray();
    skillCosts->LoadText(CString(SyntheticSkillCosts().c_str()));

    OurChitinReset reset;
    auto* chitinStorage = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinStorage, 0, sizeof(CBaldurChitin));
    reinterpret_cast<CBaldurChitin*>(chitinStorage)->m_pObjectGame = oursGame;
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitinStorage);

    auto* spriteStorage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(spriteStorage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(spriteStorage);

    // The original: the same table laid out as its C2DArray at m_tSkillCosts,
    // its chitin block pointing at a game that holds it, and the sprite block.
    uint8_t* original = nullptr;
    ctx.SetInputs("building the original's CInfGame, g_pBaldurChitin and sprite block");
    ctx.CallOriginal([&] {
        uint8_t* game = OriginalBlock(kRuleTablesSize);
        FillOriginalTable(game + kSkillCostsOffset, *skillCosts);
        uint8_t* chitin = OriginalBlock(kObjectGameOffset + 4);
        const uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game));
        std::memcpy(chitin + kObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin));
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
        original = OriginalBlock(kSkillCostSpriteBlockSize);
    });

    // The stored skill byte is what the tail compares: every value 0..255 for
    // skill indexes 0, 1, 2 and 15 (the cells are periodic mod 3 over the
    // classes, and 0 and 15 are the index edges) on the single-class configs
    // that reach the level sum with v3 = 1 (a cost-1 class matching nClass)
    // and v3 = 2 (a cost-2 class matching nClass), at levels on both sides of
    // the tail's thresholds.
    const int valueSweepSkills[] = { 0, 1, 2, 15 };
    for (const int skillIndex : valueSweepSkills) {
        int cost1Class = 0;
        int cost2Class = 0;
        for (int nClass = 1; nClass <= CAIOBJECT_CLASS_MAX; ++nClass) {
            const int cost = (nClass - 1 + skillIndex) % 3;
            if (cost == 1 && cost1Class == 0) {
                cost1Class = nClass;
            }
            if (cost == 2 && cost2Class == 0) {
                cost2Class = nClass;
            }
        }
        for (const int level : { 1, 2, 3, 30, 127, 128, 254, 255 }) {
            for (const int matchClass : { cost1Class, cost2Class }) {
                uint8_t levels[CAIOBJECT_CLASS_MAX] = {};
                levels[matchClass - 1] = static_cast<uint8_t>(level);
                for (int value = 0; value <= 0xFF; ++value) {
                    CompareSkillCost(ctx, original, ours, levels, static_cast<uint8_t>(skillIndex),
                        static_cast<uint8_t>(value), static_cast<uint32_t>(matchClass));
                }
            }
        }
    }

    // The branch set: no levels, each class alone, all eleven, ties and the
    // cost-1 after cost-2 mixes that take the early exits, across nClass 0,
    // the eleven classes, 12 and 0xFF, and skill bytes around the thresholds.
    Picks picks(ctx.seed, 0x536B696C6C436F73ull); // "SkillCos"
    const uint8_t values[] = { 0, 1, 2, 3, 4, 5, 6, 15, 16, 63, 64, 65, 126, 127, 128, 129, 191, 254, 255 };
    const uint32_t classes[] = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 0xFF };
    const int classCount = static_cast<int>(sizeof(classes) / sizeof(classes[0]));
    const int branchSkills[] = { 0, 1, 2 };
    auto checkLevels = [&](const uint8_t(&levels)[CAIOBJECT_CLASS_MAX]) {
        for (const int skillIndex : branchSkills) {
            for (const uint32_t nClass : classes) {
                for (const uint8_t value : values) {
                    CompareSkillCost(ctx, original, ours, levels, static_cast<uint8_t>(skillIndex), value, nClass);
                }
            }
        }
    };
    const uint8_t noLevels[CAIOBJECT_CLASS_MAX] = {};
    checkLevels(noLevels);
    for (int nClass = 1; nClass <= CAIOBJECT_CLASS_MAX; ++nClass) {
        for (const int level : { 1, 255 }) {
            uint8_t levels[CAIOBJECT_CLASS_MAX] = {};
            levels[nClass - 1] = static_cast<uint8_t>(level);
            checkLevels(levels);
        }
    }
    for (const int level : { 1, 2, 30, 127, 128, 254, 255 }) {
        uint8_t levels[CAIOBJECT_CLASS_MAX];
        std::memset(levels, level, CAIOBJECT_CLASS_MAX);
        checkLevels(levels);
    }
    uint8_t tie[CAIOBJECT_CLASS_MAX] = {};
    tie[0] = 2;
    tie[1] = 2;
    checkLevels(tie);

    // --iterations random inputs: random class levels, skill index, stored
    // skill byte and nClass.
    for (int i = 0; i < ctx.iterations; ++i) {
        uint8_t levels[CAIOBJECT_CLASS_MAX];
        for (uint8_t& level : levels) {
            level = static_cast<uint8_t>(picks.Between(0, 255));
        }
        const int skillIndex = picks.Between(0, CGAMESPRITE_SKILL_NUMSKILLS - 1);
        const uint8_t value = static_cast<uint8_t>(picks.Between(0, 255));
        const uint32_t nClass = classes[picks.Between(0, classCount - 1)];
        CompareSkillCost(ctx, original, ours, levels, static_cast<uint8_t>(skillIndex), value, nClass);
    }
}

// CGameSprite::GetRaceString (0x722090) returns a CString by value; it is a
// static function, so the original's ABI takes the hidden result pointer at
// [esp+4] and the race byte at [esp+8] and the callee pops both (`ret 8` at
// 0x722328). It reads no this and no global: the byte table at 0x722414 feeds
// the jump table at 0x72232C, whose 57 arms each assign one literal, and the
// default arm leaves the result string empty. The original's CString is one
// m_pchData pointer (this file lays arrays of them out the same way above).
using GetRaceStringFn = void*(__stdcall*)(void* result, uint32_t nRace);
constexpr uintptr_t kGetRaceString = 0x722090;
constexpr size_t kOriginalCStringSize = 4;

struct RaceName {
    uint8_t race;
    const char* name;
};

// The exe's 57 jump-table targets, read from its .data.
const RaceName kRaceNames[] = {
    { 0x01, "HUMAN" },
    { 0x02, "ELF" },
    { 0x03, "HALF_ELF" },
    { 0x04, "DWARF" },
    { 0x05, "HALFLING" },
    { 0x06, "GNOME" },
    { 0x07, "HALF_ORC" },
    { 0x65, "ANKHEG" },
    { 0x66, "BASILISK" },
    { 0x67, "BEAR" },
    { 0x68, "CARRIONCRAWLER" },
    { 0x69, "DOG" },
    { 0x6A, "DOPPLEGANGER" },
    { 0x6B, "ETTERCAP" },
    { 0x6C, "GHOUL" },
    { 0x6D, "GIBBERLING" },
    { 0x6E, "GNOLL" },
    { 0x6F, "HOBGOBLIN" },
    { 0x70, "KOBOLD" },
    { 0x71, "OGRE" },
    { 0x73, "SKELETON" },
    { 0x74, "SPIDER" },
    { 0x75, "WOLF" },
    { 0x76, "WYVERN" },
    { 0x77, "SLIME" },
    { 0x78, "FAIRY" },
    { 0x96, "BEETLE" },
    { 0x97, "CARRION_CRAWLER" },
    { 0x98, "ELEMENTAL" },
    { 0x99, "GIANT" },
    { 0x9A, "DRAKE" },
    { 0x9B, "GOBLIN" },
    { 0x9C, "GOLEM" },
    { 0x9D, "LIZARDMAN" },
    { 0x9E, "MANTICORE" },
    { 0x9F, "MYCONID" },
    { 0xA0, "ORC" },
    { 0xA1, "SALAMANDER" },
    { 0xA2, "SHRIEKER" },
    { 0xA3, "SVIRFNEBLIN" },
    { 0xA4, "TANARI" },
    { 0xA5, "TROLL" },
    { 0xA6, "UMBERHULK" },
    { 0xA7, "UNDEAD" },
    { 0xA8, "YUANTI" },
    { 0xAE, "HARPY" },
    { 0xB1, "BEHOLDER" },
    { 0xB3, "MINOTAUR" },
    { 0xB4, "BUGBEAR" },
    { 0xB5, "HOOKHORROR" },
    { 0xB6, "DRIDER" },
    { 0xB7, "DROW" },
    { 0xB8, "MIND_FLAYER" },
    { 0xBF, "SHAPESHIFTER" },
    { 0xC0, "WILLOWISP" },
    { 0xC1, "OTYUGH" },
    { 0xFF, "NO_RACE" },
};

void GetRaceStringCase(CaseContext& ctx)
{
    std::string expected[256];
    for (const RaceName& race : kRaceNames) {
        expected[race.race] = race.name;
    }

    // Every byte value: the 57 cases, the documented gaps (0x72, 0xA9-0xAD,
    // 0xAF-0xB0, 0xB2, 0xB9-0xBE), 0x00 and 0xFF's default; each side's
    // result is compared with the literal the table says, so a shared wrong
    // label cannot pass.
    for (int value = 0; value <= 0xFF; ++value) {
        const uint8_t race = static_cast<uint8_t>(value);
        char label[48];
        std::snprintf(label, sizeof(label), "GetRaceString(0x%02X), expected \"%s\"",
            static_cast<unsigned>(race), expected[race].c_str());
        ctx.SetInputs(label);

        const char* originalText = "";
        ctx.CallOriginal([&] {
            uint8_t* result = OriginalBlock(kOriginalCStringSize);
            reinterpret_cast<GetRaceStringFn>(kGetRaceString)(result, race);
            const char* text = *reinterpret_cast<const char**>(result);
            originalText = text != nullptr ? text : "";
        });
        const CString ours = CGameSprite::GetRaceString(race);

        ctx.CountInputs(1);
        const std::string inputs = ctx.Inputs();
        ctx.SetInputs(inputs + ", the original");
        oracle::Compare(ctx, expected[race], std::string(originalText));
        ctx.SetInputs(inputs + ", ours");
        oracle::Compare(ctx, expected[race], std::string(static_cast<const char*>(ours)));
        ctx.SetInputs(inputs);
    }
}
} // namespace

ORACLE_CASE("rules/spell_automatic_picker", SpellAutomaticPicker);
ORACLE_CASE("rules/starting_hp", StartingHitPoints);
ORACLE_CASE("rules/roll_hit_points", RollHitPoints);
ORACLE_CASE("rules/check_limits", CheckLimitsCase);
ORACLE_CASE("rules/dstats_operator_assign", DStatsOperatorAssign);
ORACLE_CASE("rules/dstats_bonus_init", DStatsBonusInit);
ORACLE_CASE("rules/dstats_sum_sorcerer_wizard_levels", DStatsSumSorcererWizardLevels);
ORACLE_CASE("rules/effective_character_level", EffectiveCharacterLevel);
ORACLE_CASE("rules/racial_favored_class", RacialFavoredClass);
ORACLE_CASE_PENDING("rules/dstats_ctor_zeroes_decrementing", DStatsCtorZeroesDecrementing, "original-only: the case checks the original ctor's contract against literals; the arrays are declared now (src/CDerivedStats.h:620-621) and our ctor zeroes and empties them at the same points, so only the ours-side half of the comparison is missing");
ORACLE_CASE("rules/skill_cost", SkillCost);
ORACLE_CASE("rules/get_race_string", GetRaceStringCase);
