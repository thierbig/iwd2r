// Animation-type virtuals, the original's against ours: the Ankheg's
// sequence/frame pair, the old character's armor-sound name, and the flyer's
// answer to "can you lie down".
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Ours ported GetCurrentSequenceAndFrame with SHORT by value, so the values
// it assigns never reach the caller; the original's two arguments are
// pointers and it writes both. GetSndArmor rolls the digit with rand(), so
// each side's generator is seeded with the same stream (iwd2r_srand for ours,
// the original's srand inside CallOriginal) over a fresh zeroed block, which
// also empties the last-name cache at 0x3F2 before every input. 0x6A3C60 is
// one `xor al,al; ret` body the original's linker folded several
// return-zero virtuals into (ours labels it CGameObject::IsProjectile, two
// DetectedByInfravision overrides and the base GetListType); Flying's vtable
// slot 0x28 — CanLieDown — points at it too, so the original answers 0 while
// ours' port carries no Flying override and inherits the base's TRUE.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CGameAnimationType.h"
#include "CGameAnimationTypeAmbient.h"
#include "CGameAnimationTypeAmbientStatic.h"
#include "CGameAnimationTypeCharacter.h"
#include "CGameAnimationTypeCharacterOld.h"
#include "CGameAnimationTypeFlying.h"
#include "CGameAnimationTypeMonster.h"
#include "CGameAnimationTypeMonsterAnkheg.h"
#include "CGameAnimationTypeMonsterIcewind.h"
#include "CGameAnimationTypeMonsterIcewindNew.h"
#include "CGameAnimationTypeMonsterLarge.h"
#include "CGameAnimationTypeMonsterLarge16.h"
#include "CGameAnimationTypeMonsterLayered.h"
#include "CGameAnimationTypeMonsterLayeredSpell.h"
#include "CGameAnimationTypeMonsterMulti.h"
#include "CGameAnimationTypeMonsterOld.h"
#include "CGameAnimationTypeMonsterQuadrant.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "msvc_rand.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

using Srand = void(__cdecl*)(unsigned int);

// CGameAnimationTypeMonsterAnkheg::GetCurrentSequenceAndFrame (0x6C2D70):
// __thiscall, two SHORT* out-parameters, `ret 8`, BOOLEAN in al. Reads the
// pair from the vid cell at this+0x402 (sequence at +0xC6, frame at +0xC4).
using SequenceFn = uint8_t(__fastcall*)(const void* self, void* edx, int16_t* sequence, int16_t* frame);
constexpr uintptr_t kGetSequenceAndFrame = 0x6C2D70;

// CGameAnimationTypeCharacterOld::GetSndArmor (0x6DD5B0): __thiscall, no
// arguments, char* in eax — a new'd "A_Lthr<n>"-style name for armor codes
// '2'/'3'/'4', "" for '1', and "" for any other code (the empty-string
// static &DAT_008c5cf8).
using SndArmorFn = const char*(__fastcall*)(const void* self, void* edx);
constexpr uintptr_t kGetSndArmor = 0x6DD5B0;

// Flying's CanLieDown (vtable 0x85AD1C + 0x28 → 0x6A3C60): the shared
// return-zero fold, `xor al,al; ret`, no this dereference.
using BoolFn = uint8_t(__fastcall*)(const void* self, void* edx);
constexpr uintptr_t kCanLieDown = 0x6A3C60;

// Covers m_nCurrentSequence at 0xC6; ours' CVidCell puts the pair at the
// same offsets.
constexpr size_t kVidCellSize = 0xC8;

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<Srand>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

// One vid cell on each heap with the same sequence/frame pair.
uint8_t* MakeCell(bool original, int16_t sequence, int16_t frame)
{
    auto* cell = static_cast<uint8_t*>(original
            ? reinterpret_cast<OriginalNewFn>(kOriginalNew)(kVidCellSize)
            : ::operator new(kVidCellSize));
    std::memset(cell, 0, kVidCellSize);
    std::memcpy(cell + 0xC6, &sequence, 2);
    std::memcpy(cell + 0xC4, &frame, 2);
    return cell;
}

std::string Render(const char* text)
{
    return text ? std::string(text) : std::string("(null)");
}

void CheckSequenceAndFrame(CaseContext& ctx, int16_t sequence, int16_t frame)
{
    ctx.SetInputs("vidcell sequence " + std::to_string(sequence) + ", frame " + std::to_string(frame));

    uint8_t originalRet = 0;
    int16_t originalSequence = 0;
    int16_t originalFrame = 0;
    ctx.CallOriginal([&] {
        auto* self = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(sizeof(CGameAnimationTypeMonsterAnkheg)));
        std::memset(self, 0, sizeof(CGameAnimationTypeMonsterAnkheg));
        auto* cell = MakeCell(true, sequence, frame);
        const uint32_t cellAddress = reinterpret_cast<uint32_t>(cell);
        std::memcpy(self + 0x402, &cellAddress, 4); // m_currentVidCell
        originalRet = reinterpret_cast<SequenceFn>(kGetSequenceAndFrame)(self, nullptr, &originalSequence, &originalFrame);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameAnimationTypeMonsterAnkheg)));
    std::memset(storage, 0, sizeof(CGameAnimationTypeMonsterAnkheg));
    auto* ours = reinterpret_cast<CGameAnimationTypeMonsterAnkheg*>(storage);
    ours->m_currentVidCell = reinterpret_cast<CVidCell*>(MakeCell(false, sequence, frame));

    // Sentinels: ours takes the pair by value, so unless the port delivers
    // them somehow these stay behind.
    int16_t oursSequence = 100;
    int16_t oursFrame = 200;
    const uint8_t oursRet = ours->CGameAnimationTypeMonsterAnkheg::GetCurrentSequenceAndFrame(oursSequence, oursFrame);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalRet, oursRet);
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", the sequence it reports");
    oracle::Compare(ctx, originalSequence, oursSequence);
    ctx.SetInputs(inputs + ", the frame it reports");
    oracle::Compare(ctx, originalFrame, oursFrame);
    ctx.SetInputs(inputs);
}

void CheckSndArmor(CaseContext& ctx, int armorCode, unsigned int seed)
{
    const std::string codeText = armorCode >= 32 && armorCode < 127
        ? std::string(1, static_cast<char>(armorCode))
        : std::to_string(armorCode);
    ctx.SetInputs("armor code '" + codeText + "', srand seed " + std::to_string(seed));

    const char* originalText = nullptr;
    ctx.CallOriginal([&] {
        auto* self = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(sizeof(CGameAnimationTypeCharacterOld)));
        std::memset(self, 0, sizeof(CGameAnimationTypeCharacterOld));
        self[0x40E] = static_cast<uint8_t>(armorCode); // m_armorCode
        OriginalSrand(seed);
        originalText = reinterpret_cast<SndArmorFn>(kGetSndArmor)(self, nullptr);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameAnimationTypeCharacterOld)));
    std::memset(storage, 0, sizeof(CGameAnimationTypeCharacterOld));
    auto* ours = reinterpret_cast<CGameAnimationTypeCharacterOld*>(storage);
    ours->m_armorCode = static_cast<CHAR>(armorCode);
    iwd2r_srand(seed);
    const char* oursText = ours->CGameAnimationTypeCharacterOld::GetSndArmor();

    ctx.CountInputs(1);
    oracle::Compare(ctx, Render(originalText), Render(oursText));
}

// CGameAnimationTypeMonsterAnkheg::GetCurrentSequenceAndFrame over a fake vid
// cell.
void AnkhegSequenceAndFrame(CaseContext& ctx)
{
    static const struct {
        int16_t sequence;
        int16_t frame;
    } kPairs[] = {
        { 0, 0 },
        { 5, 7 },
        { -1, 32767 },
        { 1, 2 },
    };
    for (const auto& pair : kPairs) {
        CheckSequenceAndFrame(ctx, pair.sequence, pair.frame);
    }
}

// CGameAnimationTypeCharacterOld::GetSndArmor over every armor-code branch
// with three generator seeds.
void CharacterOldSndArmor(CaseContext& ctx)
{
    static const int kCodes[] = { '1', '2', '3', '4', 0 };
    for (const int code : kCodes) {
        for (const unsigned int seed : { 0u, 1u, 42u }) {
            CheckSndArmor(ctx, code, seed);
        }
    }
}

