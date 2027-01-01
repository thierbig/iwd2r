// The two creature-file upgrade steps, the original's against ours:
// UpgradeCreatureFileV20ToV21 (0x5A3DB0) and UpgradeCreatureFileV21ToV22
// (0x5A5060).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// 0x5A3DB0 is pure data: the input buffer is the source and the destination
// (the caller has already grown it by 0xCA), the body allocates a staging
// image with operator new[], copies it back, and touches no engine state.
// The buffers below are the ones tests/test_creature_upgrade.cpp pins: a
// full-tail V2.0 fighter, the minimal class-dispatch image for every class id
// (single, dual, triple, aliases, blank and unknown), the experience ladder,
// and the 264-byte effect stride when the last-block flag at 0x33 is set.
//
// 0x5A5060 reads only the spellcaster class switch and the four CInfGame
// spell tables (m_spells +0x4BF8, m_innateSpells +0x4C00, m_songs +0x4C08,
// m_shapeshifts +0x4C10) through g_pBaldurChitin (0x8CF6DC) -> m_pObjectGame
// (+0x1C54). Both sides get zeroed game blocks with the same tables planted:
// the original by exe offset, ours through its members. The buffers are the
// tests/test_creature_upgrade.cpp V2.1 images: a populated spellbook with
// memorized, group-known, song and obsolete entries, an empty spellbook (the
// pOldCreature NULL in-place path), and a cleric's spell landing in block 1.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CInfGame.h"
#include "CResRef.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kOriginalGameSize = 0x4C18;
constexpr size_t kOriginalSpellsOffset = 0x4BF8;
constexpr size_t kOriginalInnateOffset = 0x4C00;
constexpr size_t kOriginalSongsOffset = 0x4C08;
constexpr size_t kOriginalShapeshiftsOffset = 0x4C10;
constexpr size_t kResRefSize = 8;

using UpgradeV20Fn = BOOL(__fastcall*)(BYTE**, LONG*);
using UpgradeV21Fn = BOOL(__fastcall*)(BYTE**, LONG*, BYTE*, void*);
constexpr uintptr_t kUpgradeV20 = 0x5A3DB0;
constexpr uintptr_t kUpgradeV21 = 0x5A5060;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

BYTE PatternByte(size_t offset)
{
    return static_cast<BYTE>((offset * 13 + 7) & 0xFF);
}

void FillPattern(BYTE* buffer, size_t size)
{
    for (size_t i = 0; i < size; i++) {
        buffer[i] = PatternByte(i);
    }
}

void PutByte(BYTE* buffer, size_t offset, BYTE value)
{
    buffer[offset] = value;
}

void PutWord(BYTE* buffer, size_t offset, WORD value)
{
    std::memcpy(buffer + offset, &value, sizeof(value));
}

void PutDword(BYTE* buffer, size_t offset, DWORD value)
{
    std::memcpy(buffer + offset, &value, sizeof(value));
}

void PutResref(BYTE* buffer, size_t offset, const char* resref)
{
    std::memset(buffer + offset, ' ', 8);
    std::memcpy(buffer + offset, resref, std::strlen(resref));
}

void PutFlatEntry(BYTE* buffer, size_t offset, const char* resref, WORD level, WORD type)
{
    PutResref(buffer, offset, resref);
    PutWord(buffer, offset + 8, level);
    PutWord(buffer, offset + 10, type);
}

void PutKnownHeader(BYTE* buffer, size_t offset, WORD level, WORD type, DWORD start, DWORD count)
{
    PutWord(buffer, offset, level);
    PutWord(buffer, offset + 2, 0);
    PutWord(buffer, offset + 4, 0);
    PutWord(buffer, offset + 6, type);
    PutDword(buffer, offset + 8, start);
    PutDword(buffer, offset + 12, count);
}

