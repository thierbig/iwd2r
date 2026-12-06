// The effect copies and stat writes, the original's against ours:
// CGameEffectDeath::Copy (0x452E70), CGameEffectNon_CumulativeLuck::ApplyEffect
// (0x4BAFC0), CGameEffectLevel::ApplyEffect (0x4B7770) and
// CPersistantEffect84C494::Copy (0x4C2990).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// The original builds an ITEM_EFFECT through GetItemEffect (a plain call,
// 0x4A4B00), constructs a 0x190-byte copy through the base ctor 0x48C310,
// stamps its dtor vtable, copies field_18C and replays the base members
// through CopyFromBase (0x48C670); ours is the same port. The only virtual
// dispatched on the source is UsesDice (slot 7, byte offset 0x1C), so both
// sides get one shared fake vtable whose slot 7 returns FALSE: both take
// GetItemEffect's minLevel/maxLevel branch. The source is a zeroed
// 0x190-byte block with the same member bytes on both sides. Compared
// dword by dword: the CopyFromBase-written base range [0x04,0xD0), the
// ctor-written range [0x10C,0x124) and the death tail [0x188,0x190).
// +0x00 is the (different, real) vtable, [0xD0,0x10C) is unwritten m_pad
// and [0x124,0x188) an untouched CSound: heap garbage on both sides.
//
// The two ApplyEffect rows read only their own effect fields and write the
// sprite's stats; the level body's callees are field helpers only
// (CGameSprite::GetClassLevel 0x762760 and SetClassLevel 0x7627C0, plain
// loads and stores, and CDerivedStats::SetClassLevel 0x4479E0), so neither
// needs g_pBaldurChitin, an area or a game. Our sprite is a zeroed
// CGameSprite block (plain ::operator new storage, memset; a sprite
// constructor would need CRE resources) with the read fields set through its
// members; the original's is a zeroed 0xA000 block from its operator new
// (0x7FC95B) with the same fields at the exe's raw offsets. Our effect comes
// from its own constructor with a hand-filled zeroed ITEM_EFFECT (that
// constructor's CSound member takes g_pChitin's address, so our g_pChitin
// points at a zeroed CChitin block for the case's duration and is put back
// afterwards); the original's is a zeroed 0x190 block with the read fields at
// the exe's CGameEffect offsets (m_effectAmount +0x18, m_dwFlags +0x1C,
// m_durationType +0x20, m_special +0x44, m_done +0x110, m_forceRepass +0x114).
// The writes are compared through our members and the original's raw offsets,
// never offset to offset.
//
// CPersistantEffect84C494::Copy is the pure 0x38-byte copy: operator new and
// the inlined copy constructors, no sprite, game, virtual or container on
// `this` (the class has no CString, std::string or CList), so our layout
// matches the exe's 0x04..0x38 byte for byte but for the vptr at +0 and the
// padding byte at +0x33, which neither side's copy writes. The original's
// `this` is a zeroed block from its operator new and ours a zeroed 0x38-byte
// block, both seeded with the same member bytes; the returned object's bytes
// 0x04..0x38 (the leading vptr and the +0x33 padding excepted) are compared
// and the source is checked to be unchanged. The allocation size 0x38 is
// pinned by a static_assert on sizeof(CPersistantEffect84C494).
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CChitin.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CGameEffectDeath::Copy (0x452E70): __thiscall, no arguments, the copy in
// eax.
using CopyFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kCopy = 0x452E70;

constexpr size_t kEffectSize = 0x190; // sizeof(CGameEffectDeath)

// The neutral stub every fake-vtable slot but UsesDice points at; it must
// return 0 so a BOOL virtual would be deterministic if one ever fired.
uintptr_t __fastcall NeutralStub(const void*, void*)
{
    return 0;
}

uint8_t __fastcall FalseStub(const void*, void*)
{
    return FALSE;
}

void* g_sourceVtable[0x10];

void* SourceVtable()
{
    if (g_sourceVtable[0] == 0) {
        for (void*& slot : g_sourceVtable) {
            slot = reinterpret_cast<void*>(&NeutralStub);
        }
        g_sourceVtable[7] = reinterpret_cast<void*>(&FalseStub); // UsesDice
    }
    return g_sourceVtable;
}

// The source members the copy path reads, at CGameEffectDeath object
// offsets (the CGameEffectBase subobject starts at +4).
struct EffectInput {
    uint32_t effectID;
    uint32_t targetType;
    uint32_t spellLevel;
    int32_t effectAmount;
    uint32_t dwFlags;
    uint32_t durationType;
    int32_t duration;
    uint16_t probabilityUpper;
    uint16_t probabilityLower;
    const char* res;
    uint32_t numDice;
    uint32_t diceSize;
    uint32_t savingThrow;
    int32_t saveMod;
    uint32_t special;
    uint32_t school;
    int32_t field48;
    uint32_t minLevel;
    uint32_t maxLevel;
    uint32_t flags;
    int32_t amounts[4];
    const char* res2;
    const char* res3;
    int32_t source[2];
    int32_t target[2];
    uint32_t sourceType;
    const char* sourceRes;
    uint32_t sourceFlags;
    uint32_t projectileType;
    int32_t slotNum;
    const char* scriptName;
    uint32_t casterLevel;
    uint32_t spellPenetrationBonus;
    uint32_t secondaryType;
    int32_t sourceID;
    int32_t field18C;
};