// CGameAnimationTypeFlying::CanLieDown: the original's fold against the
// inherited base ours answers with.
void FlyerCanLieDown(CaseContext& ctx)
{
    ctx.SetInputs("a zeroed CGameAnimationTypeFlying");

    uint8_t originalRet = 0;
    ctx.CallOriginal([&] {
        auto* self = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(8));
        std::memset(self, 0, 8);
        originalRet = reinterpret_cast<BoolFn>(kCanLieDown)(self, nullptr);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameAnimationTypeFlying)));
    std::memset(storage, 0, sizeof(CGameAnimationTypeFlying));
    const uint8_t oursRet = reinterpret_cast<CGameAnimationTypeFlying*>(storage)->CGameAnimationType::CanLieDown();

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalRet, oursRet);
}

// ---------------------------------------------------------------------------
// Issue #337 survey batch 4: the string and sound hooks.
//
// Every row below is called on both sides with the same inputs and both
// running on storage the case builds itself: the original's block comes from
// its own operator new and its fields are written at the exe offsets the
// decompilation cites; ours is zeroed storage with just the CString members
// the body reads placement-constructed. GetAnimationResRef writes a CString&
// the case constructs on each side; GetSndReady / GetSndWalk return static or
// new'd strings, so each side's srand is seeded with the same value and the
// returned string, the updated m_walkRef and the following rand value are
// compared. GetCurrentResRef reads each live vid cell's base CResHelper
// cResRef (offset 0xAC on both sides), written into a zeroed 0xDA-byte cell.
// Invalid-range / invalid-group assert arms are not driven.
// ---------------------------------------------------------------------------

using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;
using OriginalRandFn = int(__cdecl*)();

using ResRefFn = void(__fastcall*)(void* self, void* edx, void* resRef, uint8_t range);
using SndReadyFn = const char*(__fastcall*)(const void* self, void* edx);
using SndWalkFn = const char*(__fastcall*)(const void* self, void* edx, int16_t tableIndex);
using CurrentResRefFn = uint8_t(__fastcall*)(const void* self, void* edx, void* body, void* weapon,
    void* shield, void* helmet);

constexpr size_t kOffAnimationID = 4;
constexpr size_t kOffResRef = 0x3FE;
constexpr size_t kOffWalkRef = 0x3E9;
constexpr size_t kOffCellResRef = 0xAC;
constexpr size_t kCellBlockSize = 0xDA;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

template <class T>
T* OursBlock()
{
    auto* at = static_cast<uint8_t*>(::operator new(sizeof(T)));
    std::memset(at, 0, sizeof(T));
    return reinterpret_cast<T*>(at);
}

template <typename T>
void PutValue(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

uint32_t AddressOf(const void* pointer)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(pointer));
}

void OriginalCStringAt(uint8_t* at, const char* text)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at, nullptr, text != nullptr ? text : "");
}

std::string ReadOriginalCString(const uint8_t* member)
{
    const char* data = nullptr;
    std::memcpy(&data, member, sizeof(data));
    return data != nullptr ? std::string(data) : std::string();
}

void InitOursString(CString& member, const char* text)
{
    new (&member) CString(text != nullptr ? text : "");
}

std::string OursText(const CString& text)
{
    const char* pointer = static_cast<const char*>(text);
    return pointer != nullptr ? std::string(pointer) : std::string("(null)");
}

int OriginalRand()
{
    return reinterpret_cast<OriginalRandFn>(static_cast<uintptr_t>(kVanillaRand))();
}

std::string HexWord(uint16_t value)
{
    char buffer[16];
    std::snprintf(buffer, sizeof(buffer), "0x%04X", value);
    return std::string(buffer);
}

void WriteResRefBytes(uint8_t* destination, const char* resRef)
{
    std::memset(destination, 0, 8);
    if (resRef == nullptr) {
        return;
    }
    const size_t length = std::strlen(resRef);
    std::memcpy(destination, resRef, length < 8 ? length : 8);
}

uint8_t* MakeOriginalCell(const char* resRef)
{
    uint8_t* cell = OriginalBlock(kCellBlockSize);
    WriteResRefBytes(cell + kOffCellResRef, resRef);
    return cell;
}

CVidCell* MakeOursCell(const char* resRef)
{
    auto* raw = static_cast<uint8_t*>(::operator new(kCellBlockSize));
    std::memset(raw, 0, kCellBlockSize);
    auto* cell = reinterpret_cast<CVidCell*>(raw);
    BYTE* bytes = const_cast<BYTE*>(cell->GetResRef().GetResRef());
    WriteResRefBytes(bytes, resRef);
    return cell;
}

std::string ReadWalkRef(const void* at)
{
    char buffer[10] = {};
    std::memcpy(buffer, at, 9);
    return std::string(buffer);
}

// --- GetAnimationResRef -----------------------------------------------------

template <class T>
void CheckIdOnlyAnimationResRef(CaseContext& ctx, uintptr_t address, const char* label,
    uint16_t animationID, uint8_t range, const char* initialOut)
{
    ctx.SetInputs(std::string(label) + " animationID " + HexWord(animationID) + ", range "
        + std::to_string(range) + ", output starts \"" + initialOut + "\"");

    std::string originalText;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(T) + 32);
        PutValue<uint16_t>(self + kOffAnimationID, animationID);
        uint8_t* out = OriginalBlock(8);
        OriginalCStringAt(out, initialOut);
        reinterpret_cast<ResRefFn>(address)(self, nullptr, out, range);
        originalText = ReadOriginalCString(out);
    });

    T* ours = OursBlock<T>();
    ours->m_animationID = animationID;
    CString out;
    out = initialOut;
    ours->T::GetAnimationResRef(out, range);
    const std::string oursText = OursText(out);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, oursText);
}

template <class T>
void CheckPlainAnimationResRef(CaseContext& ctx, uintptr_t address, const char* label,
    uint16_t animationID, uint8_t range, const char* resRef, const char* initialOut)
{
    ctx.SetInputs(std::string(label) + " animationID " + HexWord(animationID) + ", range "
        + std::to_string(range) + ", resRef \"" + resRef + "\", output starts \"" + initialOut
        + "\"");

    std::string originalText;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(T) + 32);
        PutValue<uint16_t>(self + kOffAnimationID, animationID);
        OriginalCStringAt(self + kOffResRef, resRef);
        PutValue<uint32_t>(self + 0x402, static_cast<uint32_t>(0x1000));
        uint8_t* out = OriginalBlock(8);
        OriginalCStringAt(out, initialOut);
        reinterpret_cast<ResRefFn>(address)(self, nullptr, out, range);
        originalText = ReadOriginalCString(out);
    });

    T* ours = OursBlock<T>();
    ours->m_animationID = animationID;
    InitOursString(ours->m_resRef, resRef);
    ours->m_currentVidCell = reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1000));
    CString out;
    out = initialOut;
    ours->T::GetAnimationResRef(out, range);
    const std::string oursText = OursText(out);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, oursText);
}

struct CharacterAnimationResRefInput {
    uint16_t animationID;
    uint8_t range;
    const char* initialOut;
    const char* paperDoll;
    char armorCode;
    char field1442;
    const char* heightCode;
    const char* heightCodeShieldPaperDoll;
    const char* weaponResRef;
    const char* shieldResRef;
    const char* helmetResRef;
    bool weaponPresent;
    bool shieldPresent;
    bool helmetPresent;
    bool equipHelmet;
};