void PutKnownEntry(BYTE* buffer, size_t offset, const char* resref, BYTE flag)
{
    PutResref(buffer, offset, resref);
    PutByte(buffer, offset + 8, flag);
}

void PutV21Skeleton(BYTE* buffer, size_t size, BYTE classByte, DWORD equip, DWORD items, DWORD itemCount,
    DWORD effects, DWORD effectCount, const char* dialog)
{
    FillPattern(buffer, size);
    std::memcpy(buffer, "CRE V2.1", 8);
    PutByte(buffer, 0x33, 0);
    PutByte(buffer, 0x387, classByte);
    PutDword(buffer, 0x3D2, equip);
    PutDword(buffer, 0x3D6, items);
    PutDword(buffer, 0x3DA, itemCount);
    PutDword(buffer, 0x3DE, effects);
    PutDword(buffer, 0x3E2, effectCount);
    PutResref(buffer, 0x3E6, dialog);
}

// Reports the first differing byte of two output images; returns true when
// the buffers are identical.
bool CompareBuffer(CaseContext& ctx, const std::vector<BYTE>& original, const std::vector<BYTE>& ours)
{
    if (original.size() != ours.size()) {
        ctx.Fail(ctx.Inputs(), "size " + std::to_string(original.size()),
            "size " + std::to_string(ours.size()));
        return false;
    }
    for (size_t i = 0; i < original.size(); i++) {
        if (original[i] != ours[i]) {
            char text[96];
            std::snprintf(text, sizeof(text), "byte 0x%X: original %02X, ours %02X", static_cast<unsigned>(i),
                original[i], ours[i]);
            ctx.Fail(ctx.Inputs(), std::string(text), "differs");
            return false;
        }
    }
    return true;
}

void CompareCall(CaseContext& ctx, const std::string& label, const std::vector<BYTE>& original,
    const std::vector<BYTE>& ours, BOOL originalRet, BOOL oursRet, LONG originalSize, LONG oursSize,
    const BYTE* originalPtr, const BYTE* oursPtr, const BYTE* originalStart, const BYTE* oursStart)
{
    ctx.SetInputs(label);
    ctx.CountInputs(1);
    oracle::Compare(ctx, originalRet != 0, oursRet != 0);
    std::string saved = ctx.Inputs();
    ctx.SetInputs(saved + ", *plSize");
    oracle::Compare(ctx, originalSize, oursSize);
    ctx.SetInputs(saved + ", *ppCreature");
    oracle::Compare(ctx, originalPtr == originalStart, oursPtr == oursStart);
    ctx.SetInputs(saved + ", output image");
    CompareBuffer(ctx, original, ours);
    ctx.SetInputs(saved);
}

// ---------------------------------------------------------------------------
// 0x5A3DB0 UpgradeCreatureFileV20ToV21

struct V20Case {
    std::string label;
    std::vector<BYTE> input;
};

// The full-tail V2.0 fighter (tests/test_creature_upgrade.cpp): one flat
// spell, one known header with two pool entries, one item and two 48-byte
// effects, class byte 2 and XP 0xFA1.
std::vector<BYTE> V20FullFighter()
{
    const LONG nNewSize = 0x516;
    std::vector<BYTE> buffer(nNewSize);
    BYTE* pCreature = buffer.data();
    FillPattern(pCreature, nNewSize);
    std::memcpy(pCreature, "CRE V2.0", 8);
    PutDword(pCreature, 0x14, 0xFA1);
    PutByte(pCreature, 0x33, 0);
    PutByte(pCreature, 0x2DB, 2);
    PutByte(pCreature, 0x234, 5);

    PutDword(pCreature, 0x308, 0x33C);
    PutDword(pCreature, 0x30C, 1);
    PutDword(pCreature, 0x310, 0x348);
    PutDword(pCreature, 0x314, 1);
    PutDword(pCreature, 0x318, 0x358);
    PutDword(pCreature, 0x31C, 2);
    PutDword(pCreature, 0x320, 0x370);
    PutDword(pCreature, 0x324, 0x3D8);
    PutDword(pCreature, 0x328, 1);
    PutDword(pCreature, 0x32C, 0x3EC);
    PutDword(pCreature, 0x330, 2);
    PutResref(pCreature, 0x334, "DRAGDG01");
    PutDword(pCreature, 0x354, 2);
    return buffer;
}