void PutResRef(uint8_t* at, const char* text)
{
    std::memset(at, 0, 8);
    if (text != nullptr) {
        const size_t length = std::strlen(text);
        std::memcpy(at, text, length < 8 ? length : 8);
    }
}

void FillSource(uint8_t* at, const EffectInput& in, void* vtable)
{
    std::memset(at, 0, kEffectSize);
    std::memcpy(at, &vtable, 4);
    std::memcpy(at + 0x0C, &in.effectID, 4);
    std::memcpy(at + 0x10, &in.targetType, 4);
    std::memcpy(at + 0x14, &in.spellLevel, 4);
    std::memcpy(at + 0x18, &in.effectAmount, 4);
    std::memcpy(at + 0x1C, &in.dwFlags, 4);
    std::memcpy(at + 0x20, &in.durationType, 4);
    std::memcpy(at + 0x24, &in.duration, 4);
    std::memcpy(at + 0x28, &in.probabilityUpper, 2);
    std::memcpy(at + 0x2A, &in.probabilityLower, 2);
    PutResRef(at + 0x2C, in.res);
    std::memcpy(at + 0x34, &in.numDice, 4);
    std::memcpy(at + 0x38, &in.diceSize, 4);
    std::memcpy(at + 0x3C, &in.savingThrow, 4);
    std::memcpy(at + 0x40, &in.saveMod, 4);
    std::memcpy(at + 0x44, &in.special, 4);
    std::memcpy(at + 0x48, &in.school, 4);
    std::memcpy(at + 0x4C, &in.field48, 4);
    std::memcpy(at + 0x50, &in.minLevel, 4);
    std::memcpy(at + 0x54, &in.maxLevel, 4);
    std::memcpy(at + 0x58, &in.flags, 4);
    std::memcpy(at + 0x5C, in.amounts, 16);
    PutResRef(at + 0x6C, in.res2);
    PutResRef(at + 0x74, in.res3);
    std::memcpy(at + 0x7C, in.source, 8);
    std::memcpy(at + 0x84, in.target, 8);
    std::memcpy(at + 0x8C, &in.sourceType, 4);
    PutResRef(at + 0x90, in.sourceRes);
    std::memcpy(at + 0x98, &in.sourceFlags, 4);
    std::memcpy(at + 0x9C, &in.projectileType, 4);
    std::memcpy(at + 0xA0, &in.slotNum, 4);
    std::memset(at + 0xA4, 0, 32);
    if (in.scriptName != nullptr) {
        const size_t length = std::strlen(in.scriptName);
        std::memcpy(at + 0xA4, in.scriptName, length < 32 ? length : 32);
    }
    std::memcpy(at + 0xC4, &in.casterLevel, 4);
    std::memcpy(at + 0xC8, &in.spellPenetrationBonus, 4);
    std::memcpy(at + 0xCC, &in.secondaryType, 4);
    std::memcpy(at + 0x10C, &in.sourceID, 4);
    std::memcpy(at + 0x18C, &in.field18C, 4);
}

// One dwords-of-the-copy comparison over a written range.
void CompareRange(CaseContext& ctx, const uint8_t* ours, const uint8_t* original, size_t from, size_t to, const char* what)
{
    const std::string inputs = ctx.Inputs();
    for (size_t at = from; at < to; at += 4) {
        uint32_t oursDword = 0;
        uint32_t originalDword = 0;
        std::memcpy(&oursDword, ours + at, 4);
        std::memcpy(&originalDword, original + at, 4);
        ctx.SetInputs(inputs + ", " + what + " dword at byte " + std::to_string(at));
        oracle::Compare(ctx, originalDword, oursDword);
    }
    ctx.SetInputs(inputs);
}

void CheckCopy(CaseContext& ctx, const char* name, const EffectInput& in)
{
    ctx.SetInputs(name);
    void* vtable = SourceVtable();

    uint8_t oursSource[kEffectSize];
    FillSource(oursSource, in, vtable);
    auto* oursEffect = reinterpret_cast<CGameEffectDeath*>(oursSource);
    CGameEffect* oursCopy = oursEffect->CGameEffectDeath::Copy();

    void* originalCopy = nullptr;
    ctx.CallOriginal([&] {
        auto* self = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(kEffectSize));
        FillSource(self, in, vtable);
        originalCopy = reinterpret_cast<CopyFn>(kCopy)(self, nullptr);
    });

    ctx.CountInputs(1);
    const auto* oursBytes = reinterpret_cast<const uint8_t*>(oursCopy);
    const auto* originalBytes = static_cast<const uint8_t*>(originalCopy);
    if (!oracle::Compare(ctx, originalCopy != nullptr, oursCopy != nullptr)) {
        return;
    }
    CompareRange(ctx, oursBytes, originalBytes, 0x04, 0xD0, "the base members");
    CompareRange(ctx, oursBytes, originalBytes, 0x10C, 0x124, "the ctor members");
    CompareRange(ctx, oursBytes, originalBytes, 0x188, 0x190, "the death tail");
}