void CheckCharacterAnimationResRef(CaseContext& ctx, const CharacterAnimationResRefInput& in)
{
    std::string description = "Character animationID " + HexWord(in.animationID) + ", range "
        + std::to_string(in.range) + ", paperDoll \"" + in.paperDoll + "\", armor '" + in.armorCode
        + "', field_1442 '" + in.field1442 + "', height \"" + in.heightCode
        + "\", shieldPaperDoll \"" + in.heightCodeShieldPaperDoll + "\", weaponResRef \""
        + in.weaponResRef + "\" (" + (in.weaponPresent ? "present" : "null") + "), shieldResRef \""
        + in.shieldResRef + "\" (" + (in.shieldPresent ? "present" : "null")
        + "), helmetResRef \"" + in.helmetResRef + "\" ("
        + (in.helmetPresent ? "present" : "null") + "), equipHelmet "
        + (in.equipHelmet ? "TRUE" : "FALSE") + ", output starts \"" + in.initialOut + "\"";
    ctx.SetInputs(description);

    std::string originalText;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(CGameAnimationTypeCharacter) + 32);
        PutValue<uint16_t>(self + kOffAnimationID, in.animationID);
        OriginalCStringAt(self + 0x3FE, in.paperDoll);
        OriginalCStringAt(self + 0x406, in.heightCode);
        OriginalCStringAt(self + 0x40E, in.heightCodeShieldPaperDoll);
        OriginalCStringAt(self + 0x882, in.weaponResRef);
        OriginalCStringAt(self + 0xC1A, in.shieldResRef);
        OriginalCStringAt(self + 0xFB2, in.helmetResRef);
        self[0x412] = static_cast<uint8_t>(in.armorCode);
        self[0x1442] = static_cast<uint8_t>(in.field1442);
        PutValue<uint32_t>(self + 0x1430, in.equipHelmet ? 1u : 0u);
        PutValue<uint32_t>(self + 0x414, static_cast<uint32_t>(0x1000));
        if (in.weaponPresent) {
            PutValue<uint32_t>(self + 0x886, static_cast<uint32_t>(0x1010));
        }
        if (in.shieldPresent) {
            PutValue<uint32_t>(self + 0xC1E, static_cast<uint32_t>(0x1020));
        }
        if (in.helmetPresent) {
            PutValue<uint32_t>(self + 0xFB6, static_cast<uint32_t>(0x1030));
        }
        uint8_t* out = OriginalBlock(8);
        OriginalCStringAt(out, in.initialOut);
        reinterpret_cast<ResRefFn>(0x6CBE50)(self, nullptr, out, in.range);
        originalText = ReadOriginalCString(out);
    });

    auto* ours = OursBlock<CGameAnimationTypeCharacter>();
    ours->m_animationID = in.animationID;
    InitOursString(ours->m_resRefPaperDoll, in.paperDoll);
    InitOursString(ours->m_heightCode, in.heightCode);
    InitOursString(ours->m_heightCodeShieldPaperDoll, in.heightCodeShieldPaperDoll);
    InitOursString(ours->m_weaponResRef, in.weaponResRef);
    InitOursString(ours->m_shieldResRef, in.shieldResRef);
    InitOursString(ours->m_helmetResRef, in.helmetResRef);
    ours->m_armorCode = in.armorCode;
    ours->field_1442 = static_cast<unsigned char>(in.field1442);
    ours->m_bEquipHelmet = in.equipHelmet ? TRUE : FALSE;
    ours->m_currentVidCell = reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1000));
    ours->m_currentVidCellWeapon = in.weaponPresent
        ? reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1010))
        : nullptr;
    ours->m_currentVidCellShield = in.shieldPresent
        ? reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1020))
        : nullptr;
    ours->m_currentVidCellHelmet = in.helmetPresent
        ? reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1030))
        : nullptr;
    CString out;
    out = in.initialOut;
    ours->CGameAnimationTypeCharacter::GetAnimationResRef(out, in.range);
    const std::string oursText = OursText(out);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, oursText);
}

struct CharacterOldAnimationResRefInput {
    uint16_t animationID;
    uint8_t range;
    const char* initialOut;
    const char* resRef;
    char armorCode;
    const char* heightCode;
    const char* weaponResRef;
    const char* shieldResRef;
    const char* helmetResRef;
    bool weaponPresent;
    bool weaponCellValid;
    bool shieldPresent;
    bool helmetPresent;
    bool equipHelmet;
};

void CheckCharacterOldAnimationResRef(CaseContext& ctx, const CharacterOldAnimationResRefInput& in)
{
    std::string description = "CharacterOld animationID " + HexWord(in.animationID) + ", range "
        + std::to_string(in.range) + ", resRef \"" + in.resRef + "\", armor '" + in.armorCode
        + "', height \"" + in.heightCode + "\", weaponResRef \"" + in.weaponResRef + "\" ("
        + (in.weaponPresent ? (in.weaponCellValid ? "present/valid" : "present/empty") : "null")
        + "), shieldResRef \"" + in.shieldResRef + "\" ("
        + (in.shieldPresent ? "present" : "null") + "), helmetResRef \"" + in.helmetResRef + "\" ("
        + (in.helmetPresent ? "present" : "null") + "), equipHelmet "
        + (in.equipHelmet ? "TRUE" : "FALSE") + ", output starts \"" + in.initialOut + "\"";
    ctx.SetInputs(description);

    std::string originalText;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(CGameAnimationTypeCharacterOld) + 32);
        PutValue<uint16_t>(self + kOffAnimationID, in.animationID);
        OriginalCStringAt(self + 0x3FE, in.resRef);
        OriginalCStringAt(self + 0x406, in.heightCode);
        OriginalCStringAt(self + 0xE78, in.weaponResRef);
        OriginalCStringAt(self + 0x1730, in.shieldResRef);
        OriginalCStringAt(self + 0x1FE8, in.helmetResRef);
        self[0x40E] = static_cast<uint8_t>(in.armorCode);
        PutValue<uint32_t>(self + 0x34A4, in.equipHelmet ? 1u : 0u);
        PutValue<uint32_t>(self + 0x410, static_cast<uint32_t>(0x1000));
        if (in.weaponPresent) {
            uint8_t* cell = MakeOriginalCell(in.weaponCellValid ? "SWRD" : "");
            PutValue<uint32_t>(self + 0xE7C, AddressOf(cell));
        }
        if (in.shieldPresent) {
            PutValue<uint32_t>(self + 0x1734, static_cast<uint32_t>(0x1020));
        }
        if (in.helmetPresent) {
            PutValue<uint32_t>(self + 0x1FEC, static_cast<uint32_t>(0x1030));
        }
        uint8_t* out = OriginalBlock(8);
        OriginalCStringAt(out, in.initialOut);
        reinterpret_cast<ResRefFn>(0x6DD270)(self, nullptr, out, in.range);
        originalText = ReadOriginalCString(out);
    });

    auto* ours = OursBlock<CGameAnimationTypeCharacterOld>();
    ours->m_animationID = in.animationID;
    InitOursString(ours->m_resRef, in.resRef);
    InitOursString(ours->m_heightCode, in.heightCode);
    InitOursString(ours->m_weaponResRef, in.weaponResRef);
    InitOursString(ours->m_shieldResRef, in.shieldResRef);
    InitOursString(ours->m_helmetResRef, in.helmetResRef);
    ours->m_armorCode = in.armorCode;
    ours->m_bEquipHelmet = in.equipHelmet ? TRUE : FALSE;
    ours->m_currentVidCell = reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1000));
    ours->m_currentVidCellWeapon = in.weaponPresent
        ? MakeOursCell(in.weaponCellValid ? "SWRD" : "")
        : nullptr;
    ours->m_currentVidCellShield = in.shieldPresent
        ? reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1020))
        : nullptr;
    ours->m_currentVidCellHelmet = in.helmetPresent
        ? reinterpret_cast<CVidCell*>(static_cast<uintptr_t>(0x1030))
        : nullptr;
    CString out;
    out = in.initialOut;
    ours->CGameAnimationTypeCharacterOld::GetAnimationResRef(out, in.range);
    const std::string oursText = OursText(out);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, oursText);
}

// --- GetSndReady ------------------------------------------------------------

template <class T>
void CheckSndReady(CaseContext& ctx, uintptr_t address, const char* label, uint16_t animationID,
    unsigned int seed)
{
    ctx.SetInputs(std::string(label) + " animationID " + HexWord(animationID) + ", srand seed "
        + std::to_string(seed));

    std::string originalText;
    int originalNext = 0;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(T) + 32);
        PutValue<uint16_t>(self + kOffAnimationID, animationID);
        OriginalSrand(seed);
        originalText = Render(reinterpret_cast<SndReadyFn>(address)(self, nullptr));
        originalNext = OriginalRand();
    });

    T* ours = OursBlock<T>();
    ours->m_animationID = animationID;
    iwd2r_srand(seed);
    const std::string oursText = Render(ours->T::GetSndReady());
    const int oursNext = iwd2r_rand();

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, oursText);
    const std::string saved = ctx.Inputs();
    ctx.SetInputs(saved + ", next rand");
    oracle::Compare(ctx, originalNext, oursNext);
    ctx.SetInputs(saved);
}

// --- GetSndWalk -------------------------------------------------------------