// The 264-byte effect stride: the same layout with the last-block flag set
// and one effect (0x4F4 + 0xCA = 0x5BE).
std::vector<BYTE> V20WideEffects()
{
    const LONG nNewSize = 0x5BE;
    std::vector<BYTE> buffer(nNewSize);
    BYTE* pCreature = buffer.data();
    FillPattern(pCreature, nNewSize);
    std::memcpy(pCreature, "CRE V2.0", 8);
    PutDword(pCreature, 0x14, 0xFA1);
    PutByte(pCreature, 0x33, 1);
    PutByte(pCreature, 0x2DB, 2);
    PutByte(pCreature, 0x234, 5);

    PutDword(pCreature, 0x308, 0x33C);
    PutDword(pCreature, 0x30C, 1);
    PutDword(pCreature, 0x310, 0x348);
    PutDword(pCreature, 0x314, 1);
    PutDword(pCreature, 0x318, 0x358);
    PutDword(pCreature, 0x31C, 2);
    PutDword(pCreature, 0x320, 0x370);
    PutDword(pCreature, 0x324, 0x3D8);
    PutDword(pCreature, 0x328, 1);
    PutDword(pCreature, 0x32C, 0x3EC);
    PutDword(pCreature, 0x330, 1);
    PutResref(pCreature, 0x334, "DRAGDG01");
    PutDword(pCreature, 0x354, 2);
    return buffer;
}

// The minimal V2.0 image: every section count zero, the equipment header at
// 0x33C the only tail block (rebuilt 0x68 bytes land at 0x3EE..0x456).
std::vector<BYTE> V20Minimal(BYTE nClass, BYTE nFirst, BYTE nSecond, BYTE nThird, DWORD xp)
{
    const LONG nSize = 0x456;
    std::vector<BYTE> buffer(nSize);
    BYTE* pCreature = buffer.data();
    FillPattern(pCreature, nSize);
    std::memcpy(pCreature, "CRE V2.0", 8);
    PutDword(pCreature, 0x14, xp);
    PutByte(pCreature, 0x2DB, nClass);
    PutByte(pCreature, 0x234, nFirst);
    PutByte(pCreature, 0x235, nSecond);
    PutByte(pCreature, 0x236, nThird);

    PutDword(pCreature, 0x308, 0x33C);
    PutDword(pCreature, 0x30C, 0);
    PutDword(pCreature, 0x310, 0x33C);
    PutDword(pCreature, 0x314, 0);
    PutDword(pCreature, 0x318, 0x33C);
    PutDword(pCreature, 0x31C, 0);
    PutDword(pCreature, 0x320, 0x33C);
    PutDword(pCreature, 0x324, 0x33C);
    PutDword(pCreature, 0x328, 0);
    PutDword(pCreature, 0x32C, 0x33C);
    PutDword(pCreature, 0x330, 0);
    PutResref(pCreature, 0x334, "DLGTEST");
    return buffer;
}

void CheckV20(CaseContext& ctx, const std::string& label, const std::vector<BYTE>& input)
{
    std::vector<BYTE> original = input;
    BYTE* originalPtr = original.data();
    LONG originalSize = static_cast<LONG>(input.size());
    BOOL originalRet = FALSE;
    ctx.SetInputs(label + ", original");
    ctx.CallOriginal([&] {
        originalRet = reinterpret_cast<UpgradeV20Fn>(kUpgradeV20)(&originalPtr, &originalSize);
    });

    std::vector<BYTE> ours = input;
    BYTE* oursPtr = ours.data();
    LONG oursSize = static_cast<LONG>(input.size());
    const BOOL oursRet = UpgradeCreatureFileV20ToV21(&oursPtr, &oursSize);

    CompareCall(ctx, label, original, ours, originalRet, oursRet, originalSize, oursSize, originalPtr,
        oursPtr, original.data(), ours.data());
}