// Copy over a zeroed effect, a populated one and a negative-values one.
void EffectDeathCopy(CaseContext& ctx)
{
    EffectInput zeroed = {};
    zeroed.res = "";
    zeroed.res2 = "";
    zeroed.res3 = "";
    zeroed.sourceRes = "";
    zeroed.scriptName = "";
    CheckCopy(ctx, "a zeroed effect", zeroed);

    EffectInput populated = {};
    populated.effectID = 13; // CGAMEEFFECT_DEATH
    populated.targetType = 2;
    populated.spellLevel = 5;
    populated.effectAmount = 777;
    populated.dwFlags = 0x4;
    populated.durationType = 9;
    populated.duration = 1234;
    populated.probabilityUpper = 100;
    populated.probabilityLower = 1;
    populated.res = "SPWI123";
    populated.numDice = 2;
    populated.diceSize = 6;
    populated.savingThrow = 0x11;
    populated.saveMod = -2;
    populated.special = 0x99;
    populated.school = 4;
    populated.field48 = 8;
    populated.minLevel = 3;
    populated.maxLevel = 9;
    populated.flags = 0x3;
    populated.amounts[0] = 11;
    populated.amounts[1] = 12;
    populated.amounts[2] = 13;
    populated.amounts[3] = 14;
    populated.res2 = "RES2TEST";
    populated.res3 = "RES3TEST";
    populated.source[0] = 10;
    populated.source[1] = 20;
    populated.target[0] = 30;
    populated.target[1] = 40;
    populated.sourceType = 1;
    populated.sourceRes = "SRCRES01";
    populated.sourceFlags = 0x55;
    populated.projectileType = 6;
    populated.slotNum = 2;
    populated.scriptName = "deathscr";
    populated.casterLevel = 7;
    populated.spellPenetrationBonus = 2;
    populated.secondaryType = 3;
    populated.sourceID = 0x1234;
    populated.field18C = 5;
    CheckCopy(ctx, "a populated effect", populated);

    EffectInput negative = zeroed;
    negative.effectAmount = -5;
    negative.duration = -1;
    negative.saveMod = -3;
    negative.field48 = -4;
    negative.amounts[0] = -6;
    negative.amounts[1] = -7;
    negative.source[0] = -1;
    negative.source[1] = -2;
    negative.target[0] = -3;
    negative.target[1] = -4;
    negative.slotNum = -8;
    negative.probabilityUpper = 100;
    negative.probabilityLower = 100;
    negative.flags = 0x2;
    negative.sourceID = -1;
    negative.field18C = -1;
    CheckCopy(ctx, "a negative effect", negative);
}

// -----------------------------------------------------------------------------
// Fixtures the ApplyEffect and persistant-copy rows share

// CGameEffectXxx::ApplyEffect(CGameSprite*): __thiscall with one stack
// argument (plain `ret 4`), the BOOL in eax; called through a __fastcall
// pointer whose edx argument is unused.
using ApplyEffectFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);

constexpr uintptr_t kNonCumulativeLuckApply = 0x4BAFC0;

// 0x25D0 is the bonus stats (the last block written) plus its tail; 0xA000
// covers the block, the size combat.cpp uses for a sprite.
constexpr size_t kOriginalSpriteSize = 0xA000;

// CGameEffect object offsets (the CGameEffectBase subobject starts at +4, the
// vtable pointer at +0). The original's block itself is kEffectSize.
constexpr size_t kEffectAmount = 0x18;
constexpr size_t kEffectDwFlags = 0x1C;
constexpr size_t kEffectDurationType = 0x20;
constexpr size_t kEffectSpecial = 0x44;
constexpr size_t kEffectDone = 0x110;
constexpr size_t kEffectForceRepass = 0x114;

// CGameSprite object offsets in the original exe: the base stats +0x5A4
// (character level +0x82 = 0x626, class levels +0x83 = 0x627), the derived
// stats +0x920 (level +0x46 = 0x966, class levels +0x47 = 0x967, luck
// +0x3C = 0x95C) and the bonus stats +0x25D0 (class mask +0x42, level +0x46,
// class levels +0x47).
constexpr size_t kOriginalCharacterLevel = 0x626;
constexpr size_t kOriginalBaseClassLevels = 0x627;
constexpr size_t kOriginalDerivedLevel = 0x966;
constexpr size_t kOriginalDerivedClassLevels = 0x967;
constexpr size_t kOriginalDerivedLuck = 0x95C;
constexpr size_t kOriginalBonusClassMask = 0x2612;
constexpr size_t kOriginalBonusLevel = 0x2616;
constexpr size_t kOriginalBonusClassLevels = 0x2617;