template <class T>
void CheckSndWalk(CaseContext& ctx, uintptr_t address, const char* label, uint16_t animationID,
    int16_t tableIndex, unsigned int seed, bool collide, size_t fixedLength = 0)
{
    char initial[9] = {};
    if (collide) {
        T* scratch = OursBlock<T>();
        scratch->m_animationID = animationID;
        iwd2r_srand(seed);
        const char* first = scratch->T::GetSndWalk(tableIndex);
        if (first != nullptr && first[0] != '\0') {
            const size_t length = std::strlen(first);
            std::memcpy(initial, first, length < 8 ? length : 8);
        }
    }

    ctx.SetInputs(std::string(label) + " animationID " + HexWord(animationID) + ", tableIndex "
        + std::to_string(tableIndex) + ", srand seed " + std::to_string(seed)
        + ", walkRef starts \"" + std::string(initial) + "\"");

    std::string originalText;
    std::string originalWalkRef;
    int originalNext = 0;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(T) + 32);
        PutValue<uint16_t>(self + kOffAnimationID, animationID);
        std::memcpy(self + kOffWalkRef, initial, 9);
        OriginalSrand(seed);
        const char* originalPtr = reinterpret_cast<SndWalkFn>(address)(self, nullptr, tableIndex);
        originalText = originalPtr == nullptr
            ? std::string("(null)")
            : (fixedLength > 0 ? std::string(originalPtr, fixedLength)
                               : std::string(originalPtr));
        originalNext = OriginalRand();
        originalWalkRef = ReadWalkRef(self + kOffWalkRef);
    });

    T* ours = OursBlock<T>();
    ours->m_animationID = animationID;
    std::memcpy(ours->m_walkRef, initial, 9);
    iwd2r_srand(seed);
    const char* oursPtr = ours->T::GetSndWalk(tableIndex);
    const std::string oursText = oursPtr == nullptr
        ? std::string("(null)")
        : (fixedLength > 0 ? std::string(oursPtr, fixedLength) : std::string(oursPtr));
    const int oursNext = iwd2r_rand();
    const std::string oursWalkRef = ReadWalkRef(ours->m_walkRef);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, oursText);
    const std::string saved = ctx.Inputs();
    ctx.SetInputs(saved + ", updated walkRef");
    oracle::Compare(ctx, originalWalkRef, oursWalkRef);
    ctx.SetInputs(saved + ", next rand");
    oracle::Compare(ctx, originalNext, oursNext);
    ctx.SetInputs(saved);
}

template <class T>
void SweepSndWalkStandard(CaseContext& ctx, uintptr_t address, const char* label,
    uint16_t animationID)
{
    static const int16_t kTableIndices[] = { 1, 2, 3, 4, 7, 9, 11, 15, 0, 5, 16 };
    for (const int16_t index : kTableIndices) {
        for (const unsigned int seed : { 0u, 1u, 42u }) {
            CheckSndWalk<T>(ctx, address, label, animationID, index, seed, false);
        }
        if (index != 0 && index != 5 && index != 16) {
            CheckSndWalk<T>(ctx, address, label, animationID, index, 1u, true);
        }
    }
}

// --- GetCurrentResRef -------------------------------------------------------

struct CurrentResRefInput {
    const char* body;
    bool weaponPresent;
    const char* weapon;
    bool shieldPresent;
    const char* shield;
    bool helmetPresent;
    const char* helmet;
};

void CompareCurrentResRef(CaseContext& ctx, uint8_t originalRet, const std::string& originalBody,
    const std::string& originalWeapon, const std::string& originalShield,
    const std::string& originalHelmet, uint8_t oursRet, const std::string& oursBody,
    const std::string& oursWeapon, const std::string& oursShield, const std::string& oursHelmet)
{
    ctx.CountInputs(1);
    oracle::Compare(ctx, originalRet, oursRet);
    const std::string saved = ctx.Inputs();
    ctx.SetInputs(saved + ", body");
    oracle::Compare(ctx, originalBody, oursBody);
    ctx.SetInputs(saved + ", weapon");
    oracle::Compare(ctx, originalWeapon, oursWeapon);
    ctx.SetInputs(saved + ", shield");
    oracle::Compare(ctx, originalShield, oursShield);
    ctx.SetInputs(saved + ", helmet");
    oracle::Compare(ctx, originalHelmet, oursHelmet);
    ctx.SetInputs(saved);
}

template <class T>
void CheckOneCellCurrentResRef(CaseContext& ctx, uintptr_t address, const char* label,
    size_t cellOffset, const char* bodyRes)
{
    ctx.SetInputs(std::string(label) + " body cell resRef \"" + bodyRes + "\"");

    uint8_t originalRet = 0;
    std::string originalBody, originalWeapon, originalShield, originalHelmet;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(T) + 32);
        uint8_t* body = MakeOriginalCell(bodyRes);
        PutValue<uint32_t>(self + cellOffset, AddressOf(body));
        uint8_t* outBody = OriginalBlock(8);
        uint8_t* outWeapon = OriginalBlock(8);
        uint8_t* outShield = OriginalBlock(8);
        uint8_t* outHelmet = OriginalBlock(8);
        OriginalCStringAt(outBody, "");
        OriginalCStringAt(outWeapon, "");
        OriginalCStringAt(outShield, "");
        OriginalCStringAt(outHelmet, "");
        originalRet = reinterpret_cast<CurrentResRefFn>(address)(self, nullptr, outBody, outWeapon,
            outShield, outHelmet);
        originalBody = ReadOriginalCString(outBody);
        originalWeapon = ReadOriginalCString(outWeapon);
        originalShield = ReadOriginalCString(outShield);
        originalHelmet = ReadOriginalCString(outHelmet);
    });

    T* ours = OursBlock<T>();
    ours->m_currentVidCell = MakeOursCell(bodyRes);
    CString outBody, outWeapon, outShield, outHelmet;
    const uint8_t oursRet = ours->T::GetCurrentResRef(outBody, outWeapon, outShield, outHelmet);

    CompareCurrentResRef(ctx, originalRet, originalBody, originalWeapon, originalShield,
        originalHelmet, oursRet, OursText(outBody), OursText(outWeapon), OursText(outShield),
        OursText(outHelmet));
}

template <class T>
void CheckTwoCellCurrentResRef(CaseContext& ctx, uintptr_t address, const char* label,
    size_t bodyOffset, size_t weaponOffset, const CurrentResRefInput& in)
{
    ctx.SetInputs(std::string(label) + " body \"" + in.body + "\", weapon "
        + (in.weaponPresent ? std::string("\"") + in.weapon + "\"" : std::string("null")));

    uint8_t originalRet = 0;
    std::string originalBody, originalWeapon, originalShield, originalHelmet;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(T) + 32);
        PutValue<uint32_t>(self + bodyOffset, AddressOf(MakeOriginalCell(in.body)));
        if (in.weaponPresent) {
            PutValue<uint32_t>(self + weaponOffset, AddressOf(MakeOriginalCell(in.weapon)));
        }
        uint8_t* outBody = OriginalBlock(8);
        uint8_t* outWeapon = OriginalBlock(8);
        uint8_t* outShield = OriginalBlock(8);
        uint8_t* outHelmet = OriginalBlock(8);
        OriginalCStringAt(outBody, "");
        OriginalCStringAt(outWeapon, "");
        OriginalCStringAt(outShield, "");
        OriginalCStringAt(outHelmet, "");
        originalRet = reinterpret_cast<CurrentResRefFn>(address)(self, nullptr, outBody, outWeapon,
            outShield, outHelmet);
        originalBody = ReadOriginalCString(outBody);
        originalWeapon = ReadOriginalCString(outWeapon);
        originalShield = ReadOriginalCString(outShield);
        originalHelmet = ReadOriginalCString(outHelmet);
    });

    T* ours = OursBlock<T>();
    ours->m_currentVidCell = MakeOursCell(in.body);
    ours->m_currentVidCellWeapon = in.weaponPresent ? MakeOursCell(in.weapon) : nullptr;
    CString outBody, outWeapon, outShield, outHelmet;
    const uint8_t oursRet = ours->T::GetCurrentResRef(outBody, outWeapon, outShield, outHelmet);

    CompareCurrentResRef(ctx, originalRet, originalBody, originalWeapon, originalShield,
        originalHelmet, oursRet, OursText(outBody), OursText(outWeapon), OursText(outShield),
        OursText(outHelmet));
}