void UpgradeV20(CaseContext& ctx)
{
    CheckV20(ctx, "full-tail V2.0 fighter", V20FullFighter());
    CheckV20(ctx, "V2.0 wide effects stride", V20WideEffects());

    CheckV20(ctx, "class 1 mage 7", V20Minimal(1, 7, 0, 0, 0));
    CheckV20(ctx, "class 202 alias mage 4", V20Minimal(202, 4, 0, 0, 0));
    CheckV20(ctx, "class 2 fighter 5", V20Minimal(2, 5, 0, 0, 0));
    CheckV20(ctx, "class 2 fighter level 0", V20Minimal(2, 0, 0, 0, 0));
    CheckV20(ctx, "class 0 blank", V20Minimal(0, 6, 0, 0, 0));
    CheckV20(ctx, "class 255 blank", V20Minimal(0xFF, 6, 0, 0, 0));
    CheckV20(ctx, "class 250 unknown", V20Minimal(250, 6, 0, 0, 0));
    CheckV20(ctx, "class 4 thief 6", V20Minimal(4, 6, 0, 0, 0));
    CheckV20(ctx, "class 6 paladin 8", V20Minimal(6, 8, 0, 0, 0));
    CheckV20(ctx, "class 7 F/M 12/3", V20Minimal(7, 12, 3, 0, 0));
    CheckV20(ctx, "class 14 C/M 10/4", V20Minimal(14, 10, 4, 0, 0));
    CheckV20(ctx, "class 10 F/M/T 9/9/9", V20Minimal(10, 9, 9, 9, 0));
    CheckV20(ctx, "class 17 F/M/C 12/12/12", V20Minimal(17, 12, 12, 12, 0));
    CheckV20(ctx, "class 11 druid 8", V20Minimal(11, 8, 0, 0, 0));
    CheckV20(ctx, "class 12 ranger 9", V20Minimal(12, 9, 0, 0, 0));
    CheckV20(ctx, "class 19 sorcerer 6", V20Minimal(19, 6, 0, 0, 0));
    CheckV20(ctx, "class 20 monk 3", V20Minimal(20, 3, 0, 0, 0));
    // Dual/triple classes with levels at the halving/thirds floor of 1..3.
    CheckV20(ctx, "class 7 F/M 3/3 floor", V20Minimal(7, 3, 3, 0, 0));
    CheckV20(ctx, "class 10 F/M/T 2/2/2 floor", V20Minimal(10, 2, 2, 2, 0));
    CheckV20(ctx, "class 17 F/M/C 1/1/1 floor", V20Minimal(17, 1, 1, 1, 0));

    // The XP ladder boundaries (signed-compare thresholds, both sides of each).
    static const DWORD kXp[] = { 0, 1, 0x3C, 0x3D, 0x5A, 0x5B, 0x78, 0x79, 0xAF, 0xB0, 0x1A4, 0x1A5, 0x578, 0x579,
        0x7D0, 0x7D1, 0xFA0, 0xFA1, 0x1770, 0x1771, 0x1F40, 0x1F41, 0x2710, 0x2711, 0x2EE0, 0x2EE1, 0x3A98, 0x3A99,
        0x4E20, 0x4E21, 0x7530, 0x7531, 0xC350, 0xC351 };
    for (const DWORD xp : kXp) {
        CheckV20(ctx, "XP " + std::to_string(xp), V20Minimal(2, 5, 0, 0, xp));
    }
}

// ---------------------------------------------------------------------------
// 0x5A5060 UpgradeCreatureFileV21ToV22