// CAIOBJECT_CLASS_MAX: the length of CCreatureFileHeader::m_classLevels and
// CDerivedStats::m_nClassLevels.
constexpr int kClassCount = 11;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

template <class T>
T At(const uint8_t* at, size_t offset)
{
    T value;
    std::memcpy(&value, at + offset, sizeof(value));
    return value;
}

template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(value));
}

// The effect constructor's CSound member takes g_pChitin's address; ours
// points at a zeroed CChitin block for the case's duration.
struct OurChitinReset {
    CChitin* saved = g_pChitin;
    ~OurChitinReset() { g_pChitin = saved; }
};

CChitin* NewZeroedChitin()
{
    auto* chitin = static_cast<CChitin*>(::operator new(sizeof(CChitin)));
    std::memset(chitin, 0, sizeof(CChitin));
    return chitin;
}

// The two ApplyEffect rows' sprite blocks: the original's a zeroed block from
// its operator new, ours a zeroed CGameSprite (no constructor: a CRE would be
// needed).
struct SpriteFixture {
    uint8_t* original = nullptr;
    CGameSprite* ours = nullptr;
};

void AllocateSprite(CaseContext& ctx, SpriteFixture& fixture)
{
    ctx.SetInputs("allocating the sprite blocks");
    ctx.CallOriginal([&] { fixture.original = OriginalBlock(kOriginalSpriteSize); });
    fixture.ours = static_cast<CGameSprite*>(::operator new(sizeof(CGameSprite)));
    std::memset(fixture.ours, 0, sizeof(CGameSprite));
}

// Names the compared field in the failure record.
void CompareField(CaseContext& ctx, const std::string& what, long long original, long long ours)
{
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", " + what);
    oracle::Compare(ctx, original, ours);
    ctx.SetInputs(inputs);
}

// -----------------------------------------------------------------------------
// 0x4BAFC0 CGameEffectNon_CumulativeLuck::ApplyEffect (opcode 133)

struct LuckInput {
    int32_t amount;
    int16_t luck;
};

std::string Describe(const LuckInput& in)
{
    return "amount " + std::to_string(in.amount) + ", derived luck " + std::to_string(in.luck);
}