template <class T>
void CheckFourCellCurrentResRef(CaseContext& ctx, uintptr_t address, const char* label,
    size_t bodyOffset, size_t weaponOffset, size_t shieldOffset, size_t helmetOffset,
    const CurrentResRefInput& in)
{
    ctx.SetInputs(std::string(label) + " body \"" + in.body + "\", weapon "
        + (in.weaponPresent ? std::string("\"") + in.weapon + "\"" : std::string("null"))
        + ", shield "
        + (in.shieldPresent ? std::string("\"") + in.shield + "\"" : std::string("null"))
        + ", helmet "
        + (in.helmetPresent ? std::string("\"") + in.helmet + "\"" : std::string("null")));

    uint8_t originalRet = 0;
    std::string originalBody, originalWeapon, originalShield, originalHelmet;
    ctx.CallOriginal([&] {
        uint8_t* self = OriginalBlock(sizeof(T) + 32);
        PutValue<uint32_t>(self + bodyOffset, AddressOf(MakeOriginalCell(in.body)));
        if (in.weaponPresent) {
            PutValue<uint32_t>(self + weaponOffset, AddressOf(MakeOriginalCell(in.weapon)));
        }
        if (in.shieldPresent) {
            PutValue<uint32_t>(self + shieldOffset, AddressOf(MakeOriginalCell(in.shield)));
        }
        if (in.helmetPresent) {
            PutValue<uint32_t>(self + helmetOffset, AddressOf(MakeOriginalCell(in.helmet)));
        }
        uint8_t* outBody = OriginalBlock(8);
        uint8_t* outWeapon = OriginalBlock(8);
        uint8_t* outShield = OriginalBlock(8);
        uint8_t* outHelmet = OriginalBlock(8);
        OriginalCStringAt(outBody, "");
        OriginalCStringAt(outWeapon, "");
        OriginalCStringAt(outShield, "");
        OriginalCStringAt(outHelmet, "");
        originalRet = reinterpret_cast<CurrentResRefFn>(address)(self, nullptr, outBody, outWeapon,
            outShield, outHelmet);
        originalBody = ReadOriginalCString(outBody);
        originalWeapon = ReadOriginalCString(outWeapon);
        originalShield = ReadOriginalCString(outShield);
        originalHelmet = ReadOriginalCString(outHelmet);
    });

    T* ours = OursBlock<T>();
    ours->m_currentVidCell = MakeOursCell(in.body);
    ours->m_currentVidCellWeapon = in.weaponPresent ? MakeOursCell(in.weapon) : nullptr;
    ours->m_currentVidCellShield = in.shieldPresent ? MakeOursCell(in.shield) : nullptr;
    ours->m_currentVidCellHelmet = in.helmetPresent ? MakeOursCell(in.helmet) : nullptr;
    CString outBody, outWeapon, outShield, outHelmet;
    const uint8_t oursRet = ours->T::GetCurrentResRef(outBody, outWeapon, outShield, outHelmet);

    CompareCurrentResRef(ctx, originalRet, originalBody, originalWeapon, originalShield,
        originalHelmet, oursRet, OursText(outBody), OursText(outWeapon), OursText(outShield),
        OursText(outHelmet));
}

// --- Case bodies ------------------------------------------------------------

void BaseAnimationResRef(CaseContext& ctx)
{
    for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
             static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30), static_cast<uint8_t>(0x40),
             static_cast<uint8_t>(0xFF) }) {
        for (const char* initial : { "", "PRE" }) {
            CheckIdOnlyAnimationResRef<CGameAnimationType>(ctx, 0x55D080, "base", 0, range,
                initial);
        }
    }
}

void BaseSndReady(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x0000), static_cast<uint16_t>(0x6000) }) {
        CheckSndReady<CGameAnimationType>(ctx, 0x55D140, "base", id, 1u);
    }
}

void BaseSndWalk(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x0000), static_cast<uint16_t>(0x6000) }) {
        for (const int index : { 0, 1, 4, 15 }) {
            CheckSndWalk<CGameAnimationType>(ctx, 0x55D150, "base", id, static_cast<int16_t>(index), 1u, false);
        }
    }
}

void AmbientStaticAnimationResRef(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0xB000), static_cast<uint16_t>(0xB200),
             static_cast<uint16_t>(0xC000), static_cast<uint16_t>(0x0000) }) {
        for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
                 static_cast<uint8_t>(0x30), static_cast<uint8_t>(0x40),
                 static_cast<uint8_t>(0xFF) }) {
            CheckIdOnlyAnimationResRef<CGameAnimationTypeAmbientStatic>(ctx, 0x6A6EE0,
                "AmbientStatic", id, range, "");
        }
        CheckIdOnlyAnimationResRef<CGameAnimationTypeAmbientStatic>(ctx, 0x6A6EE0,
            "AmbientStatic", id, 0x40, "PRE");
    }
}

void AmbientAnimationResRef(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0xC000), static_cast<uint16_t>(0xC100) }) {
        for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
                 static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30) }) {
            for (const char* initial : { "", "PRE" }) {
                CheckPlainAnimationResRef<CGameAnimationTypeAmbient>(ctx, 0x6A7BB0, "Ambient",
                    id, range, "ACOW", initial);
            }
        }
    }
}

void AmbientSndWalk(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x4000), static_cast<uint16_t>(0x6000),
             static_cast<uint16_t>(0x7000), static_cast<uint16_t>(0x8000),
             static_cast<uint16_t>(0x9000), static_cast<uint16_t>(0xA000),
             static_cast<uint16_t>(0xB000), static_cast<uint16_t>(0x0000),
             static_cast<uint16_t>(0x1000), static_cast<uint16_t>(0x5000),
             static_cast<uint16_t>(0xC000) }) {
        CheckSndWalk<CGameAnimationTypeAmbient>(ctx, 0x6A7C90, "Ambient", id, 1, 1u, false);
    }
    SweepSndWalkStandard<CGameAnimationTypeAmbient>(ctx, 0x6A7C90, "Ambient", 0x4000);
}

void MonsterAnimationResRef(CaseContext& ctx)
{
    static const uint16_t kIds[] = { 0x7200, 0x7201, 0x7202, 0x9002, 0x9001, 0xA003, 0xA002,
        0xB000, 0xB001, 0xF000, 0xF0FF, 0x0000, 0x1000, 0x3000, 0x8000 };
    for (const uint16_t id : kIds) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonster>(ctx, 0x6AB5B0, "Monster", id, 0x00,
            "OBJ", "");
    }
    for (const uint8_t range : { static_cast<uint8_t>(0x10), static_cast<uint8_t>(0x20),
             static_cast<uint8_t>(0x30), static_cast<uint8_t>(0x40),
             static_cast<uint8_t>(0xFF) }) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonster>(ctx, 0x6AB5B0, "Monster", 0x7200,
            range, "OBJ", "PRE");
    }
    CheckPlainAnimationResRef<CGameAnimationTypeMonster>(ctx, 0x6AB5B0, "Monster", 0x7200, 0x00,
        "OBJ", "PRE");
}

void MonsterOldAnimationResRef(CaseContext& ctx)
{
    static const uint16_t kIds[] = { 0x7200, 0x9000, 0xA000, 0xB000, 0xB001, 0xB002, 0xB003,
        0x0000, 0x0100, 0x0700, 0xC000, 0xF000 };
    for (const uint16_t id : kIds) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonsterOld>(ctx, 0x6AF870, "MonsterOld", id,
            0x00, "OLD", "");
    }
    for (const uint8_t range : { static_cast<uint8_t>(0x10), static_cast<uint8_t>(0x20),
             static_cast<uint8_t>(0x30), static_cast<uint8_t>(0x40),
             static_cast<uint8_t>(0xFF) }) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonsterOld>(ctx, 0x6AF870, "MonsterOld",
            0x0700, range, "OLD", "PRE");
    }
    CheckPlainAnimationResRef<CGameAnimationTypeMonsterOld>(ctx, 0x6AF870, "MonsterOld", 0x0700,
        0x00, "OLD", "PRE");
}

void MonsterLargeAnimationResRef(CaseContext& ctx)
{
    for (const char* initial : { "", "PRE" }) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonsterLarge>(ctx, 0x6B14B0, "MonsterLarge",
            0x9000, 0x00, "BIG", initial);
        for (const uint8_t range : { static_cast<uint8_t>(0x10), static_cast<uint8_t>(0x20),
                 static_cast<uint8_t>(0x30) }) {
            CheckPlainAnimationResRef<CGameAnimationTypeMonsterLarge>(ctx, 0x6B14B0,
                "MonsterLarge", 0x9000, range, "BIG", initial);
        }
    }
}

void MonsterLargeSndWalk(CaseContext& ctx)
{
    SweepSndWalkStandard<CGameAnimationTypeMonsterLarge>(ctx, 0x6B1580, "MonsterLarge", 0x9000);
}

void MonsterLarge16CurrentResRef(CaseContext& ctx)
{
    for (const char* body : { "ML16", "DRAG1", "ABCDEFGH", "" }) {
        CheckOneCellCurrentResRef<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B2B10,
            "MonsterLarge16", 0x402, body);
    }
}

void MonsterLarge16AnimationResRef(CaseContext& ctx)
{
    for (const char* initial : { "", "PRE" }) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B2F40,
            "MonsterLarge16", 0xA100, 0x00, "LG16", initial);
        for (const uint8_t range : { static_cast<uint8_t>(0x10), static_cast<uint8_t>(0x20),
                 static_cast<uint8_t>(0x30) }) {
            CheckPlainAnimationResRef<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B2F40,
                "MonsterLarge16", 0xA100, range, "LG16", initial);
        }
    }
}

void MonsterLarge16SndReady(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x0000), static_cast<uint16_t>(0x0100),
             static_cast<uint16_t>(0xA000), static_cast<uint16_t>(0xA100) }) {
        for (const unsigned int seed : { 0u, 1u, 42u }) {
            CheckSndReady<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B3020, "MonsterLarge16", id,
                seed);
        }
    }
}