// The original's spell tables are four {CResRef* m_pList; UINT m_nCount}
// slots at the exe's CInfGame offsets. Ours are the same members in a zeroed
// CInfGame block. Both sides point at the same logical resref lists.
struct SpellTables {
    std::vector<CResRef> spells;
    std::vector<CResRef> innate;
    std::vector<CResRef> songs;
    std::vector<CResRef> shapeshifts;
};

void FillOriginalTable(uint8_t* game, size_t offset, const std::vector<CResRef>& list, std::vector<uint8_t>& storage)
{
    storage.resize(list.size() * kResRefSize);
    for (size_t i = 0; i < list.size(); i++) {
        std::memcpy(storage.data() + i * kResRefSize, list[i].GetResRef(), kResRefSize);
    }
    if (storage.empty()) {
        PutDword(game, offset, 0);
    } else {
        PutDword(game, offset, static_cast<DWORD>(reinterpret_cast<uintptr_t>(storage.data())));
    }
    PutDword(game, offset + 4, static_cast<DWORD>(list.size()));
}

void FillOurGame(CInfGame* game, const SpellTables& tables)
{
    game->m_spells.m_pList = const_cast<CResRef*>(tables.spells.data());
    game->m_spells.m_nCount = static_cast<UINT>(tables.spells.size());
    game->m_innateSpells.m_pList = const_cast<CResRef*>(tables.innate.data());
    game->m_innateSpells.m_nCount = static_cast<UINT>(tables.innate.size());
    game->m_songs.m_pList = const_cast<CResRef*>(tables.songs.data());
    game->m_songs.m_nCount = static_cast<UINT>(tables.songs.size());
    game->m_shapeshifts.m_pList = const_cast<CResRef*>(tables.shapeshifts.data());
    game->m_shapeshifts.m_nCount = static_cast<UINT>(tables.shapeshifts.size());
}

struct OurGlobalsReset {
    CBaldurChitin* baldur = g_pBaldurChitin;
    ~OurGlobalsReset() { g_pBaldurChitin = baldur; }
};