void CompareNonCumulativeLuck(CaseContext& ctx, int32_t originalResult, int32_t oursResult,
    const uint8_t* originalSprite, const uint8_t* originalEffect, const CGameSprite* oursSprite,
    const CGameEffect* oursEffect)
{
    CompareField(ctx, "return", originalResult, oursResult);
    CompareField(ctx, "derived luck", At<int16_t>(originalSprite, kOriginalDerivedLuck),
        oursSprite->m_derivedStats.m_nLuck);
    CompareField(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareField(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

void NonCumulativeLuck(CaseContext& ctx)
{
    OurChitinReset chitinReset;
    g_pChitin = NewZeroedChitin();
    const ApplyEffectFn apply = reinterpret_cast<ApplyEffectFn>(kNonCumulativeLuckApply);

    SpriteFixture sprite;
    AllocateSprite(ctx, sprite);

    uint8_t* originalEffect = nullptr;
    ctx.SetInputs("allocating the original's effect block");
    ctx.CallOriginal([&] { originalEffect = OriginalBlock(kEffectSize); });

    // The exe reads the amount's low byte with movsx (0x4BAFC0), so the sign
    // of -1..-128 and the truncation of 128/255/256 are the edges; the luck
    // words 0x7FFF/-0x8000 show the short addition's truncation.
    const int32_t amounts[] = { -128, -129, -1, 0, 1, 127, 128, 255, 256 };
    const int16_t lucks[] = { 0, -1, 100, 0x7FFF, static_cast<int16_t>(-0x8000) };

    for (const int32_t amount : amounts) {
        for (const int16_t luck : lucks) {
            const LuckInput in { amount, luck };
            ctx.SetInputs(Describe(in));

            std::memset(sprite.ours, 0, sizeof(CGameSprite));
            sprite.ours->m_derivedStats.m_nLuck = luck;

            ITEM_EFFECT itemEffect = {};
            itemEffect.effectID = CGAMEEFFECT_NON_CUMULATIVELUCK;
            itemEffect.effectAmount = amount;
            const CPoint origin;
            CGameEffectNon_CumulativeLuck effect(&itemEffect, origin, -1, origin);
            effect.m_effectAmount = amount;
            effect.m_done = FALSE;
            effect.m_forceRepass = FALSE;
            const int32_t oursResult = effect.ApplyEffect(sprite.ours) ? 1 : 0;

            int32_t originalResult = 0;
            ctx.CallOriginal([&] {
                std::memset(sprite.original, 0, kOriginalSpriteSize);
                Put<int16_t>(sprite.original, kOriginalDerivedLuck, luck);
                std::memset(originalEffect, 0, kEffectSize);
                Put<int32_t>(originalEffect, kEffectAmount, amount);
                originalResult = apply(originalEffect, nullptr, sprite.original);
            });

            ctx.CountInputs(1);
            CompareNonCumulativeLuck(ctx, originalResult, oursResult, sprite.original, originalEffect, sprite.ours,
                &effect);
        }
    }
}

// -----------------------------------------------------------------------------
// 0x4C2990 CPersistantEffect84C494::Copy

using PersistantCopyFn = void*(__fastcall*)(void* self, void* edx);

constexpr uintptr_t kPersistantCopy = 0x4C2990;
constexpr size_t kPersistantSize = 0x38;
// The byte after the ten-byte field_29 (0x29..0x32): the padding before
// field_34 at 0x34, which neither side's copy writes.
constexpr size_t kPersistantPadding = 0x33;

static_assert(sizeof(CPersistantEffect84C494) == kPersistantSize,
    "CPersistantEffect84C494 is 0x38 bytes like the exe's");

struct PersistantInput {
    int32_t done = 0;
    int32_t deleted = 0;
    int16_t numDamage = 0;
    int16_t persistantType = 0;
    int32_t sourceID = 0;
    int32_t counter = 0;
    int32_t field18 = 0;
    int32_t field1C = 0;
    int32_t field20 = 0;
    int32_t field24 = 0;
    uint8_t field28 = 0;
    uint8_t field29[10] = {};
    int32_t field34 = 0;
    std::string name;
};

void WriteOriginalPersistant(uint8_t* at, const PersistantInput& in)
{
    Put<int32_t>(at, 0x04, in.done);
    Put<int32_t>(at, 0x08, in.deleted);
    Put<int16_t>(at, 0x0C, in.numDamage);
    Put<int16_t>(at, 0x0E, in.persistantType);
    Put<int32_t>(at, 0x10, in.sourceID);
    Put<int32_t>(at, 0x14, in.counter);
    Put<int32_t>(at, 0x18, in.field18);
    Put<int32_t>(at, 0x1C, in.field1C);
    Put<int32_t>(at, 0x20, in.field20);
    Put<int32_t>(at, 0x24, in.field24);
    Put<uint8_t>(at, 0x28, in.field28);
    std::memcpy(at + 0x29, in.field29, sizeof(in.field29));
    Put<int32_t>(at, 0x34, in.field34);
}

void WriteOurPersistant(uint8_t* storage, const PersistantInput& in)
{
    auto* effect = reinterpret_cast<CPersistantEffect84C494*>(storage);
    effect->m_done = in.done;
    effect->m_deleted = in.deleted;
    effect->m_numDamage = static_cast<SHORT>(in.numDamage);
    effect->m_persistantType = static_cast<SHORT>(in.persistantType);
    effect->m_sourceID = in.sourceID;
    effect->m_counter = in.counter;
    effect->field_18 = in.field18;
    effect->field_1C = in.field1C;
    effect->field_20 = in.field20;
    effect->field_24 = in.field24;
    effect->field_28 = in.field28;
    std::memcpy(effect->field_29, in.field29, sizeof(in.field29));
    effect->field_34 = in.field34;
}

std::vector<PersistantInput> PersistantInputs()
{
    std::vector<PersistantInput> inputs;

    PersistantInput zero;
    zero.name = "a zeroed object";
    inputs.push_back(zero);

    PersistantInput ones;
    ones.done = -1;
    ones.deleted = -1;
    ones.numDamage = -1;
    ones.persistantType = -1;
    ones.sourceID = -1;
    ones.counter = -1;
    ones.field18 = -1;
    ones.field1C = -1;
    ones.field20 = -1;
    ones.field24 = -1;
    ones.field28 = 0xFF;
    for (uint8_t& byte : ones.field29) {
        byte = 0xFF;
    }
    ones.field34 = -1;
    ones.name = "an all-ones object";
    inputs.push_back(ones);

    // A distinct byte at every offset catches a field copied to the wrong
    // one: 0x01..0x0F in the two words of the base, 0x11.. in each member.
    PersistantInput distinct;
    distinct.done = 0x01020304;
    distinct.deleted = 0x05060708;
    distinct.numDamage = 0x090A;
    distinct.persistantType = 0x0B0C;
    distinct.sourceID = 0x0D0E0F10;
    distinct.counter = 0x11121314;
    distinct.field18 = 0x15161718;
    distinct.field1C = 0x191A1B1C;
    distinct.field20 = 0x1D1E1F20;
    distinct.field24 = 0x21222324;
    distinct.field28 = 0x25;
    for (int i = 0; i < 10; i++) {
        distinct.field29[i] = static_cast<uint8_t>(0x26 + i);
    }
    distinct.field34 = 0x30313233;
    distinct.name = "a distinct byte at every offset";
    inputs.push_back(distinct);

    // The ten-byte field_29 boundary: eight resref characters, the NUL at
    // 0x31 and one byte past it at 0x32.
    PersistantInput resref;
    resref.field28 = 1;
    const char* text = "SPWI2180";
    for (int i = 0; i < 8; i++) {
        resref.field29[i] = static_cast<uint8_t>(text[i]);
    }
    resref.field29[8] = 0;
    resref.field29[9] = 0xC9;
    resref.field34 = 3;
    resref.name = "an eight-character resref and its NUL";
    inputs.push_back(resref);

    return inputs;
}

void ComparePersistantRange(CaseContext& ctx, const uint8_t* original, const uint8_t* ours, const std::string& what,
    bool skipPadding)
{
    for (size_t at = 0x04; at < kPersistantSize; at++) {
        if (skipPadding && at == kPersistantPadding) {
            continue;
        }
        const std::string inputs = ctx.Inputs();
        ctx.SetInputs(inputs + ", " + what + " byte " + std::to_string(at));
        oracle::Compare(ctx, static_cast<int>(original[at]), static_cast<int>(ours[at]));
        ctx.SetInputs(inputs);
    }
}

void PersistantCopyCase(CaseContext& ctx)
{
    const PersistantCopyFn copy = reinterpret_cast<PersistantCopyFn>(kPersistantCopy);

    uint8_t* originalSource = nullptr;
    ctx.SetInputs("allocating the original's source object");
    ctx.CallOriginal([&] { originalSource = OriginalBlock(kPersistantSize); });

    alignas(CPersistantEffect84C494) uint8_t ourSource[kPersistantSize];

    const std::vector<PersistantInput> inputs = PersistantInputs();
    for (const PersistantInput& in : inputs) {
        ctx.SetInputs(in.name);

        std::memset(originalSource, 0, kPersistantSize);
        std::memset(ourSource, 0, sizeof(ourSource));
        WriteOriginalPersistant(originalSource, in);
        WriteOurPersistant(ourSource, in);
        // The padding neither copy writes is seeded too, so the
        // source-unchanged check covers the whole member range.
        originalSource[kPersistantPadding] = 0xA5;
        ourSource[kPersistantPadding] = 0xA5;

        uint8_t originalBefore[kPersistantSize];
        uint8_t oursBefore[kPersistantSize];
        std::memcpy(originalBefore, originalSource, kPersistantSize);
        std::memcpy(oursBefore, ourSource, kPersistantSize);

        void* oursCopy = reinterpret_cast<CPersistantEffect84C494*>(ourSource)->CPersistantEffect84C494::Copy();

        void* originalCopy = nullptr;
        ctx.CallOriginal([&] { originalCopy = copy(originalSource, nullptr); });

        ctx.CountInputs(1);
        if (!oracle::Compare(ctx, originalCopy != nullptr, oursCopy != nullptr)) {
            continue;
        }
        ComparePersistantRange(ctx, static_cast<const uint8_t*>(originalCopy), static_cast<const uint8_t*>(oursCopy),
            "the copy", true);
        ComparePersistantRange(ctx, originalBefore, originalSource, "the original's source", false);
        ComparePersistantRange(ctx, oursBefore, ourSource, "our source", false);
    }
}

// -----------------------------------------------------------------------------
// 0x4B7770 CGameEffectLevel::ApplyEffect (opcode 96)
//
// The case pins two port fixes (2026-12-04), the exe's behaviour against ours:
//
// 1. The mode 1 temporary arm writes the derived stats, not the bonus stats.
//    The exe computes the change from the derived stats at 0x4B7833..0x4B7868
//    and passes `lea ecx, [edi + 0x920]` (0x4B786A, edi = pSprite) to
//    CDerivedStats::SetClassLevel; only the mode 0 temporary arm (0x4B7908,
//    `[ebx + 0x25D0]`) writes m_bonusStats. The port called
//    pSprite->m_bonusStats.SetClassLevel for both (src/CGameEffect.cpp,
//    CGameEffectLevel::ApplyEffect); input "flags 1, duration type 0, special
//    1, amount 1, seed 0" compared derived level 1 / bonus level 0 in the
//    original against 0 / 1 in ours, over 247 of the 331 failing inputs.
// 2. The callee CGameSprite::SetClassLevel (0x7627C0) computes the character
//    level delta from m_classLevels[iClassType - 1]: `mov dl, byte ptr
//    [edi + esi + 0x626]` at 0x762803 reads classLevels[iClassType - 1],
//    because m_classLevels starts at 0x627, and 0x762812 adds
//    nLevel - that byte to m_characterLevel (0x626). The port read
//    m_baseStats.m_classLevels[iClassType] (src/CGameSprite.cpp,
//    CGameSprite::SetClassLevel), so the permanent arms left the base
//    character level off by classLevels[m_special] -
//    classLevels[m_special - 1] (84 failures, e.g. "flags 0, duration type 1,
//    special 1, amount -40, seed 1": original 0, ours 254).

constexpr uintptr_t kLevelApply = 0x4B7770;

struct LevelInput {
    int32_t flags = 0;
    int32_t durationType = 0;
    int32_t special = 0;
    int32_t amount = 0;
    uint8_t characterLevel = 0;
    uint8_t baseClassLevels[kClassCount] = {};
    uint8_t derivedLevel = 0;
    uint8_t derivedClassLevels[kClassCount] = {};
    uint8_t bonusLevel = 0;
    uint8_t bonusClassLevels[kClassCount] = {};
    uint32_t bonusClassMask = 0;
    std::string name;
};

// The seeds put different values at m_classLevels[m_special] (which the body's
// own character-level arithmetic reads) and at m_classLevels[m_special - 1]
// (which GetClassLevel and SetClassLevel read), so a wrong index shows; the
// levels also cross the 0 and 30 clamps.
LevelInput MakeLevelInput(int32_t flags, int32_t durationType, int32_t special, int32_t amount, int seed)
{
    LevelInput in;
    in.flags = flags;
    in.durationType = durationType;
    in.special = special;
    in.amount = amount;

    switch (seed) {
    case 0:
        break;
    case 1:
        in.characterLevel = 2;
        in.baseClassLevels[special - 1] = 5;
        in.baseClassLevels[special] = 7;
        in.derivedLevel = 3;
        in.derivedClassLevels[special - 1] = 1;
        in.derivedClassLevels[special] = 2;
        in.bonusLevel = 0;
        in.bonusClassLevels[special - 1] = 1;
        in.bonusClassLevels[special] = 2;
        in.bonusClassMask = 1u << (special - 1);
        break;
    case 2:
        in.characterLevel = 20;
        in.baseClassLevels[special - 1] = 10;
        in.baseClassLevels[special] = 12;
        in.derivedLevel = 20;
        in.derivedClassLevels[special - 1] = 10;
        in.derivedClassLevels[special] = 12;
        in.bonusLevel = 19;
        in.bonusClassLevels[special - 1] = 9;
        in.bonusClassLevels[special] = 11;
        in.bonusClassMask = 0x5u;
        break;
    case 3:
        in.characterLevel = 30;
        in.baseClassLevels[special - 1] = 30;
        in.baseClassLevels[special] = 30;
        in.derivedLevel = 30;
        in.derivedClassLevels[special - 1] = 30;
        in.derivedClassLevels[special] = 30;
        in.bonusLevel = 30;
        in.bonusClassLevels[special - 1] = 30;
        in.bonusClassLevels[special] = 30;
        in.bonusClassMask = 0x7FFu;
        break;
    default:
        in.characterLevel = 250;
        in.baseClassLevels[special - 1] = 255;
        in.baseClassLevels[special] = 0;
        in.derivedLevel = 200;
        in.derivedClassLevels[special - 1] = 255;
        in.derivedClassLevels[special] = 0;
        in.bonusLevel = 240;
        in.bonusClassLevels[special - 1] = 255;
        in.bonusClassLevels[special] = 0;
        in.bonusClassMask = 0xFFFFFFFFu;
        break;
    }

    in.name = "flags " + std::to_string(flags) + ", duration type " + std::to_string(durationType) + ", special "
        + std::to_string(special) + ", amount " + std::to_string(amount) + ", seed " + std::to_string(seed);
    return in;
}

std::vector<LevelInput> LevelInputs()
{
    std::vector<LevelInput> inputs;
    const int32_t amounts[] = { -40, -1, 0, 1, 30, 31, 40 };

    // Mode 0 adds and mode 1 sets; both clamp the change so the character
    // level stays in 0..30, and both have a permanent (duration type 1) and a
    // temporary arm (permanent writes the base stats through
    // CGameSprite::SetClassLevel; temporary writes the derived stats for mode
    // 1 and the bonus stats for mode 0).
    for (const int32_t flags : { 0, 1 }) {
        for (const int32_t durationType : { 0, 1 }) {
            for (const int32_t special : { 1, 10 }) {
                for (int seed = 0; seed < 5; seed++) {
                    for (const int32_t amount : amounts) {
                        inputs.push_back(MakeLevelInput(flags, durationType, special, amount, seed));
                    }
                }
            }
        }
    }
    // Mode 2 only ends a permanent effect; over a temporary one it does
    // nothing.
    for (const int32_t durationType : { 0, 1 }) {
        for (const int32_t special : { 1, 10 }) {
            for (const int32_t amount : { -1, 0, 40 }) {
                inputs.push_back(MakeLevelInput(2, durationType, special, amount, 0));
            }
        }
    }
    return inputs;
}

void WriteOriginalLevelSprite(uint8_t* at, const LevelInput& in)
{
    Put<uint8_t>(at, kOriginalCharacterLevel, in.characterLevel);
    Put<uint8_t>(at, kOriginalDerivedLevel, in.derivedLevel);
    Put<uint8_t>(at, kOriginalBonusLevel, in.bonusLevel);
    Put<uint32_t>(at, kOriginalBonusClassMask, in.bonusClassMask);
    for (int i = 0; i < kClassCount; i++) {
        Put<uint8_t>(at, kOriginalBaseClassLevels + i, in.baseClassLevels[i]);
        Put<uint8_t>(at, kOriginalDerivedClassLevels + i, in.derivedClassLevels[i]);
        Put<uint8_t>(at, kOriginalBonusClassLevels + i, in.bonusClassLevels[i]);
    }
}

void WriteOurLevelSprite(CGameSprite* sprite, const LevelInput& in)
{
    sprite->m_baseStats.m_characterLevel = in.characterLevel;
    sprite->m_derivedStats.m_nLevel = in.derivedLevel;
    sprite->m_bonusStats.m_nLevel = in.bonusLevel;
    sprite->m_bonusStats.m_classMask = in.bonusClassMask;
    for (int i = 0; i < kClassCount; i++) {
        sprite->m_baseStats.m_classLevels[i] = in.baseClassLevels[i];
        sprite->m_derivedStats.m_nClassLevels[i] = in.derivedClassLevels[i];
        sprite->m_bonusStats.m_nClassLevels[i] = in.bonusClassLevels[i];
    }
}

void CompareLevel(CaseContext& ctx, int32_t originalResult, int32_t oursResult, const SpriteFixture& sprite,
    const uint8_t* originalEffect, const CGameEffect& oursEffect)
{
    CompareField(ctx, "return", originalResult, oursResult);
    CompareField(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect.m_done);
    CompareField(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect.m_forceRepass);
    CompareField(ctx, "base character level", At<uint8_t>(sprite.original, kOriginalCharacterLevel),
        sprite.ours->m_baseStats.m_characterLevel);
    CompareField(ctx, "derived level", At<uint8_t>(sprite.original, kOriginalDerivedLevel),
        sprite.ours->m_derivedStats.m_nLevel);
    CompareField(ctx, "bonus level", At<uint8_t>(sprite.original, kOriginalBonusLevel),
        sprite.ours->m_bonusStats.m_nLevel);
    CompareField(ctx, "bonus class mask", At<uint32_t>(sprite.original, kOriginalBonusClassMask),
        sprite.ours->m_bonusStats.m_classMask);
    for (int i = 0; i < kClassCount; i++) {
        CompareField(ctx, "base class level " + std::to_string(i),
            At<uint8_t>(sprite.original, kOriginalBaseClassLevels + i), sprite.ours->m_baseStats.m_classLevels[i]);
        CompareField(ctx, "derived class level " + std::to_string(i),
            At<uint8_t>(sprite.original, kOriginalDerivedClassLevels + i),
            sprite.ours->m_derivedStats.m_nClassLevels[i]);
        CompareField(ctx, "bonus class level " + std::to_string(i),
            At<uint8_t>(sprite.original, kOriginalBonusClassLevels + i),
            sprite.ours->m_bonusStats.m_nClassLevels[i]);
    }
}

void LevelApply(CaseContext& ctx)
{
    OurChitinReset chitinReset;
    g_pChitin = NewZeroedChitin();
    const ApplyEffectFn apply = reinterpret_cast<ApplyEffectFn>(kLevelApply);

    SpriteFixture sprite;
    AllocateSprite(ctx, sprite);

    uint8_t* originalEffect = nullptr;
    ctx.SetInputs("allocating the original's effect block");
    ctx.CallOriginal([&] { originalEffect = OriginalBlock(kEffectSize); });

    const std::vector<LevelInput> inputs = LevelInputs();
    for (const LevelInput& in : inputs) {
        ctx.SetInputs(in.name);

        std::memset(sprite.ours, 0, sizeof(CGameSprite));
        WriteOurLevelSprite(sprite.ours, in);

        ITEM_EFFECT itemEffect = {};
        itemEffect.effectID = CGAMEEFFECT_LEVEL;
        itemEffect.effectAmount = in.amount;
        itemEffect.dwFlags = static_cast<DWORD>(in.flags);
        itemEffect.durationType = static_cast<WORD>(in.durationType);
        itemEffect.special = static_cast<DWORD>(in.special);
        const CPoint origin;
        CGameEffectLevel effect(&itemEffect, origin, -1, origin);
        effect.m_effectAmount = in.amount;
        effect.m_dwFlags = static_cast<DWORD>(in.flags);
        effect.m_durationType = static_cast<DWORD>(in.durationType);
        effect.m_special = static_cast<DWORD>(in.special);
        effect.m_done = FALSE;
        effect.m_forceRepass = FALSE;
        const int32_t oursResult = effect.ApplyEffect(sprite.ours) ? 1 : 0;

        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            std::memset(sprite.original, 0, kOriginalSpriteSize);
            WriteOriginalLevelSprite(sprite.original, in);
            std::memset(originalEffect, 0, kEffectSize);
            Put<int32_t>(originalEffect, kEffectAmount, in.amount);
            Put<int32_t>(originalEffect, kEffectDwFlags, in.flags);
            Put<int32_t>(originalEffect, kEffectDurationType, in.durationType);
            Put<int32_t>(originalEffect, kEffectSpecial, in.special);
            originalResult = apply(originalEffect, nullptr, sprite.original);
        });

        ctx.CountInputs(1);
        CompareLevel(ctx, originalResult, oursResult, sprite, originalEffect, effect);
    }
}

} // namespace

ORACLE_CASE("effects-452E70", EffectDeathCopy);

ORACLE_CASE("effects/non_cumulative_luck", NonCumulativeLuck);

ORACLE_CASE("effects/persistant_copy", PersistantCopyCase);

ORACLE_CASE("effects/level", LevelApply);