void MonsterLarge16SndWalk(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x0000), static_cast<uint16_t>(0xA000) }) {
        CheckSndWalk<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B3090, "MonsterLarge16", id, 1, 1u,
            false);
    }
    for (const uint16_t id : { static_cast<uint16_t>(0x0100), static_cast<uint16_t>(0xA100),
             static_cast<uint16_t>(0x0105) }) {
        for (const unsigned int seed : { 0u, 1u, 2u, 3u, 4u, 42u }) {
            for (const int index : { 0, 1, 15 }) {
                CheckSndWalk<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B3090, "MonsterLarge16",
                    id, static_cast<int16_t>(index), seed, false);
            }
        }
    }
    SweepSndWalkStandard<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B3090, "MonsterLarge16",
        0xA200);
    SweepSndWalkStandard<CGameAnimationTypeMonsterLarge16>(ctx, 0x6B3090, "MonsterLarge16",
        0x2000);
}

void MonsterMultiCurrentResRef(CaseContext& ctx)
{
    for (const char* body : { "MULT", "AB12", "12345678", "" }) {
        CheckOneCellCurrentResRef<CGameAnimationTypeMonsterMulti>(ctx, 0x6B5980, "MonsterMulti",
            0x402, body);
    }
}

void MonsterMultiSndReady(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x0000), static_cast<uint16_t>(0x0005),
             static_cast<uint16_t>(0x1201) }) {
        for (const unsigned int seed : { 0u, 1u, 2u, 3u, 42u }) {
            CheckSndReady<CGameAnimationTypeMonsterMulti>(ctx, 0x6B61E0, "MonsterMulti", id, seed);
        }
    }
    for (const uint16_t id : { static_cast<uint16_t>(0x0100), static_cast<uint16_t>(0x0200),
             static_cast<uint16_t>(0x1200) }) {
        CheckSndReady<CGameAnimationTypeMonsterMulti>(ctx, 0x6B61E0, "MonsterMulti", id, 1u);
    }
}

void MonsterMultiSndWalk(CaseContext& ctx)
{
    static const uint16_t kIds[] = { 0x0000, 0x0005, 0x0100, 0x0104, 0x1200, 0x1201, 0x1205,
        0x1208, 0x0200 };
    for (const uint16_t id : kIds) {
        for (const unsigned int seed : { 0u, 1u, 2u, 3u, 42u }) {
            for (const int index : { 0, 1, 4 }) {
                CheckSndWalk<CGameAnimationTypeMonsterMulti>(ctx, 0x6B62A0, "MonsterMulti", id,
                    static_cast<int16_t>(index), seed, false);
            }
        }
    }
}

void MonsterMultiAnimationResRef(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x1201), static_cast<uint16_t>(0x1200),
             static_cast<uint16_t>(0x1202), static_cast<uint16_t>(0x0201),
             static_cast<uint16_t>(0x1001), static_cast<uint16_t>(0x2200),
             static_cast<uint16_t>(0xB000) }) {
        for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
                 static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30),
                 static_cast<uint8_t>(0x40), static_cast<uint8_t>(0xFF) }) {
            CheckIdOnlyAnimationResRef<CGameAnimationTypeMonsterMulti>(ctx, 0x6B9CA0,
                "MonsterMulti", id, range, "");
        }
        CheckIdOnlyAnimationResRef<CGameAnimationTypeMonsterMulti>(ctx, 0x6B9CA0,
            "MonsterMulti", id, 0x00, "PRE");
    }
}

void MonsterQuadrantCurrentResRef(CaseContext& ctx)
{
    for (const char* body : { "QUAD", "XY", "", "ABCDEFGH" }) {
        CheckOneCellCurrentResRef<CGameAnimationTypeMonsterQuadrant>(ctx, 0x6BAE00,
            "MonsterQuadrant", 0x402, body);
    }
}

void MonsterQuadrantAnimationResRef(CaseContext& ctx)
{
    for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
             static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30) }) {
        for (const char* initial : { "", "PRE" }) {
            CheckPlainAnimationResRef<CGameAnimationTypeMonsterQuadrant>(ctx, 0x6BB4F0,
                "MonsterQuadrant", 0x1000, range, "QDRN", initial);
        }
    }
}

void MonsterQuadrantSndReady(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x1000), static_cast<uint16_t>(0x1005),
             static_cast<uint16_t>(0x100F) }) {
        for (const unsigned int seed : { 0u, 1u, 2u, 3u, 42u }) {
            CheckSndReady<CGameAnimationTypeMonsterQuadrant>(ctx, 0x6BB5D0, "MonsterQuadrant", id,
                seed);
        }
    }
}

void MonsterQuadrantSndWalk(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x1000), static_cast<uint16_t>(0x1005) }) {
        CheckSndWalk<CGameAnimationTypeMonsterQuadrant>(ctx, 0x6BB670, "MonsterQuadrant", id, 1,
            1u, false);
    }
    for (const uint16_t id : { static_cast<uint16_t>(0x1100), static_cast<uint16_t>(0x1201),
             static_cast<uint16_t>(0x1F00) }) {
        SweepSndWalkStandard<CGameAnimationTypeMonsterQuadrant>(ctx, 0x6BB670, "MonsterQuadrant",
            id);
    }
}

void MonsterLayeredCurrentResRef(CaseContext& ctx)
{
    for (const char* body : { "LAYR", "BODY3" }) {
        for (const bool present : { false, true }) {
            CurrentResRefInput in = { body, present, present ? "WPN1" : nullptr, false, nullptr,
                false, nullptr };
            CheckTwoCellCurrentResRef<CGameAnimationTypeMonsterLayered>(ctx, 0x6BD6B0,
                "MonsterLayered", 0x402, 0x79A, in);
        }
        CurrentResRefInput emptyWeapon = { body, true, "", false, nullptr, false, nullptr };
        CheckTwoCellCurrentResRef<CGameAnimationTypeMonsterLayered>(ctx, 0x6BD6B0,
            "MonsterLayered", 0x402, 0x79A, emptyWeapon);
        CurrentResRefInput fullWeapon = { body, true, "ABCDEFGH", false, nullptr, false, nullptr };
        CheckTwoCellCurrentResRef<CGameAnimationTypeMonsterLayered>(ctx, 0x6BD6B0,
            "MonsterLayered", 0x402, 0x79A, fullWeapon);
    }
}

void MonsterLayeredAnimationResRef(CaseContext& ctx)
{
    for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
             static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30) }) {
        for (const char* initial : { "", "PRE" }) {
            CheckPlainAnimationResRef<CGameAnimationTypeMonsterLayered>(ctx, 0x6BE310,
                "MonsterLayered", 0x8000, range, "LAYR", initial);
        }
    }
}

void MonsterLayeredSndWalk(CaseContext& ctx)
{
    SweepSndWalkStandard<CGameAnimationTypeMonsterLayered>(ctx, 0x6BE3E0, "MonsterLayered", 0x8000);
}

void MonsterLayeredSpellSndWalk(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x2300), static_cast<uint16_t>(0x2301),
             static_cast<uint16_t>(0x23FF) }) {
        CheckSndWalk<CGameAnimationTypeMonsterLayeredSpell>(ctx, 0x6C0B00, "MonsterLayeredSpell",
            id, 1, 1u, false);
    }
    for (const uint16_t id : { static_cast<uint16_t>(0x2200), static_cast<uint16_t>(0x2000),
             static_cast<uint16_t>(0x1201) }) {
        SweepSndWalkStandard<CGameAnimationTypeMonsterLayeredSpell>(ctx, 0x6C0B00,
            "MonsterLayeredSpell", id);
    }
}

void MonsterLayeredSpellAnimationResRef(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x2300), static_cast<uint16_t>(0x2301),
             static_cast<uint16_t>(0x2200), static_cast<uint16_t>(0x2000),
             static_cast<uint16_t>(0xB000), static_cast<uint16_t>(0x1201) }) {
        for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
                 static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30),
                 static_cast<uint8_t>(0x40), static_cast<uint8_t>(0xFF) }) {
            CheckIdOnlyAnimationResRef<CGameAnimationTypeMonsterLayeredSpell>(ctx, 0x6C22F0,
                "MonsterLayeredSpell", id, range, "");
        }
        CheckIdOnlyAnimationResRef<CGameAnimationTypeMonsterLayeredSpell>(ctx, 0x6C22F0,
            "MonsterLayeredSpell", id, 0x00, "PRE");
    }
}

void MonsterAnkhegCurrentResRef(CaseContext& ctx)
{
    for (const char* body : { "ANKH", "HOLE1", "ABCDEFGH", "" }) {
        CheckOneCellCurrentResRef<CGameAnimationTypeMonsterAnkheg>(ctx, 0x6C2DA0,
            "MonsterAnkheg", 0x402, body);
    }
}