void CheckV21(CaseContext& ctx, const std::string& label, const std::vector<BYTE>& oldImage, LONG newSize,
    const SpellTables& tables, bool noRealloc)
{
    // Original side: zeroed chitin -> game with the four tables at exe offsets.
    uint8_t* originalChitin = OriginalBlock(0x1C58);
    uint8_t* originalGame = nullptr;
    std::vector<uint8_t> spills[4];
    ctx.SetInputs(label + ", allocating the original's game fixture");
    ctx.CallOriginal([&] {
        originalGame = OriginalBlock(kOriginalGameSize);
        PutDword(originalChitin, kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalGame)));
        PutDword(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalChitin)));
        FillOriginalTable(originalGame, kOriginalSpellsOffset, tables.spells, spills[0]);
        FillOriginalTable(originalGame, kOriginalInnateOffset, tables.innate, spills[1]);
        FillOriginalTable(originalGame, kOriginalSongsOffset, tables.songs, spills[2]);
        FillOriginalTable(originalGame, kOriginalShapeshiftsOffset, tables.shapeshifts, spills[3]);
    });

    // Ours: zeroed CBaldurChitin/CInfGame blocks; our global is pointed at
    // them for the duration and restored by OurGlobalsReset.
    OurGlobalsReset reset;
    auto* oursChitin = reinterpret_cast<CBaldurChitin*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(oursChitin, 0, sizeof(CBaldurChitin));
    auto* oursGame = reinterpret_cast<CInfGame*>(::operator new(sizeof(CInfGame)));
    std::memset(oursGame, 0, sizeof(CInfGame));
    FillOurGame(oursGame, tables);
    oursChitin->m_pObjectGame = oursGame;
    g_pBaldurChitin = oursChitin;

    // Original: a copy of the V2.1 image at the front of the already-grown
    // destination (or the same buffer when noRealloc).
    std::vector<BYTE> originalDest(newSize, 0xAA);
    std::vector<BYTE> originalSource = oldImage;
    BYTE* originalPtr = originalDest.data();
    LONG originalSize = newSize;
    BYTE* originalOld = noRealloc ? originalDest.data() : originalSource.data();
    LONG originalUnused = 0x12345678;
    if (noRealloc) {
        std::memcpy(originalDest.data(), oldImage.data(), oldImage.size());
    }
    BOOL originalRet = FALSE;
    ctx.SetInputs(label + ", original");
    ctx.CallOriginal([&] {
        originalRet = reinterpret_cast<UpgradeV21Fn>(kUpgradeV21)(&originalPtr, &originalSize,
            originalOld == originalDest.data() ? nullptr : originalOld, &originalUnused);
    });

    // Ours: the same layout.
    std::vector<BYTE> oursDest(newSize, 0xAA);
    std::vector<BYTE> oursSource = oldImage;
    BYTE* oursPtr = oursDest.data();
    LONG oursSize = newSize;
    BYTE* oursOld = noRealloc ? nullptr : oursSource.data();
    if (noRealloc) {
        std::memcpy(oursDest.data(), oldImage.data(), oldImage.size());
    }
    LONG oursUnused = 0x12345678;
    const BOOL oursRet = UpgradeCreatureFileV21ToV22(&oursPtr, &oursSize, oursOld, &oursUnused);

    ctx.SetInputs(label);
    ctx.CountInputs(1);
    oracle::Compare(ctx, originalRet != 0, oursRet != 0);
    ctx.SetInputs(label + ", *plSize");
    oracle::Compare(ctx, originalSize, oursSize);
    ctx.SetInputs(label + ", *ppCreature");
    oracle::Compare(ctx, originalPtr == originalDest.data(), oursPtr == oursDest.data());
    ctx.SetInputs(label + ", fourth argument untouched");
    oracle::Compare(ctx, originalUnused, oursUnused);
    ctx.SetInputs(label + ", output image");
    CompareBuffer(ctx, originalDest, oursDest);
    ctx.SetInputs(label);
}

// The populated V2.1 image from tests/test_creature_upgrade.cpp: flat list of
// three (grouped, song, obsolete), two known headers, five pool entries; two
// items and one 0x30 effect in the tail.
std::vector<BYTE> V21Populated()
{
    std::vector<BYTE> oldBuf(0x52E);
    PutV21Skeleton(oldBuf.data(), oldBuf.size(), 5, 0x46E, 0x4D6, 2, 0x4FE, 1, "DLGTST01");
    PutDword(oldBuf.data(), 0x3BA, 0x3EE);
    PutDword(oldBuf.data(), 0x3BE, 3);
    PutFlatEntry(oldBuf.data(), 0x3EE, "ZZTSTAA1", 1, 0);
    PutFlatEntry(oldBuf.data(), 0x3FA, "ZZTSTBB2", 0, 2);
    PutFlatEntry(oldBuf.data(), 0x406, "ZZTSTCC3", 2, 0);
    PutDword(oldBuf.data(), 0x3C2, 0x412);
    PutDword(oldBuf.data(), 0x3C6, 2);
    PutKnownHeader(oldBuf.data(), 0x412, 1, 0, 0, 3);
    PutKnownHeader(oldBuf.data(), 0x422, 3, 2, 3, 2);
    PutDword(oldBuf.data(), 0x3CA, 0x432);
    PutKnownEntry(oldBuf.data(), 0x432, "ZZTSTAA1", 1);
    PutKnownEntry(oldBuf.data(), 0x43E, "ZZTSTD44", 0);
    PutKnownEntry(oldBuf.data(), 0x44A, "ZZTSTFF6", 1);
    PutKnownEntry(oldBuf.data(), 0x456, "ZZTSTBB2", 1);
    PutKnownEntry(oldBuf.data(), 0x462, "ZZTSTEE5", 0);
    return oldBuf;
}

// The empty V2.1 image: no spells at all, class byte 0, equipment the only
// tail block; the caller's no-realloc path (pOldCreature NULL).
std::vector<BYTE> V21Empty()
{
    std::vector<BYTE> oldBuf(0x456);
    PutV21Skeleton(oldBuf.data(), oldBuf.size(), 0, 0x3EE, 0x456, 0, 0x456, 0, "DLGEMP01");
    PutDword(oldBuf.data(), 0x3BA, 0x3EE);
    PutDword(oldBuf.data(), 0x3BE, 0);
    PutDword(oldBuf.data(), 0x3C2, 0x3EE);
    PutDword(oldBuf.data(), 0x3C6, 0);
    PutDword(oldBuf.data(), 0x3CA, 0x3EE);
    return oldBuf;
}

// One cleric spell at level 2: class 3, no known list.
std::vector<BYTE> V21Cleric()
{
    std::vector<BYTE> oldBuf(0x462);
    PutV21Skeleton(oldBuf.data(), oldBuf.size(), 3, 0x3FA, 0x462, 0, 0x462, 0, "DLGCLR01");
    PutDword(oldBuf.data(), 0x3BA, 0x3EE);
    PutDword(oldBuf.data(), 0x3BE, 1);
    PutFlatEntry(oldBuf.data(), 0x3EE, "ZZTSTGG7", 2, 0);
    PutDword(oldBuf.data(), 0x3C2, 0x3FA);
    PutDword(oldBuf.data(), 0x3C6, 0);
    PutDword(oldBuf.data(), 0x3CA, 0x3FA);
    return oldBuf;
}

void UpgradeV21(CaseContext& ctx)
{
    {
        SpellTables tables;
        tables.spells = { CResRef("ZZTSTAA1"), CResRef("ZZTSTFF6") };
        tables.songs = { CResRef("ZZTSTBB2"), CResRef("ZZTSTEE5") };
        CheckV21(ctx, "populated V2.1 spellbook", V21Populated(), 0x966, tables, false);
    }
    {
        SpellTables tables;
        CheckV21(ctx, "empty V2.1 spellbook (no-realloc, class 0)", V21Empty(), 0x8EE, tables, true);
    }
    {
        SpellTables tables;
        tables.spells = { CResRef("ZZTSTGG7") };
        CheckV21(ctx, "cleric V2.1 flat spell", V21Cleric(), 0x8FE, tables, false);
    }
    // Class-byte normalization and caster dispatch across every caster class
    // with a flat spell the table knows, plus a non-caster class.
    static const BYTE kCasters[] = { 2, 3, 4, 7, 8, 10, 11, 0, 0xFF, 5, 9 };
    for (const BYTE cls : kCasters) {
        std::vector<BYTE> oldBuf(0x462);
        PutV21Skeleton(oldBuf.data(), oldBuf.size(), cls, 0x3FA, 0x462, 0, 0x462, 0, "DLGCLS01");
        PutDword(oldBuf.data(), 0x3BA, 0x3EE);
        PutDword(oldBuf.data(), 0x3BE, 1);
        PutFlatEntry(oldBuf.data(), 0x3EE, "ZZTSP101", 2, 0);
        PutDword(oldBuf.data(), 0x3C2, 0x3FA);
        PutDword(oldBuf.data(), 0x3C6, 0);
        PutDword(oldBuf.data(), 0x3CA, 0x3FA);
        SpellTables tables;
        tables.spells = { CResRef("ZZTSP101") };
        CheckV21(ctx, "class byte " + std::to_string(cls), oldBuf, 0x8FE, tables, false);
    }
}

} // namespace

ORACLE_CASE("creature_upgrade/v20_to_v21", UpgradeV20);
ORACLE_CASE("creature_upgrade/v21_to_v22", UpgradeV21);