void CharacterCurrentResRef(CaseContext& ctx)
{
    static const CurrentResRefInput kInputs[] = {
        { "CHAR", false, nullptr, false, nullptr, false, nullptr },
        { "CHAR", true, "WP01", false, nullptr, false, nullptr },
        { "CHAR", false, nullptr, true, "SH01", false, nullptr },
        { "CHAR", false, nullptr, false, nullptr, true, "HL01" },
        { "BODY1", true, "SW01", true, "SHLD", true, "HLMT" },
        { "BODY2", true, "", true, "", true, "" },
        { "BODY3", true, "ABCDEFGH", false, nullptr, true, "XYZ" },
        { "BODY4", false, nullptr, true, "ABCDEFGH", false, nullptr },
    };
    for (const CurrentResRefInput& in : kInputs) {
        CheckFourCellCurrentResRef<CGameAnimationTypeCharacter>(ctx, 0x6C5B00, "Character",
            0x414, 0x886, 0xC1E, 0xFB6, in);
    }
}

void CharacterAnimationResRef(CaseContext& ctx)
{
    // Range 0x00: paper-doll + armor code, with SetAt(3, field_1442).
    for (const uint16_t id : { static_cast<uint16_t>(0x6000), static_cast<uint16_t>(0x6500),
             static_cast<uint16_t>(0x6402) }) {
        for (const char* paper : { "CGFB", "CHMB" }) {
            for (const char armor : { '1', '2', '4' }) {
                for (const char field : { 'F', 'W' }) {
                    CharacterAnimationResRefInput in = { id, 0x00, "", paper, armor, field, "WQS",
                        "", "", "", "", false, false, false, false };
                    CheckCharacterAnimationResRef(ctx, in);
                }
            }
        }
    }
    for (const uint16_t id : { static_cast<uint16_t>(0x6400), static_cast<uint16_t>(0x6401),
             static_cast<uint16_t>(0x6403) }) {
        for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
                 static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30) }) {
            CharacterAnimationResRefInput in = { id, range, "PRE", "CGFB", '2', 'F', "WQS", "WQH",
                "SW01", "SH01", "HL01", true, true, true, true };
            CheckCharacterAnimationResRef(ctx, in);
        }
    }
    // Range 0x10: weapon present/absent, body-active gate.
    for (const uint16_t id : { static_cast<uint16_t>(0x6000), static_cast<uint16_t>(0x6402),
             static_cast<uint16_t>(0x6400) }) {
        for (const bool present : { false, true }) {
            for (const char* initial : { "", "PRE" }) {
                CharacterAnimationResRefInput in = { id, 0x10, initial, "CGFB", '2', 'F', "WQS",
                    "", "SW01", "SH01", "HL01", present, false, false, false };
                CheckCharacterAnimationResRef(ctx, in);
            }
        }
    }
    // Range 0x20: shield present/absent, paper-doll height code choice, gate.
    for (const uint16_t id : { static_cast<uint16_t>(0x6000), static_cast<uint16_t>(0x6402),
             static_cast<uint16_t>(0x6400) }) {
        for (const bool present : { false, true }) {
            for (const char* shieldPaper : { "", "WQH" }) {
                CharacterAnimationResRefInput in = { id, 0x20, "", "CGFB", '2', 'F', "WQS",
                    shieldPaper, "SW01", "SH01", "HL01", false, present, false, false };
                CheckCharacterAnimationResRef(ctx, in);
            }
        }
    }
    // Range 0x30: helmet flag/pointer/gate.
    for (const uint16_t id : { static_cast<uint16_t>(0x6000), static_cast<uint16_t>(0x6402),
             static_cast<uint16_t>(0x6400) }) {
        for (const bool equip : { false, true }) {
            for (const bool present : { false, true }) {
                CharacterAnimationResRefInput in = { id, 0x30, "", "CGFB", '2', 'F', "WQM", "",
                    "SW01", "SH01", "HL01", false, false, present, equip };
                CheckCharacterAnimationResRef(ctx, in);
            }
        }
    }
}

void CharacterSndWalk(CaseContext& ctx)
{
    SweepSndWalkStandard<CGameAnimationTypeCharacter>(ctx, 0x6CC330, "Character", 0x6000);
}

void CharacterOldCurrentResRef(CaseContext& ctx)
{
    static const CurrentResRefInput kInputs[] = {
        { "OLDC", false, nullptr, false, nullptr, false, nullptr },
        { "OLDC", true, "WP01", false, nullptr, false, nullptr },
        { "OLDC", false, nullptr, true, "SH01", false, nullptr },
        { "OLDC", false, nullptr, false, nullptr, true, "HL01" },
        { "BODY1", true, "SW01", true, "SHLD", true, "HLMT" },
        { "BODY2", true, "", true, "", true, "" },
        { "BODY3", true, "ABCDEFGH", false, nullptr, true, "XYZ" },
        { "BODY4", false, nullptr, true, "ABCDEFGH", false, nullptr },
    };
    for (const CurrentResRefInput& in : kInputs) {
        CheckFourCellCurrentResRef<CGameAnimationTypeCharacterOld>(ctx, 0x6D3DE0,
            "CharacterOld", 0x410, 0xE7C, 0x1734, 0x1FEC, in);
    }
}

void CharacterOldAnimationResRef(CaseContext& ctx)
{
    // Range 0x00: skeleton/doom guard special ids, group-0x400 gate, armor suffix.
    for (const uint16_t id : { static_cast<uint16_t>(0x6403), static_cast<uint16_t>(0x6405) }) {
        for (const char armor : { '1', '2', '4' }) {
            CharacterOldAnimationResRefInput in = { id, 0x00, "", "UDRZ", armor, "WPM", "AX01",
                "SH01", "HL01", false, false, false, false, true };
            CheckCharacterOldAnimationResRef(ctx, in);
        }
    }
    for (const uint16_t id : { static_cast<uint16_t>(0x6400), static_cast<uint16_t>(0x6401),
             static_cast<uint16_t>(0x6402), static_cast<uint16_t>(0x6000),
             static_cast<uint16_t>(0x6500), static_cast<uint16_t>(0x6B00) }) {
        for (const char* resRef : { "UDRZ", "CMNK" }) {
            for (const char armor : { '1', '2', '4' }) {
                CharacterOldAnimationResRefInput in = { id, 0x00, "", resRef, armor, "WPM", "AX01",
                    "SH01", "HL01", false, false, false, false, true };
                CheckCharacterOldAnimationResRef(ctx, in);
            }
        }
    }
    {
        CharacterOldAnimationResRefInput in = { 0x6000, 0x00, "PRE", "UDRZ", '2', "WPM", "AX01",
            "SH01", "HL01", false, false, false, false, true };
        CheckCharacterOldAnimationResRef(ctx, in);
    }
    // Range 0x10: weapon pointer, its cell resRef validity, body-active gate.
    for (const uint16_t id : { static_cast<uint16_t>(0x6000), static_cast<uint16_t>(0x6402),
             static_cast<uint16_t>(0x6400) }) {
        for (const bool present : { false, true }) {
            for (const bool valid : { false, true }) {
                CharacterOldAnimationResRefInput in = { id, 0x10, "", "UDRZ", '2', "WPM", "AX01",
                    "SH01", "HL01", present, valid, false, false, true };
                CheckCharacterOldAnimationResRef(ctx, in);
            }
        }
    }
    // Range 0x20: shield pointer and gate.
    for (const uint16_t id : { static_cast<uint16_t>(0x6000), static_cast<uint16_t>(0x6402),
             static_cast<uint16_t>(0x6400) }) {
        for (const bool present : { false, true }) {
            CharacterOldAnimationResRefInput in = { id, 0x20, "", "UDRZ", '2', "WPM", "AX01",
                "SH01", "HL01", false, false, present, false, true };
            CheckCharacterOldAnimationResRef(ctx, in);
        }
    }
    // Range 0x30: equip-helmet flag, pointer and gate.
    for (const uint16_t id : { static_cast<uint16_t>(0x6000), static_cast<uint16_t>(0x6402),
             static_cast<uint16_t>(0x6400) }) {
        for (const bool equip : { false, true }) {
            for (const bool present : { false, true }) {
                CharacterOldAnimationResRefInput in = { id, 0x30, "", "UDRZ", '2', "WPL", "AX01",
                    "SH01", "HL01", false, false, false, present, equip };
                CheckCharacterOldAnimationResRef(ctx, in);
            }
        }
    }
}

void CharacterOldSndWalk(CaseContext& ctx)
{
    SweepSndWalkStandard<CGameAnimationTypeCharacterOld>(ctx, 0x6DD760, "CharacterOld", 0x6402);
}

void MonsterIcewindAnimationResRef(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0x2200), static_cast<uint16_t>(0x2201),
             static_cast<uint16_t>(0x2218), static_cast<uint16_t>(0x2228),
             static_cast<uint16_t>(0x2238), static_cast<uint16_t>(0x2278),
             static_cast<uint16_t>(0x2208), static_cast<uint16_t>(0x2248),
             static_cast<uint16_t>(0x2202), static_cast<uint16_t>(0x2B00),
             static_cast<uint16_t>(0x2B01), static_cast<uint16_t>(0x2B30),
             static_cast<uint16_t>(0x2B40), static_cast<uint16_t>(0x2B38),
             static_cast<uint16_t>(0x2B31), static_cast<uint16_t>(0x2B10),
             static_cast<uint16_t>(0x2B11), static_cast<uint16_t>(0xE000),
             static_cast<uint16_t>(0x0000) }) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonsterIcewind>(ctx, 0x6E5520, "MonsterIcewind",
            id, 0x00, "EIN", "");
    }
    for (const uint8_t range : { static_cast<uint8_t>(0x10), static_cast<uint8_t>(0x20),
             static_cast<uint8_t>(0x30) }) {
        CheckPlainAnimationResRef<CGameAnimationTypeMonsterIcewind>(ctx, 0x6E5520, "MonsterIcewind",
            0x2200, range, "EIN", "PRE");
    }
    CheckPlainAnimationResRef<CGameAnimationTypeMonsterIcewind>(ctx, 0x6E5520, "MonsterIcewind",
        0x2200, 0x00, "EIN", "PRE");
}

void MonsterIcewindSndWalk(CaseContext& ctx)
{
    CheckSndWalk<CGameAnimationTypeMonsterIcewind>(ctx, 0x6E5850, "MonsterIcewind", 0xEC0B, 1, 1u,
        false, 8);
    CheckSndWalk<CGameAnimationTypeMonsterIcewind>(ctx, 0x6E5850, "MonsterIcewind", 0xEC0B, 15, 42u,
        false, 8);
    static const uint16_t kNullIds[] = { 0xE000, 0xE010, 0xE020, 0xE030, 0xE040, 0xE050, 0xE240,
        0xE250, 0xE260, 0xE280, 0xE3B0, 0xE8A0, 0xE900, 0xE910, 0xE920, 0xEA20, 0xEB90, 0xEBA0,
        0xEBB0, 0xEBC0, 0xEBD0, 0xEBE0, 0xED20, 0xEF90 };
    for (const uint16_t id : kNullIds) {
        CheckSndWalk<CGameAnimationTypeMonsterIcewind>(ctx, 0x6E5850, "MonsterIcewind", id, 1, 1u,
            false);
    }
    for (const uint16_t id : { static_cast<uint16_t>(0xE100), static_cast<uint16_t>(0xE300),
             static_cast<uint16_t>(0xE600), static_cast<uint16_t>(0xE700),
             static_cast<uint16_t>(0xE800), static_cast<uint16_t>(0xEA00),
             static_cast<uint16_t>(0xEB00), static_cast<uint16_t>(0xEC00),
             static_cast<uint16_t>(0xEE00), static_cast<uint16_t>(0xF000) }) {
        SweepSndWalkStandard<CGameAnimationTypeMonsterIcewind>(ctx, 0x6E5850, "MonsterIcewind", id);
    }
}

void MonsterIcewindNewAnimationResRef(CaseContext& ctx)
{
    for (const uint8_t range : { static_cast<uint8_t>(0x00), static_cast<uint8_t>(0x10),
             static_cast<uint8_t>(0x20), static_cast<uint8_t>(0x30) }) {
        for (const char* initial : { "", "PRE" }) {
            CheckPlainAnimationResRef<CGameAnimationTypeMonsterIcewindNew>(ctx, 0x6ED7D0,
                "MonsterIcewindNew", 0xE000, range, "EINN", initial);
        }
    }
}

void MonsterIcewindNewSndWalk(CaseContext& ctx)
{
    for (const uint16_t id : { static_cast<uint16_t>(0xF100), static_cast<uint16_t>(0xF110),
             static_cast<uint16_t>(0xF10F), static_cast<uint16_t>(0xF11F) }) {
        for (const int index : { 0, 1, 15 }) {
            CheckSndWalk<CGameAnimationTypeMonsterIcewindNew>(ctx, 0x6ED8A0, "MonsterIcewindNew",
                id, static_cast<int16_t>(index), 1u, false);
        }
    }
    for (const uint16_t id : { static_cast<uint16_t>(0xF120), static_cast<uint16_t>(0xF00F),
             static_cast<uint16_t>(0xF308), static_cast<uint16_t>(0xE000),
             static_cast<uint16_t>(0x0000) }) {
        SweepSndWalkStandard<CGameAnimationTypeMonsterIcewindNew>(ctx, 0x6ED8A0,
            "MonsterIcewindNew", id);
    }
}

} // namespace

ORACLE_CASE("anim_types-6C2D70", AnkhegSequenceAndFrame);
ORACLE_CASE("anim_types-6DD5B0", CharacterOldSndArmor);
ORACLE_CASE("anim_types-6A3C60", FlyerCanLieDown);

ORACLE_CASE("anim_types-55D080", BaseAnimationResRef);
ORACLE_CASE("anim_types-55D140", BaseSndReady);
ORACLE_CASE("anim_types-55D150", BaseSndWalk);
ORACLE_CASE("anim_types-6A6EE0", AmbientStaticAnimationResRef);
ORACLE_CASE("anim_types-6A7BB0", AmbientAnimationResRef);
ORACLE_CASE("anim_types-6A7C90", AmbientSndWalk);
ORACLE_CASE("anim_types-6AB5B0", MonsterAnimationResRef);
ORACLE_CASE("anim_types-6AF870", MonsterOldAnimationResRef);
ORACLE_CASE("anim_types-6B14B0", MonsterLargeAnimationResRef);
ORACLE_CASE("anim_types-6B1580", MonsterLargeSndWalk);
ORACLE_CASE("anim_types-6B2B10", MonsterLarge16CurrentResRef);
ORACLE_CASE("anim_types-6B2F40", MonsterLarge16AnimationResRef);
ORACLE_CASE("anim_types-6B3020", MonsterLarge16SndReady);
ORACLE_CASE("anim_types-6B3090", MonsterLarge16SndWalk);
ORACLE_CASE("anim_types-6B5980", MonsterMultiCurrentResRef);
ORACLE_CASE("anim_types-6B61E0", MonsterMultiSndReady);
ORACLE_CASE("anim_types-6B62A0", MonsterMultiSndWalk);
ORACLE_CASE("anim_types-6B9CA0", MonsterMultiAnimationResRef);
ORACLE_CASE("anim_types-6BAE00", MonsterQuadrantCurrentResRef);
ORACLE_CASE("anim_types-6BB4F0", MonsterQuadrantAnimationResRef);
ORACLE_CASE("anim_types-6BB5D0", MonsterQuadrantSndReady);
ORACLE_CASE("anim_types-6BB670", MonsterQuadrantSndWalk);
ORACLE_CASE("anim_types-6BD6B0", MonsterLayeredCurrentResRef);
ORACLE_CASE("anim_types-6BE310", MonsterLayeredAnimationResRef);
ORACLE_CASE("anim_types-6BE3E0", MonsterLayeredSndWalk);
ORACLE_CASE("anim_types-6C0B00", MonsterLayeredSpellSndWalk);
ORACLE_CASE("anim_types-6C22F0", MonsterLayeredSpellAnimationResRef);
ORACLE_CASE("anim_types-6C2DA0", MonsterAnkhegCurrentResRef);
ORACLE_CASE("anim_types-6C5B00", CharacterCurrentResRef);
ORACLE_CASE("anim_types-6CBE50", CharacterAnimationResRef);
ORACLE_CASE("anim_types-6CC330", CharacterSndWalk);
ORACLE_CASE("anim_types-6D3DE0", CharacterOldCurrentResRef);
ORACLE_CASE("anim_types-6DD270", CharacterOldAnimationResRef);
ORACLE_CASE("anim_types-6DD760", CharacterOldSndWalk);
ORACLE_CASE("anim_types-6E5520", MonsterIcewindAnimationResRef);
ORACLE_CASE("anim_types-6E5850", MonsterIcewindSndWalk);
ORACLE_CASE("anim_types-6ED7D0", MonsterIcewindNewAnimationResRef);
ORACLE_CASE("anim_types-6ED8A0", MonsterIcewindNewSndWalk);
