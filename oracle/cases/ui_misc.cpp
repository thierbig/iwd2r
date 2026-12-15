// The ui-misc stream's pure functions, the original's against ours:
// CGameSprite's dexterity bonus to the armour class (0x723EA0),
// CUtil::FindOneOf (0x781180) and CRuleTables' hit points per level from
// constitution (0x542EC0).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures:
// - 0x723EA0 reads, with no armour (+0x4ADC): DEX (+0x97A), the derived
//   general state (+0x920, STATE_BLIND) and the feats (+0x75C, Blind Fight
//   through 0x763150); GetAbilityScoreModifier (0x542510) is called on
//   g_pBaldurChitin (0x8CF6DC) -> m_pObjectGame (0x1C54) and reads nothing
//   of it. As combat/armor_class: the original's sprite is a zeroed block
//   from its operator new with those members set (R10b), g_pBaldurChitin a
//   zeroed chitin holding a zeroed game; ours zeroed storage of our classes'
//   sizes with the same members, g_pBaldurChitin put back to null at the
//   end.
// - FindOneOf reads g_pChitin (0x8CF6D8) + 0x1A0 (Double Byte Character
//   Support) and calls IsDBCSLeadByte. The original's is the system's (the
//   host's ANSI code page); ours is the shim's stub (platform/
//   win32_stubs.cpp), FALSE for every byte unless a test installs a lead
//   byte table. So the case covers the single-byte behaviour only: with
//   the flag on, no separator is removed and no byte skipped (the input's
//   high bytes are not lead bytes on the host, or the two would differ).
//   The double-byte paths have the unit test (tests/test_ui_misc.cpp).
//   Both strings are original CStrings from its constructor (0x7FCC88) in
//   leaked memory (R10a); the original copies the separators (0x7FC98F, the
//   copy constructor) into their argument's slot (0x7811A5).
// - 0x542EC0 reads neither `this` nor the class (zeroed blocks).
//
// Calling conventions (objdump of the vanilla exe): 0x723EA0 __thiscall
// without arguments, plain ret; FindOneOf __cdecl (const CString&, const
// CString&, int), plain ret; 0x542EC0
// __thiscall with four stack arguments, `ret 0x10`.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "C2DArray.h"
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CChitin.h"
#include "CGameSprite.h"
#include "CImm.h"
#include "CInfCursor.h"
#include "CInfGame.h"
#include "CResCell.h"
#include "CResMosaic.h"
#include "CRuleTables.h"
#include "CScreenCharacter.h"
#include "CScreenOptions.h"
#include "CUIControlButtonPlusMinus.h"
#include "CUIControlFactory.h"
#include "CUIControlScrollBar.h"
#include "CUIPanel.h"
#include "CUtil.h"
#include "CVidFont.h"
#include "CVidMosaic.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/cases/oracle_hooks.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
// CString::CString(LPCSTR) (0x7FCC88): this in ecx, the text at [esp+4],
// ret 4.
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

using DexArmorClassFn = int32_t(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kDexArmorClass = 0x723EA0;

using FindOneOfFn = int32_t(__cdecl*)(const void* sString, const void* sSeparators, int32_t start);
constexpr uintptr_t kFindOneOf = 0x781180;

using HpConBonusFn = void(__fastcall*)(const void* self, void* edx, uint32_t nClass, uint32_t nCON, int32_t* bonus,
    int32_t* rolls);
constexpr uintptr_t kHpConBonus = 0x542EC0;

constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kChitin = 0x8CF6D8;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kDbcsOffset = 0x1A0;

constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kGeneralStateOffset = 0x920;
constexpr size_t kDexOffset = 0x97A;
constexpr size_t kFeatsOffset = 0x75C;
constexpr size_t kRuleTablesSize = 0x1B58;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

void SetOriginalPointer(uintptr_t global, const void* value)
{
    const uint32_t pointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(value));
    std::memcpy(reinterpret_cast<void*>(global), &pointer, 4);
}

struct OurGlobalsReset {
    ~OurGlobalsReset()
    {
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
};

// 0x723EA0 with DEX -5..60, blind or not, with or without Blind Fight and
// other feats set; --iterations random states.
void DexArmorClass(CaseContext& ctx)
{
    OurGlobalsReset reset;
    uint8_t* original = nullptr;
    ctx.SetInputs("building the original's sprite block and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        original = OriginalBlock(kSpriteBlockSize);
        uint8_t* chitin = OriginalBlock(kObjectGameOffset + 4);
        uint8_t* game = OriginalBlock(0x100);
        const uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game));
        std::memcpy(chitin + kObjectGameOffset, &gamePointer, 4);
        SetOriginalPointer(kBaldurChitin, chitin);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);
    auto* chitin = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    auto* game = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(game, 0, sizeof(CInfGame));
    reinterpret_cast<CBaldurChitin*>(chitin)->m_pObjectGame = reinterpret_cast<CInfGame*>(game);
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitin);

    uint64_t state = ctx.seed ^ 0x723EA0ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };

    auto check = [&](int16_t dex, uint32_t generalState, uint32_t feats) {
        ctx.SetInputs("DEX " + std::to_string(dex) + ", general state " + std::to_string(generalState) + ", feats "
            + std::to_string(feats));
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            std::memcpy(original + kGeneralStateOffset, &generalState, 4);
            std::memcpy(original + kDexOffset, &dex, 2);
            std::memcpy(original + kFeatsOffset, &feats, 4);
            originalResult = reinterpret_cast<DexArmorClassFn>(kDexArmorClass)(original, nullptr);
        });
        ours->m_derivedStats.m_generalState = generalState;
        ours->m_derivedStats.m_nDEX = dex;
        ours->m_baseStats.m_feats[0] = feats;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, static_cast<int32_t>(ours->sub_723EA0()));
    };

    const uint32_t states[] = { 0, STATE_BLIND, STATE_BLIND | STATE_INVISIBLE, STATE_INVISIBLE, 0xFFFFFFFFu };
    const uint32_t featSets[] = { 0, 1u << CGAMESPRITE_FEAT_BLIND_FIGHT, 0xFFFFFFFFu, 0xFFFFFFFFu & ~(1u << CGAMESPRITE_FEAT_BLIND_FIGHT) };
    for (int16_t dex = -5; dex <= 60; dex++) {
        for (uint32_t generalState : states) {
            for (uint32_t feats : featSets) {
                check(dex, generalState, feats);
            }
        }
    }
    for (long long n = 0; n < ctx.iterations; n++) {
        check(static_cast<int16_t>(next() % 81) - 10, next(), next());
    }
}

// FindOneOf over strings of letters, separators and high bytes, every start
// from -1 to past the end, with Double Byte Character Support off and on
// (no lead bytes on either side; see the fixtures); then --iterations
// random cases.
void FindOneOf(CaseContext& ctx)
{
    OurGlobalsReset reset;
    uint8_t* originalChitin = nullptr;
    ctx.SetInputs("building the original's g_pChitin");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kDbcsOffset + 4);
        SetOriginalPointer(kChitin, originalChitin);
    });
    auto* chitin = static_cast<unsigned char*>(::operator new(sizeof(CChitin)));
    std::memset(chitin, 0, sizeof(CChitin));
    g_pChitin = reinterpret_cast<CChitin*>(chitin);

    uint64_t state = ctx.seed ^ 0x781180ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const char alphabet[] = "ab,.; :\xA1\xE9\x82";

    auto check = [&](const std::string& sString, const std::string& sSeparators, int32_t start, int32_t dbcs) {
        ctx.SetInputs("FindOneOf(\"" + sString + "\", \"" + sSeparators + "\", " + std::to_string(start) + "), DBCS "
            + std::to_string(dbcs));
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            std::memcpy(originalChitin + kDbcsOffset, &dbcs, 4);
            void* original = reinterpret_cast<OriginalNewFn>(kOriginalNew)(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(original, nullptr, sString.c_str());
            void* originalSeparators = reinterpret_cast<OriginalNewFn>(kOriginalNew)(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(originalSeparators, nullptr, sSeparators.c_str());
            originalResult = reinterpret_cast<FindOneOfFn>(kFindOneOf)(original, originalSeparators, start);
        });
        g_pChitin->field_1A0 = dbcs;
        ctx.CountInputs(1);
        oracle::Compare(ctx,
            originalResult,
            static_cast<int32_t>(CUtil::FindOneOf(CString(sString.c_str()), CString(sSeparators.c_str()), start)));
    };

    const char* strings[] = { "", "a", ",", "a,b.c", "abc", "abcdefghijklmnopqrstuvwxyz;", "\xA1,b,c", "a b:c" };
    const char* separators[] = { "", ",", ",.", ";", " :", "xyz", "\xA1" };
    for (const char* sString : strings) {
        for (const char* sSeparators : separators) {
            const int32_t length = static_cast<int32_t>(std::strlen(sString));
            for (int32_t start = -1; start <= length + 1; start++) {
                check(sString, sSeparators, start, 0);
                check(sString, sSeparators, start, 1);
            }
        }
    }
    for (long long n = 0; n < ctx.iterations; n++) {
        std::string sString;
        std::string sSeparators;
        const uint32_t stringLength = next() % 40;
        const uint32_t separatorLength = next() % 5;
        for (uint32_t i = 0; i < stringLength; i++) {
            sString += alphabet[next() % (sizeof(alphabet) - 1)];
        }
        for (uint32_t i = 0; i < separatorLength; i++) {
            sSeparators += alphabet[next() % (sizeof(alphabet) - 1)];
        }
        check(sString, sSeparators, static_cast<int32_t>(next() % (stringLength + 2)), static_cast<int32_t>(next() % 2));
    }
}

// 0x542EC0 for every CON byte with classes 0..12; --iterations random pairs.
void HpConBonus(CaseContext& ctx)
{
    void* original = nullptr;
    ctx.SetInputs("building the original's CRuleTables block");
    ctx.CallOriginal([&] { original = OriginalBlock(kRuleTablesSize); });
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CRuleTables)));
    std::memset(storage, 0, sizeof(CRuleTables));
    const CRuleTables* ours = reinterpret_cast<const CRuleTables*>(storage);

    auto check = [&](uint32_t nClass, uint32_t nCON) {
        ctx.SetInputs("sub_542EC0(" + std::to_string(nClass) + ", " + std::to_string(nCON) + ")");
        int32_t originalBonus = 0x55555555;
        int32_t originalRolls = 0x55555555;
        ctx.CallOriginal([&] {
            reinterpret_cast<HpConBonusFn>(kHpConBonus)(original, nullptr, nClass, nCON, &originalBonus, &originalRolls);
        });
        INT oursBonus = 0x55555555;
        INT oursRolls = 0x55555555;
        ours->sub_542EC0(static_cast<BYTE>(nClass), static_cast<BYTE>(nCON), oursBonus, oursRolls);
        ctx.CountInputs(1);
        oracle::Compare(ctx,
            std::to_string(originalBonus) + " " + std::to_string(originalRolls),
            std::to_string(oursBonus) + " " + std::to_string(oursRolls));
    };

    for (uint32_t nClass = 0; nClass <= 12; nClass++) {
        for (uint32_t nCON = 0; nCON <= 255; nCON++) {
            check(nClass, nCON);
        }
    }
    uint64_t state = ctx.seed ^ 0x542EC0ull;
    for (long long n = 0; n < ctx.iterations; n++) {
        const uint32_t nClass = static_cast<uint32_t>(oracle::SplitMix64(&state));
        const uint32_t nCON = static_cast<uint32_t>(oracle::SplitMix64(&state));
        check(nClass & 0xFF, nCON & 0xFF);
    }
}

// CImm::sub_7C3020 (0x7C3020), the composition window's rect (report-T80.md
// §2.10; WSO calls it GetCompositionWindowRect): the mosaic's size, three
// lines of the edit's font plus the padding either side clamped to the
// mosaic's height, placed against the panel and the edit. It reads the mosaic
// through CVidMosaic::GetSize, whose Demand/Release go through the chitin's
// resource manager: the synthetic CResMosaic is flagged in memory (see the
// side-specific flags below) with a high m_nID, so CDimm::InternalDemand
// hands back m_pData without a file, and a 0x40-byte MOS blob (the magic, the
// version and the sizes Parse reads) is all the resource needs. The original's static PADDING
// (0xA09FC0, 3/3, its startup's initializer at 0x7C2630) is written here:
// the runner does not run the exe's static initializers.
//
// The original is __thiscall with its CRect return by hidden pointer: `this`
// in ecx and the pointer first on the stack ([ebp+4], then the five
// arguments). A __thiscall function-pointer type cannot express that - MSVC's
// own struct-return ABI for it puts the pointer in ecx and `this` on the
// stack, as the built oracle's call site showed - so the call keeps the
// house __fastcall shape (this in ecx, edx unused) with the rect pointer as
// an explicit stack argument, which reproduces the original's layout.
using CompositionWindowRectFn = void(__fastcall*)(void* self, void* edx, CRect* pRect, const CPoint* ptPanel,
    const CSize* panelSize, const CPoint* ptEdit, const CSize* editSize, int16_t nFontHeight);
constexpr uintptr_t kCompositionWindowRect = 0x7C3020;
constexpr uintptr_t kPadding = 0xA09FC0;
constexpr size_t kImmBlockSize = 0x140;
constexpr size_t kImmMosaicOffset = 0x13C;
constexpr size_t kMosaicBlockSize = 0xC0;
constexpr size_t kMosaicResOffset = 0xA4;
constexpr size_t kMosaicDoubleOffset = 0xB0;
constexpr size_t kResBlockSize = 0x80;
constexpr size_t kResFlagsOffset = 0x04;
constexpr size_t kResDataOffset = 0x08;
constexpr size_t kResSizeOffset = 0x14;
constexpr size_t kResField18Offset = 0x18;
constexpr size_t kResField44Offset = 0x44;
constexpr size_t kResIdOffset = 0x4C;
constexpr size_t kMosSize = 0x40;
constexpr size_t kChitinSize = 0x2000;

// The mosaic's size in the MOS header (0x7805D0 reads it).
void PutMosaicSize(uint8_t* at, uint16_t nWidth, uint16_t nHeight)
{
    std::memcpy(at + 8, &nWidth, 2);
    std::memcpy(at + 0xA, &nHeight, 2);
}

// Mosaic sizes, panel and edit points/sizes and the font height swept in
// the branches' directions (the mosaic smaller or larger than the panel, the
// edit reaching past the panel or not, negative edit offsets); then
// --iterations random ones. The four edges are compared.
void CompositionWindowRect(CaseContext& ctx)
{
    uint8_t* chitin = nullptr;
    uint8_t* imm = nullptr;
    uint8_t* mosaic = nullptr;
    uint8_t* res = nullptr;
    uint8_t* mos = nullptr;
    ctx.SetInputs("building the original's chitin, CImm, mosaic and resource");
    ctx.CallOriginal([&] {
        chitin = OriginalBlock(kChitinSize);
        imm = OriginalBlock(kImmBlockSize);
        mosaic = OriginalBlock(kMosaicBlockSize);
        res = OriginalBlock(kResBlockSize);
        mos = OriginalBlock(kMosSize);
        SetOriginalPointer(kChitin, chitin);
        const uint32_t mosaicPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(mosaic));
        std::memcpy(imm + kImmMosaicOffset, &mosaicPointer, 4);
        const uint32_t resPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(res));
        std::memcpy(mosaic + kMosaicResOffset, &resPointer, 4);
        const uint32_t mosPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(mos));
        std::memcpy(res + kResDataOffset, &mosPointer, 4);
        // The original's InternalDemand (0x783EF9) takes its in-memory
        // shortcut for (dwFlags & 0x04) && !(dwFlags & 0x10), and skips the
        // OnResourceServiced vtable call when (dwFlags & 0x60) is set; our
        // port (#guess) tests 0x10 the other way round (a pre-existing
        // divergence, in the report), so each side gets the flags its own
        // code wants for the same shortcut.
        const uint32_t flags = 0x04 | 0x20;
        const uint32_t size = kMosSize;
        const uint32_t one = 1;
        const uint32_t id = 0xFF000000u;
        const uint32_t zero = 0;
        std::memcpy(res + kResFlagsOffset, &flags, 4);
        std::memcpy(res + kResSizeOffset, &size, 4);
        std::memcpy(res + kResField18Offset, &zero, 4);
        std::memcpy(res + kResField44Offset, &one, 4);
        std::memcpy(res + kResIdOffset, &id, 4);
        std::memcpy(mos, "MOS ", 4);
        std::memcpy(mos + 4, "V1  ", 4);
        const uint16_t oneTile = 1;
        const uint32_t paletteOffset = 0x18;
        std::memcpy(mos + 0xC, &oneTile, 2);
        std::memcpy(mos + 0xE, &oneTile, 2);
        std::memcpy(mos + 0x14, &paletteOffset, 4);
        const uint32_t padding = 3;
        std::memcpy(reinterpret_cast<void*>(kPadding), &padding, 4);
        std::memcpy(reinterpret_cast<void*>(kPadding + 4), &padding, 4);
    });

    std::unique_ptr<unsigned char[]> chitinStorage(new unsigned char[sizeof(CChitin)]());
    std::unique_ptr<unsigned char[]> immStorage(new unsigned char[sizeof(CImm)]());
    std::unique_ptr<unsigned char[]> mosaicStorage(new unsigned char[sizeof(CVidMosaic)]());
    std::unique_ptr<unsigned char[]> resStorage(new unsigned char[sizeof(CResMosaic)]());
    auto* oursImmPtr = reinterpret_cast<CImm*>(immStorage.get());
    auto* oursMosaic = reinterpret_cast<CVidMosaic*>(mosaicStorage.get());
    auto* oursRes = reinterpret_cast<CResMosaic*>(resStorage.get());
    std::vector<uint8_t> oursMos(kMosSize, 0);
    std::memcpy(oursMos.data(), "MOS ", 4);
    std::memcpy(oursMos.data() + 4, "V1  ", 4);
    const uint16_t oneTile = 1;
    const uint32_t paletteOffset = 0x18;
    std::memcpy(oursMos.data() + 0xC, &oneTile, 2);
    std::memcpy(oursMos.data() + 0xE, &oneTile, 2);
    std::memcpy(oursMos.data() + 0x14, &paletteOffset, 4);
    oursRes->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
    oursRes->m_pData = oursMos.data();
    oursRes->nSize = kMosSize;
    oursRes->field_18 = 0;
    oursRes->field_44 = 1;
    oursRes->m_nID = 0xFF000000;
    oursMosaic->pRes = oursRes;
    oursMosaic->m_bDoubleSize = FALSE;
    oursImmPtr->field_13C = oursMosaic;
    CChitin* savedChitin = g_pChitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitinStorage.get());

    uint64_t state = ctx.seed ^ 0x7C3020ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };

    auto check = [&](uint16_t mosaicWidth, uint16_t mosaicHeight, const CPoint& ptPanel, const CSize& panelSize,
                     const CPoint& ptEdit, const CSize& editSize, int16_t nFontHeight) {
        char inputs[240];
        std::snprintf(inputs, sizeof(inputs), // NOLINT
            "mosaic %ux%u, panel (%d,%d) %dx%d, edit (%d,%d) %dx%d, font %d", mosaicWidth, mosaicHeight, ptPanel.x,
            ptPanel.y, panelSize.cx, panelSize.cy, ptEdit.x, ptEdit.y, editSize.cx, editSize.cy, nFontHeight);
        ctx.SetInputs(inputs);
        CRect originalRect;
        ctx.CallOriginal([&] {
            PutMosaicSize(mos, mosaicWidth, mosaicHeight);
            reinterpret_cast<CompositionWindowRectFn>(kCompositionWindowRect)(
                imm, nullptr, &originalRect, &ptPanel, &panelSize, &ptEdit, &editSize, nFontHeight);
        });
        PutMosaicSize(oursMos.data(), mosaicWidth, mosaicHeight);
        const CRect oursRect = oursImmPtr->sub_7C3020(ptPanel, panelSize, ptEdit, editSize, nFontHeight);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalRect.left, oursRect.left);
        oracle::Compare(ctx, originalRect.top, oursRect.top);
        oracle::Compare(ctx, originalRect.right, oursRect.right);
        oracle::Compare(ctx, originalRect.bottom, oursRect.bottom);
    };

    // Panels and edits in each branch's direction: the mosaic smaller than
    // the panel or not, the edit reaching past it or not, negative offsets.
    const CPoint panels[] = { CPoint(0, 0), CPoint(10, 20), CPoint(-40, -30), CPoint(300, 200) };
    const CSize panelSizes[] = { CSize(10, 10), CSize(200, 150), CSize(50, 100), CSize(1200, 900) };
    const CPoint edits[] = { CPoint(0, 0), CPoint(30, 5), CPoint(0, 50), CPoint(-25, -60), CPoint(90, 40) };
    const CSize editSizes[] = { CSize(0, 0), CSize(60, 20), CSize(10, 20), CSize(60, 60), CSize(400, 300) };
    const uint16_t mosaicSizes[][2] = { { 40, 12 }, { 40, 8 }, { 60, 90 }, { 1, 1 }, { 400, 300 } };
    const int16_t fonts[] = { 0, 2, 10, 40 };
    for (const auto& mosaicSize : mosaicSizes) {
        for (const CPoint& panel : panels) {
            for (const CSize& panelSize : panelSizes) {
                check(mosaicSize[0], mosaicSize[1], panel, panelSize, edits[1], editSizes[1], 2);
            }
        }
    }
    for (const CPoint& panel : panels) {
        for (const CSize& panelSize : panelSizes) {
            for (const CPoint& edit : edits) {
                for (const CSize& editSize : editSizes) {
                    for (int16_t font : fonts) {
                        check(40, 12, panel, panelSize, edit, editSize, font);
                    }
                }
            }
        }
    }
    const int count = 400 + ctx.iterations / 20;
    for (int n = 0; n < count; n++) {
        const uint16_t mosaicWidth = static_cast<uint16_t>(1 + next() % 400);
        const uint16_t mosaicHeight = static_cast<uint16_t>(1 + next() % 400);
        const CPoint panel(static_cast<int32_t>(next() % 501), static_cast<int32_t>(next() % 501));
        const CSize panelSize(static_cast<int32_t>(next() % 500), static_cast<int32_t>(next() % 500));
        const CPoint edit(static_cast<int32_t>(next() % 601) - 100, static_cast<int32_t>(next() % 601) - 100);
        const CSize editSize(static_cast<int32_t>(next() % 500), static_cast<int32_t>(next() % 500));
        check(mosaicWidth, mosaicHeight, panel, panelSize, edit, editSize, static_cast<int16_t>(next() % 41));
    }

    g_pChitin = savedChitin;
}

// Writes a value into an original block at a byte offset.
template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(value));
}

// CBaldurEngine::OnMouseWheel (0x4289C0), the tail after the scroll-bar loop
// (report-T95.md section 2.6): with no current scroll bar the two remembered
// bars at 0xFE/0x102 take the wheel - both must be non-null, then bForward
// selects the forward one and the other direction the backward one - each tick
// calling its vtable +0x78 twice. The exe calls that slot with no argument (the
// slot's function is `ret 4`, so the shipped path would unbalance the stack; it
// never runs because nothing assigns 0xFE/0x102). The case builds synthetic
// bars, their panels and their vtables on both sides: the original's at the
// binary's packed offsets (vptr +0, panel +6, active +0x1E, panel active
// +0xF4), ours through the members, and puts host callbacks in the vtable slots
// the function uses (+0x78 the button, +0x7C/+0x80 the page calls) to record
// which bar was called, which operation and the page count. The full call
// sequences are compared; no engine global or surface is involved.
using OnMouseWheelFn = void(__fastcall*)(void* self, void* edx, int32_t bForward, int32_t nTicks, uint32_t nLines,
    uint32_t wFlags);
constexpr uintptr_t kOnMouseWheel = 0x4289C0;

constexpr uint32_t kEngineBarCurrent = 0xFA;
constexpr uint32_t kEngineBarForward = 0xFE;
constexpr uint32_t kEngineBarBackward = 0x102;
constexpr uint32_t kOriginalBarPanel = 0x6;
constexpr uint32_t kOriginalBarActive = 0x1E;
constexpr uint32_t kOriginalPanelActive = 0xF4;
constexpr size_t kOriginalEngineSize = 0x140;
constexpr size_t kOriginalBarSize = 0x40;
constexpr size_t kOriginalPanelSize = 0x100;

constexpr int kVtableBytes = 0x84;
constexpr int kMaxCalls = 16;

// Which bar (0 forward, 1 backward, 2 current, 3 unknown) in bits 16+, the
// operation (0 button, 1 page up, 2 page down) in bits 8+ and the page count in
// the low byte.
enum {
    kCallButton = 0,
    kCallPageUp = 1,
    kCallPageDown = 2,
};

int32_t sSequence[kMaxCalls];
int sSequenceLength;
void* sBarForward;
void* sBarBackward;
void* sBarCurrent;

void Record(void* self, int32_t op, uint32_t nLines)
{
    const int32_t which = self == sBarForward ? 0 : (self == sBarBackward ? 1 : (self == sBarCurrent ? 2 : 3));
    if (sSequenceLength < kMaxCalls) {
        sSequence[sSequenceLength] = (which << 16) + (op << 8) + static_cast<int32_t>(nLines & 0xFF);
    }
    sSequenceLength++;
}

// The exe's +0x78 call passes no argument; ours passes the BYTE our header's
// slot declares. The page calls take the DWORD nLines on both sides.
void __fastcall RecordButtonOriginal(void* self, void* edx)
{
    (void)edx;
    Record(self, kCallButton, 0);
}

void __fastcall RecordButtonOurs(void* self, void* edx, unsigned char nDirection)
{
    (void)edx;
    (void)nDirection;
    Record(self, kCallButton, 0);
}

void __fastcall RecordPageUpOriginal(void* self, void* edx, uint32_t nLines)
{
    (void)edx;
    Record(self, kCallPageUp, nLines);
}

void __fastcall RecordPageUpOurs(void* self, void* edx, uint32_t nLines)
{
    (void)edx;
    Record(self, kCallPageUp, nLines);
}

void __fastcall RecordPageDownOriginal(void* self, void* edx, uint32_t nLines)
{
    (void)edx;
    Record(self, kCallPageDown, nLines);
}

void __fastcall RecordPageDownOurs(void* self, void* edx, uint32_t nLines)
{
    (void)edx;
    Record(self, kCallPageDown, nLines);
}

uint32_t sOriginalVtable[kVtableBytes / 4];
uint32_t sOursVtable[kVtableBytes / 4];

// OnMouseWheel over synthetic bars: the current bar (0xFA) and the two
// remembered ones (0xFE/0x102), their panels' and their own active flags,
// bForward, nTicks and nLines. The head, the tail and their separation are all
// compared through the recorded sequences.
void EngineOnMouseWheel(CaseContext& ctx)
{
    for (int i = 0; i < kVtableBytes / 4; i++) {
        sOriginalVtable[i] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordButtonOriginal));
        sOursVtable[i] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordButtonOurs));
    }
    sOriginalVtable[0x78 / 4] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordButtonOriginal));
    sOriginalVtable[0x7C / 4] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordPageUpOriginal));
    sOriginalVtable[0x80 / 4] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordPageDownOriginal));
    sOursVtable[0x78 / 4] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordButtonOurs));
    sOursVtable[0x7C / 4] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordPageUpOurs));
    sOursVtable[0x80 / 4] = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(&RecordPageDownOurs));

    uint8_t* originalEngine = nullptr;
    uint8_t* originalCurrent = nullptr;
    uint8_t* originalForward = nullptr;
    uint8_t* originalBackward = nullptr;
    uint8_t* originalCurrentPanel = nullptr;
    uint8_t* originalForwardPanel = nullptr;
    uint8_t* originalBackwardPanel = nullptr;
    ctx.SetInputs("building the original's blocks");
    ctx.CallOriginal([&] {
        originalEngine = OriginalBlock(kOriginalEngineSize);
        originalCurrent = OriginalBlock(kOriginalBarSize);
        originalForward = OriginalBlock(kOriginalBarSize);
        originalBackward = OriginalBlock(kOriginalBarSize);
        originalCurrentPanel = OriginalBlock(kOriginalPanelSize);
        originalForwardPanel = OriginalBlock(kOriginalPanelSize);
        originalBackwardPanel = OriginalBlock(kOriginalPanelSize);
    });

    std::vector<unsigned char> oursEngineStorage(sizeof(CBaldurEngine), 0);
    std::vector<unsigned char> oursCurrentStorage(sizeof(CUIControlScrollBar), 0);
    std::vector<unsigned char> oursForwardStorage(sizeof(CUIControlScrollBar), 0);
    std::vector<unsigned char> oursBackwardStorage(sizeof(CUIControlScrollBar), 0);
    std::vector<unsigned char> oursCurrentPanelStorage(sizeof(CUIPanel), 0);
    std::vector<unsigned char> oursForwardPanelStorage(sizeof(CUIPanel), 0);
    std::vector<unsigned char> oursBackwardPanelStorage(sizeof(CUIPanel), 0);
    auto* oursEngine = reinterpret_cast<CBaldurEngine*>(oursEngineStorage.data());
    auto* oursCurrent = reinterpret_cast<CUIControlScrollBar*>(oursCurrentStorage.data());
    auto* oursForward = reinterpret_cast<CUIControlScrollBar*>(oursForwardStorage.data());
    auto* oursBackward = reinterpret_cast<CUIControlScrollBar*>(oursBackwardStorage.data());
    auto* oursCurrentBase = reinterpret_cast<CUIControlBase*>(oursCurrent);
    auto* oursForwardBase = reinterpret_cast<CUIControlBase*>(oursForward);
    auto* oursBackwardBase = reinterpret_cast<CUIControlBase*>(oursBackward);
    auto* oursCurrentPanel = reinterpret_cast<CUIPanel*>(oursCurrentPanelStorage.data());
    auto* oursForwardPanel = reinterpret_cast<CUIPanel*>(oursForwardPanelStorage.data());
    auto* oursBackwardPanel = reinterpret_cast<CUIPanel*>(oursBackwardPanelStorage.data());

    uint64_t state = ctx.seed ^ 0x4289C0ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };

    auto check = [&](bool currentPresent, bool currentPanelActive, bool currentBarActive, bool forwardPresent,
                     bool forwardPanelActive, bool forwardBarActive, bool backwardPresent, bool backwardPanelActive,
                     bool backwardBarActive, int32_t bForwardDir, int32_t nTicks, int32_t nLines) {
        char inputs[260];
        std::snprintf(inputs, sizeof(inputs),
            "current %d/%d/%d, forward %d/%d/%d, backward %d/%d/%d, bForward %d, nTicks %d, nLines %d",
            currentPresent ? 1 : 0, currentPanelActive ? 1 : 0, currentBarActive ? 1 : 0, forwardPresent ? 1 : 0,
            forwardPanelActive ? 1 : 0, forwardBarActive ? 1 : 0, backwardPresent ? 1 : 0,
            backwardPanelActive ? 1 : 0, backwardBarActive ? 1 : 0, bForwardDir, nTicks, nLines);
        ctx.SetInputs(inputs);

        int32_t originalSequence[kMaxCalls];
        int originalLength = 0;
        sSequenceLength = 0;
        sBarCurrent = currentPresent ? originalCurrent : nullptr;
        sBarForward = forwardPresent ? originalForward : nullptr;
        sBarBackward = backwardPresent ? originalBackward : nullptr;
        ctx.CallOriginal([&] {
            *reinterpret_cast<uint32_t*>(originalCurrent) = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sOriginalVtable));
            *reinterpret_cast<uint32_t*>(originalForward) = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sOriginalVtable));
            *reinterpret_cast<uint32_t*>(originalBackward) = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sOriginalVtable));
            Put<uint32_t>(originalCurrent, kOriginalBarPanel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalCurrentPanel)));
            Put<uint32_t>(originalForward, kOriginalBarPanel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalForwardPanel)));
            Put<uint32_t>(originalBackward, kOriginalBarPanel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalBackwardPanel)));
            Put<uint8_t>(originalCurrentPanel, kOriginalPanelActive, currentPanelActive);
            Put<uint8_t>(originalForwardPanel, kOriginalPanelActive, forwardPanelActive);
            Put<uint8_t>(originalBackwardPanel, kOriginalPanelActive, backwardPanelActive);
            Put<uint8_t>(originalCurrent, kOriginalBarActive, currentBarActive);
            Put<uint8_t>(originalForward, kOriginalBarActive, forwardBarActive);
            Put<uint8_t>(originalBackward, kOriginalBarActive, backwardBarActive);
            Put<uint32_t>(originalEngine, kEngineBarCurrent,
                currentPresent ? static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalCurrent)) : 0);
            Put<uint32_t>(originalEngine, kEngineBarForward,
                forwardPresent ? static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalForward)) : 0);
            Put<uint32_t>(originalEngine, kEngineBarBackward,
                backwardPresent ? static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalBackward)) : 0);
            reinterpret_cast<OnMouseWheelFn>(kOnMouseWheel)(originalEngine, nullptr, bForwardDir, nTicks,
                static_cast<uint32_t>(nLines), 0);
        });
        std::memcpy(originalSequence, sSequence, sizeof(originalSequence));
        originalLength = sSequenceLength;

        sSequenceLength = 0;
        sBarCurrent = currentPresent ? oursCurrent : nullptr;
        sBarForward = forwardPresent ? oursForward : nullptr;
        sBarBackward = backwardPresent ? oursBackward : nullptr;
        *reinterpret_cast<uint32_t*>(oursCurrentStorage.data()) = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sOursVtable));
        *reinterpret_cast<uint32_t*>(oursForwardStorage.data()) = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sOursVtable));
        *reinterpret_cast<uint32_t*>(oursBackwardStorage.data()) = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sOursVtable));
        oursCurrentBase->m_pPanel = oursCurrentPanel;
        oursForwardBase->m_pPanel = oursForwardPanel;
        oursBackwardBase->m_pPanel = oursBackwardPanel;
        oursCurrentPanel->m_bActive = currentPanelActive;
        oursForwardPanel->m_bActive = forwardPanelActive;
        oursBackwardPanel->m_bActive = backwardPanelActive;
        oursCurrentBase->m_bActive = currentBarActive;
        oursForwardBase->m_bActive = forwardBarActive;
        oursBackwardBase->m_bActive = backwardBarActive;
        oursEngine->m_pCurrentScrollBar = currentPresent ? oursCurrent : nullptr;
        oursEngine->field_FE = forwardPresent ? oursForward : nullptr;
        oursEngine->field_102 = backwardPresent ? oursBackward : nullptr;
        oursEngine->CBaldurEngine::OnMouseWheel(bForwardDir, nTicks, static_cast<uint32_t>(nLines), 0);

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLength, sSequenceLength);
        const int common = originalLength < sSequenceLength ? originalLength : sSequenceLength;
        for (int i = 0; i < common; i++) {
            oracle::Compare(ctx, originalSequence[i], sSequence[i]);
        }
    };

    for (int32_t nLines = 0; nLines <= 3; nLines++) {
        for (int32_t nTicks = -2; nTicks <= 3; nTicks++) {
            for (int32_t bForward = 0; bForward <= 1; bForward++) {
                check(false, false, false, true, true, true, true, true, true, bForward, nTicks, nLines);
                check(false, false, false, true, false, true, true, true, true, bForward, nTicks, nLines);
                check(false, false, false, true, true, false, true, true, true, bForward, nTicks, nLines);
                check(false, false, false, true, true, true, true, false, true, bForward, nTicks, nLines);
                check(false, false, false, true, true, true, true, true, false, bForward, nTicks, nLines);
                check(false, false, false, true, true, true, false, false, false, bForward, nTicks, nLines);
                check(false, false, false, false, false, false, true, true, true, bForward, nTicks, nLines);
                check(false, false, false, false, false, false, false, false, false, bForward, nTicks, nLines);
                check(true, true, true, true, true, true, true, true, true, bForward, nTicks, nLines);
                check(true, false, true, true, true, true, true, true, true, bForward, nTicks, nLines);
                check(true, true, false, true, true, true, true, true, true, bForward, nTicks, nLines);
            }
        }
    }
    const int count = 400 + ctx.iterations / 20;
    for (int n = 0; n < count; n++) {
        check((next() & 1) != 0, (next() & 1) != 0, (next() & 1) != 0, (next() & 1) != 0, (next() & 1) != 0,
            (next() & 1) != 0, (next() & 1) != 0, (next() & 1) != 0, (next() & 1) != 0,
            static_cast<int32_t>(next() & 1), static_cast<int32_t>(next() % 6) - 2, static_cast<int32_t>(next() % 4));
    }
}

// ---------------------------------------------------------------------------
// Shared code hooks and fixtures for the character/options UI batches.

volatile int g_probeSink;

template <class T>
void Put(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(value));
}

using ResetAbilityFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite, const void* sMin,
    const void* sMax, const void* sMod, void* nAbility, void* nMin, void* nMax, int32_t* nMod);
constexpr uintptr_t kResetAbility = 0x5D9610;
constexpr uintptr_t kMouseMove = 0x5D76E0;

__declspec(noinline) void ProbeCharUpdateHelp(CScreenCharacter* self, DWORD a, DWORD b, DWORD c)
{
    self->UpdateHelp(a, b, c);
    g_probeSink = 1;
}

__declspec(noinline) void ProbeCharUpdatePopupPanel(CScreenCharacter* self, DWORD a, CGameSprite* b)
{
    self->UpdatePopupPanel(a, b);
    g_probeSink = 1;
}

__declspec(noinline) void ProbeOptionsUpdateHelp(CScreenOptions* self, DWORD a, DWORD b, DWORD c)
{
    self->UpdateHelp(a, b, c);
    g_probeSink = 1;
}

__declspec(noinline) int32_t ProbePlusMinusDown(CUIControlButtonPlusMinus* self, CPoint pt)
{
    const int32_t result = self->CUIControlButtonPlusMinus::OnLButtonDown(pt);
    g_probeSink = 2;
    return result;
}

__declspec(noinline) void ProbeHatedInvalidate(CUIControlScrollBarCharacterHatedRace* self)
{
    self->InvalidateItems();
    g_probeSink = 3;
}

__declspec(noinline) void ProbeFeatsInvalidate(CUIControlScrollBarCharacterFeats* self)
{
    self->InvalidateItems();
    g_probeSink = 4;
}

struct HelpCall {
    int32_t calls = 0;
    DWORD panelId = 0;
    DWORD textId = 0;
    DWORD strId = 0;
};

HelpCall g_helpCall;

void __fastcall RecordCharacterUpdateHelp(void*, void*, DWORD panelId, DWORD textId, DWORD strId)
{
    g_helpCall.calls++;
    g_helpCall.panelId = panelId;
    g_helpCall.textId = textId;
    g_helpCall.strId = strId;
}

void __fastcall RecordOptionsUpdateHelp(void*, void*, DWORD panelId, DWORD textId, DWORD strId)
{
    g_helpCall.calls++;
    g_helpCall.panelId = panelId;
    g_helpCall.textId = textId;
    g_helpCall.strId = strId;
}

struct BaseDownCall {
    int32_t calls = 0;
    int32_t x = 0;
    int32_t y = 0;
};

BaseDownCall g_baseDownCall;

int32_t __fastcall RecordBaseDown(void*, void*, int32_t x, int32_t y)
{
    g_baseDownCall.calls++;
    g_baseDownCall.x = x;
    g_baseDownCall.y = y;
    return 1;
}

struct InvalidCall {
    int32_t calls = 0;
};

InvalidCall g_invalidateCall;

void __fastcall RecordInvalidateRect(void*, void*)
{
    g_invalidateCall.calls++;
}

// Calls to the shared CPoint-by-value hooks above take the two ints the caller
// pushed; MSVC's __fastcall callee cleans them, matching __thiscall ret 8.

uintptr_t OurCharUpdateHelp()
{
    return oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCharUpdateHelp));
}

uintptr_t OurCharUpdatePopupPanel()
{
    return oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCharUpdatePopupPanel));
}

uintptr_t OurOptionsUpdateHelp()
{
    return oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeOptionsUpdateHelp));
}

uintptr_t OurPlusMinusDown()
{
    return oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbePlusMinusDown));
}

uintptr_t OurHatedInvalidate()
{
    return oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeHatedInvalidate));
}

uintptr_t OurFeatsInvalidate()
{
    return oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeFeatsInvalidate));
}

// The original's CMapStringToString::operator[] hook: the receiver is the
// token map at chitin+0x1CC8, the one stack argument the key string; the
// returned CString& slot then receives the formatted value through the
// trailing original CString::operator=(LPCSTR). A fresh original CString slot
// is handed out per call, so the case reads every key/value pair after the
// call without touching MFC's map layout.
struct OriginalTokenSlot {
    std::string key;
    void* slot;
};

std::vector<OriginalTokenSlot> g_originalTokenSlots;

void* __fastcall RecordOriginalMapOperator(void*, void*, const char* key)
{
    void* slot = reinterpret_cast<OriginalNewFn>(kOriginalNew)(4);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(slot, nullptr, "");
    g_originalTokenSlots.push_back(OriginalTokenSlot { key != nullptr ? key : "", slot });
    return slot;
}

std::string ReadOriginalStringAt(const uint8_t* member)
{
    const char* data = *reinterpret_cast<const char* const*>(member);
    if (data == nullptr) {
        return std::string();
    }
    int32_t length = 0;
    std::memcpy(&length, data - 8, 4);
    return length > 0 ? std::string(data, static_cast<size_t>(length)) : std::string();
}

std::string ReadOriginalToken(const std::vector<OriginalTokenSlot>& slots, const char* key)
{
    for (const OriginalTokenSlot& entry : slots) {
        if (entry.key == key) {
            return ReadOriginalStringAt(static_cast<const uint8_t*>(entry.slot));
        }
    }
    return "<missing>";
}

// A 2DA table fixture shared by ResetAbility and the spellbook cases: parse
// the text with our LoadText, lay its cells into the original's C2DArray by
// hand (rule_tables.cpp's recipe).
struct UiTableData {
    std::vector<std::string> namesX;
    std::vector<std::string> namesY;
    std::vector<std::string> cells;
    std::string defaultValue;
    int sizeX = 0;
    int sizeY = 0;
};

uint32_t OriginalStringArray(const std::vector<std::string>& texts)
{
    auto* block = static_cast<uint32_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(4 + 4 * texts.size()));
    block[0] = static_cast<uint32_t>(texts.size());
    for (size_t i = 0; i < texts.size(); i++) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i].c_str());
    }
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(block + 1));
}

void FillOriginalTable(uint8_t* at, const UiTableData& data)
{
    const uint32_t namesX = OriginalStringArray(data.namesX);
    const uint32_t namesY = OriginalStringArray(data.namesY);
    const uint32_t cells = OriginalStringArray(data.cells);
    std::memcpy(at + 0x10, &namesX, 4);
    std::memcpy(at + 0x14, &namesY, 4);
    std::memcpy(at + 0x18, &cells, 4);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at + 0x1C, nullptr, data.defaultValue.c_str());
    const int16_t sizeX = static_cast<int16_t>(data.sizeX);
    const int16_t sizeY = static_cast<int16_t>(data.sizeY);
    std::memcpy(at + 0x20, &sizeX, 2);
    std::memcpy(at + 0x22, &sizeY, 2);
}

UiTableData TableDataOf(const C2DArray& table)
{
    UiTableData data;
    data.sizeX = table.GetWidth();
    data.sizeY = table.GetHeight();
    const CString* namesX = table.GetRowNames();
    const CString* namesY = table.GetColumnNames();
    for (int x = 0; x < data.sizeX; x++) {
        data.namesX.push_back(static_cast<const char*>(namesX[x]));
    }
    for (int y = 0; y < data.sizeY; y++) {
        data.namesY.push_back(static_cast<const char*>(namesY[y]));
    }
    for (int y = 0; y < data.sizeY; y++) {
        for (int x = 0; x < data.sizeX; x++) {
            data.cells.push_back(static_cast<const char*>(table.GetAt(CPoint(x, y))));
        }
    }
    data.defaultValue = static_cast<const char*>(table.GetDefault());
    return data;
}

C2DArray* LoadOursTable(C2DArray* at, const std::string& text)
{
    auto* table = new (at) C2DArray();
    table->LoadText(CString(text.c_str()));
    return table;
}

// ---------------------------------------------------------------------------
// 0x5D76E0 CScreenCharacter::OnMouseMove

constexpr size_t kScreenManagerOffset = 0x30;
constexpr size_t kManagerInitializedOffset = 0x04;
constexpr size_t kManagerPanelsOffset = 0xAE;
constexpr size_t kPanelControlsOffset = 0x04;
constexpr size_t kPanelIdOffset = 0x20;
constexpr size_t kPanelOriginOffset = 0x24;
constexpr size_t kPanelActiveOffset = 0xF4;
constexpr size_t kControlIdOffset = 0x0A;
constexpr size_t kControlOriginOffset = 0x0E;
constexpr size_t kControlSizeOffset = 0x16;
constexpr size_t kListHeadOffset = 0x04;
constexpr size_t kListNodeSize = 0x0C;
constexpr size_t kListNodeDataOffset = 0x08;
constexpr size_t kMousePanelSize = 0x110;
constexpr size_t kMouseControlSize = 0x40;
constexpr size_t kCurrentScrollBarOffset = 0xFA;
constexpr size_t kEngineCursorOffset = 0x1C50;

struct MousePanel {
    uint8_t* panel = nullptr;
    uint8_t* trigger = nullptr;
    uint8_t* optionA = nullptr;
    uint8_t* optionB = nullptr;
    int32_t optionAId = 0;
    int32_t optionBId = 0;
    int32_t originX = 0;
    int32_t originY = 0;
    std::string prefix;
};

void BuildRawList(uint8_t* list, const void* const* elements, size_t count)
{
    uint8_t* previous = nullptr;
    uint8_t* head = nullptr;
    for (size_t i = 0; i < count; i++) {
        auto* node = new uint8_t[kListNodeSize]();
        Put<uint32_t>(node + kListNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(elements[i])));
        if (previous != nullptr) {
            Put<uint32_t>(previous, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
        } else {
            head = node;
        }
        previous = node;
    }
    Put<uint32_t>(list + kListHeadOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(head)));
    Put<uint32_t>(list + kListHeadOffset + 4, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(previous)));
    Put<uint32_t>(list + kListHeadOffset + 8, static_cast<uint32_t>(count));
}

uint8_t* MakeRawControl(uint32_t id, int32_t x, int32_t y, int32_t cx, int32_t cy)
{
    auto* control = new uint8_t[kMouseControlSize]();
    Put<uint32_t>(control + kControlIdOffset, id);
    Put<int32_t>(control + kControlOriginOffset, x);
    Put<int32_t>(control + kControlOriginOffset + 4, y);
    Put<int32_t>(control + kControlSizeOffset, cx);
    Put<int32_t>(control + kControlSizeOffset + 4, cy);
    return control;
}

MousePanel MakeMousePanel(uint32_t id, int32_t originX, int32_t originY, uint32_t triggerId, uint32_t aId, uint32_t bId)
{
    MousePanel result;
    result.originX = originX;
    result.originY = originY;
    result.optionAId = static_cast<int32_t>(aId);
    result.optionBId = static_cast<int32_t>(bId);
    result.prefix = "panel " + std::to_string(id) + "/";
    auto* panel = new uint8_t[kMousePanelSize]();
    result.panel = panel;
    Put<uint32_t>(panel + kPanelIdOffset, id);
    Put<int32_t>(panel + kPanelOriginOffset, originX);
    Put<int32_t>(panel + kPanelOriginOffset + 4, originY);
    result.trigger = MakeRawControl(triggerId, 5, 7, 20, 15);
    result.optionA = MakeRawControl(aId, 40, 40, 4, 4);
    result.optionB = MakeRawControl(bId, 50, 40, 4, 4);
    const void* controls[3] = { result.trigger, result.optionA, result.optionB };
    BuildRawList(panel + kPanelControlsOffset, controls, 3);
    return result;
}

MousePanel g_mousePanels[4];

void BuildMousePanels()
{
    g_mousePanels[0] = MakeMousePanel(11, 100, 50, 2, 3, 7);
    g_mousePanels[1] = MakeMousePanel(16, -30, 20, 8, 9, 1);
    g_mousePanels[2] = MakeMousePanel(56, 0, 0, 92, 91, 104);
    g_mousePanels[3] = MakeMousePanel(57, 200, 150, 2, 3, 4);
}

MousePanel g_ourMousePanels[4];

MousePanel MakeOurMousePanel(uint32_t id, int32_t originX, int32_t originY, uint32_t triggerId, uint32_t aId,
    uint32_t bId)
{
    MousePanel result;
    result.originX = originX;
    result.originY = originY;
    result.optionAId = static_cast<int32_t>(aId);
    result.optionBId = static_cast<int32_t>(bId);
    result.prefix = "panel " + std::to_string(id) + "/";
    auto* panelPtr = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
    new (&panelPtr->m_lControls) CTypedPtrList<CPtrList, CUIControlBase*>();
    panelPtr->m_nID = id;
    panelPtr->m_ptOrigin = CPoint(originX, originY);
    panelPtr->m_bActive = FALSE;
    result.panel = reinterpret_cast<uint8_t*>(panelPtr);
    auto makeControl = [](uint32_t controlId, int32_t x, int32_t y, int32_t cx, int32_t cy) {
        auto* controlPtr = reinterpret_cast<CUIControlBase*>(new uint8_t[sizeof(CUIControlBase)]());
        controlPtr->m_nID = controlId;
        controlPtr->m_ptOrigin = CPoint(x, y);
        controlPtr->m_size = CSize(cx, cy);
        return reinterpret_cast<uint8_t*>(controlPtr);
    };
    result.trigger = makeControl(triggerId, 5, 7, 20, 15);
    result.optionA = makeControl(aId, 40, 40, 4, 4);
    result.optionB = makeControl(bId, 50, 40, 4, 4);
    panelPtr->m_lControls.AddTail(reinterpret_cast<CUIControlBase*>(result.trigger));
    panelPtr->m_lControls.AddTail(reinterpret_cast<CUIControlBase*>(result.optionA));
    panelPtr->m_lControls.AddTail(reinterpret_cast<CUIControlBase*>(result.optionB));
    return result;
}

void BuildOurMousePanels()
{
    g_ourMousePanels[0] = MakeOurMousePanel(11, 100, 50, 2, 3, 7);
    g_ourMousePanels[1] = MakeOurMousePanel(16, -30, 20, 8, 9, 1);
    g_ourMousePanels[2] = MakeOurMousePanel(56, 0, 0, 92, 91, 104);
    g_ourMousePanels[3] = MakeOurMousePanel(57, 200, 150, 2, 3, 4);
}

std::string MouseControlTag(const MousePanel (&panels)[4], uint32_t pointer)
{
    if (pointer == 0) {
        return "none";
    }
    for (const MousePanel& panel : panels) {
        const uint8_t* controls[3] = { panel.trigger, panel.optionA, panel.optionB };
        const char* names[3] = { "trigger", "A", "B" };
        for (int i = 0; i < 3; i++) {
            if (pointer == static_cast<uint32_t>(reinterpret_cast<uintptr_t>(controls[i]))) {
                return panel.prefix + names[i] + " id " + std::to_string(i == 0 ? 0 : i == 1 ? panel.optionAId
                                                                                             : panel.optionBId);
            }
        }
    }
    return "unknown";
}

void CharacterOnMouseMove(CaseContext& ctx)
{
    BuildMousePanels();
    BuildOurMousePanels();

    // Original fixture.
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    uint8_t* originalCursor = nullptr;
    uint8_t* originalScreen = nullptr;
    ctx.SetInputs("building the original's blocks");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        originalGame = OriginalBlock(0x5000);
        originalCursor = OriginalBlock(0x1200);
        originalScreen = OriginalBlock(0x2000);
        Put<uint32_t>(originalChitin + kEngineCursorOffset,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalCursor)));
        Put<uint32_t>(originalChitin + kObjectGameOffset,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalGame)));
        SetOriginalPointer(kBaldurChitin, originalChitin);
        SetOriginalPointer(kChitin, originalChitin);
        const void* panels[4] = { g_mousePanels[0].panel, g_mousePanels[1].panel, g_mousePanels[2].panel,
            g_mousePanels[3].panel };
        BuildRawList(originalScreen + kScreenManagerOffset + kManagerPanelsOffset, panels, 4);
        Put<uint32_t>(originalScreen + kScreenManagerOffset + kManagerInitializedOffset, 1);
    });

    // Our fixture.
    std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
    std::vector<uint8_t> ourGameStorage(0x5000, 0);
    std::vector<uint8_t> ourCursorStorage(0x1200, 0);
    std::vector<uint8_t> ourScreenStorage(0x2000, 0);
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    auto* ourScreen = reinterpret_cast<CScreenCharacter*>(ourScreenStorage.data());
    ourChitin->m_pObjectCursor = reinterpret_cast<CInfCursor*>(ourCursorStorage.data());
    ourChitin->m_pObjectGame = reinterpret_cast<CInfGame*>(ourGameStorage.data());
    new (&ourScreen->m_cUIManager.m_lPanels) CTypedPtrList<CPtrList, CUIPanel*>();
    for (int p = 0; p < 4; p++) {
        ourScreen->m_cUIManager.m_lPanels.AddTail(reinterpret_cast<CUIPanel*>(g_ourMousePanels[p].panel));
    }
    ourScreen->m_cUIManager.m_bInitialized = TRUE;
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);
    OurGlobalsReset reset;

    const int32_t relX[] = { -5, 0, 5, 10, 14, 24, 25, 26, 5, 30 };
    const int32_t relY[] = { -5, 0, 7, 10, 14, 21, 22, 23, 20, 30 };
    for (int mask = 0; mask < 16; mask++) {
        for (int panelIndex = 0; panelIndex < 4; panelIndex++) {
            for (int i = 0; i < 10; i++) {
                const int32_t panelOriginX = g_mousePanels[panelIndex].originX;
                const int32_t panelOriginY = g_mousePanels[panelIndex].originY;
                const int32_t x = panelOriginX + relX[i];
                const int32_t y = panelOriginY + relY[i];
                char label[128];
                std::snprintf(label, sizeof(label), "active mask 0x%X, point (%d,%d)", mask, x, y);
                ctx.SetInputs(label);

                for (int p = 0; p < 4; p++) {
                    const uint32_t active = ((mask >> p) & 1) ? 1u : 0u;
                    Put<uint32_t>(g_mousePanels[p].panel + kPanelActiveOffset, active);
                    reinterpret_cast<CUIPanel*>(g_ourMousePanels[p].panel)->m_bActive = active ? TRUE : FALSE;
                }
                uint32_t originalPicked = 0;
                ctx.CallOriginal([&] {
                    Put<uint32_t>(originalScreen + kCurrentScrollBarOffset, 0);
                    reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kMouseMove)(
                        originalScreen, nullptr, x, y);
                    std::memcpy(&originalPicked, originalScreen + kCurrentScrollBarOffset, 4);
                });
                ourScreen->m_pCurrentScrollBar = nullptr;
                ourScreen->CScreenCharacter::OnMouseMove(CPoint(x, y));
                const uint32_t ourPicked = static_cast<uint32_t>(
                    reinterpret_cast<uintptr_t>(ourScreen->m_pCurrentScrollBar));

                ctx.CountInputs(1);
                oracle::Compare(ctx, MouseControlTag(g_mousePanels, originalPicked),
                    MouseControlTag(g_ourMousePanels, ourPicked));
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5D9610 CScreenCharacter::ResetAbility

constexpr size_t kAbilityRaceReqOffset = 0x184;
constexpr size_t kAbilityRaceAdjOffset = 0x1A8;
constexpr size_t kAbilityClassReqOffset = 0x1CC;
constexpr size_t kScreenMinOffset = 0x177C;
constexpr size_t kScreenMaxOffset = 0x1782;
constexpr size_t kScreenModOffset = 0x1788;
constexpr size_t kSpriteStartAIOffset = 0x3E36;

const char* const kAbilityNames[6] = { "STR", "DEX", "CON", "INT", "WIS", "CHR" };
const char* const kRaceRows[] = { "HUMAN", "HUMAN_AASIMAR", "HUMAN_TIEFLING", "ELF", "ELF_DROW", "ELF_WILD",
    "HALF_ELF", "DWARF", "DWARF_GOLD", "DWARF_GRAY", "HALFLING", "HALFLING_STRONGHEART", "HALFLING_GHOSTWISE",
    "GNOME", "GNOME_DEEP", "HALF_ORC" };
const char* const kClassRows[] = { "BARBARIAN", "BARD", "CLERIC", "DRUID", "FIGHTER", "MONK", "PALADIN",
    "RANGER", "ROGUE", "SORCERER", "WIZARD", "CLERIC_ILMATER", "CLERIC_LATHANDER", "CLERIC_SELUNE",
    "CLERIC_HELM", "CLERIC_OGHMA", "CLERIC_TEMPUS", "CLERIC_BANE", "CLERIC_MASK", "CLERIC_TALOS",
    "MONK_OLD_ORDER", "MONK_BROKEN_ONES", "MONK_DARK_MOON", "PALADIN_ILMATER", "PALADIN_HELM",
    "PALADIN_MYSTRA", "WIZARD_ABJURER", "WIZARD_CONJURER", "WIZARD_DIVINER", "WIZARD_ENCHANTER",
    "WIZARD_EVOKER", "WIZARD_ILLUSIONIST", "WIZARD_NECROMANCER", "WIZARD_TRANSMUTER" };

std::string AbilityColumns()
{
    std::string text;
    static const char* const prefixes[3] = { "MIN_", "MAX_", "MOD_" };
    for (int kind = 0; kind < 3; kind++) {
        for (int i = 0; i < 6; i++) {
            text += " ";
            text += prefixes[kind];
            text += kAbilityNames[i];
        }
    }
    return text;
}

std::string BuildAbilityTable(bool race, int kind)
{
    std::string text = "2DA V1.0\n4\n" + AbilityColumns() + "\n";
    const std::string* rows = nullptr;
    size_t rowCount = 0;
    std::vector<std::string> rowStorage;
    if (race) {
        for (const char* name : kRaceRows) {
            rowStorage.push_back(name);
        }
    } else {
        for (const char* name : kClassRows) {
            rowStorage.push_back(name);
        }
    }
    rows = rowStorage.data();
    rowCount = rowStorage.size();
    for (size_t r = 0; r < rowCount; r++) {
        text += rows[r];
        for (int kindCol = 0; kindCol < 3; kindCol++) {
            for (int c = 0; c < 6; c++) {
                int value = 0;
                if (race && kind == 0) {
                    value = static_cast<int>((r * 5 + c * 3) % 8) + 3;
                } else if (race && kind == 1) {
                    static const int adjustments[] = { -2, -1, 0, 1, 2, 10, -5, 6 };
                    value = adjustments[(r + c * 2) % 8];
                    if (r == 0 && c == 0) {
                        value = -2;
                    }
                } else if (!race && kind == 2) {
                    value = static_cast<int>((r * 7 + c * 4) % 14) + 1;
                } else if (race && kind == 2) {
                    value = static_cast<int>((r * 2 + c) % 5) + 1;
                } else if (!race && kind == 0) {
                    value = static_cast<int>((r * 3 + c * 5) % 12) + 2;
                } else {
                    value = static_cast<int>((r + c) % 6);
                }
                text += " " + std::to_string(value);
            }
        }
        text += "\n";
    }
    return text;
}

struct AbilityTables {
    std::string raceReq;
    std::string raceAdj;
    std::string classReq;
    UiTableData raceReqData;
    UiTableData raceAdjData;
    UiTableData classReqData;
};

AbilityTables BuildAbilityTables()
{
    AbilityTables tables;
    tables.raceReq = BuildAbilityTable(true, 0);
    tables.raceAdj = BuildAbilityTable(true, 1);
    tables.classReq = BuildAbilityTable(false, 0);

    unsigned char* parseStorage = static_cast<unsigned char*>(::operator new(sizeof(C2DArray) * 3));
    std::memset(parseStorage, 0, sizeof(C2DArray) * 3);
    auto* raceReq = LoadOursTable(reinterpret_cast<C2DArray*>(parseStorage), tables.raceReq);
    auto* raceAdj = LoadOursTable(reinterpret_cast<C2DArray*>(parseStorage + sizeof(C2DArray)), tables.raceAdj);
    auto* classReq = LoadOursTable(reinterpret_cast<C2DArray*>(parseStorage + 2 * sizeof(C2DArray)), tables.classReq);
    tables.raceReqData = TableDataOf(*raceReq);
    tables.raceAdjData = TableDataOf(*raceAdj);
    tables.classReqData = TableDataOf(*classReq);
    return tables;
}

void CharacterResetAbility(CaseContext& ctx)
{
    const AbilityTables tables = BuildAbilityTables();
    OurGlobalsReset reset;

    uint8_t* originalRules = nullptr;
    ctx.SetInputs("building the original's CRuleTables");
    ctx.CallOriginal([&] {
        originalRules = OriginalBlock(kRuleTablesSize);
        FillOriginalTable(originalRules + kAbilityRaceReqOffset, tables.raceReqData);
        FillOriginalTable(originalRules + kAbilityRaceAdjOffset, tables.raceAdjData);
        FillOriginalTable(originalRules + kAbilityClassReqOffset, tables.classReqData);
    });

    std::vector<uint8_t> ourRulesStorage(kRuleTablesSize, 0);
    uint8_t* ourRules = ourRulesStorage.data();
    LoadOursTable(reinterpret_cast<C2DArray*>(ourRules + kAbilityRaceReqOffset), tables.raceReq);
    LoadOursTable(reinterpret_cast<C2DArray*>(ourRules + kAbilityRaceAdjOffset), tables.raceAdj);
    LoadOursTable(reinterpret_cast<C2DArray*>(ourRules + kAbilityClassReqOffset), tables.classReq);

    std::vector<uint8_t> ourGameStorage(sizeof(CInfGame), 0);
    std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
    auto* ourGame = reinterpret_cast<CInfGame*>(ourGameStorage.data());
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    ourChitin->m_pObjectGame = ourGame;
    // The rule tables live at the start of CInfGame on both sides.
    std::memcpy(ourGameStorage.data(), ourRules, kRuleTablesSize);
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    std::vector<uint8_t> ourScreenStorage(0x2000, 0);
    std::vector<uint8_t> ourSpriteStorage(0x7800, 0);
    auto* ourScreen = reinterpret_cast<CScreenCharacter*>(ourScreenStorage.data());
    auto* ourSprite = reinterpret_cast<CGameSprite*>(ourSpriteStorage.data());

    struct RaceChoice {
        uint8_t race;
        uint8_t subRace;
    };
    const RaceChoice races[] = { { 1, 0 }, { 1, 1 }, { 1, 2 }, { 2, 0 }, { 2, 1 }, { 2, 2 }, { 3, 0 },
        { 4, 0 }, { 4, 1 }, { 4, 2 }, { 5, 0 }, { 5, 1 }, { 5, 2 }, { 6, 0 }, { 6, 1 }, { 7, 0 }, { 0, 0 },
        { 99, 0 } };

    auto check = [&](uint8_t race, uint8_t subRace, int classIndex, uint8_t classLevel, DWORD specialization,
                     int abilityIndex, const char* minName, const char* maxName, const char* modName) {
        char label[192];
        std::snprintf(label, sizeof(label),
            "race %u/%u, class %d level %u, spec 0x%X, %s (%s/%s/%s)", race, subRace, classIndex, classLevel,
            specialization, kAbilityNames[abilityIndex], minName, maxName, modName);
        ctx.SetInputs(label);

        BYTE originalMin = 0xAA;
        BYTE originalMax = 0xAA;
        INT originalMod = 0x12345678;
        BYTE originalAbility = 0xAA;
        ctx.CallOriginal([&] {
            uint8_t* sprite = OriginalBlock(0x7800);
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(0x2000);
            uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game));
            std::memcpy(chitin + kObjectGameOffset, &gamePointer, 4);
            SetOriginalPointer(kBaldurChitin, chitin);
            SetOriginalPointer(kChitin, chitin);
            std::memcpy(game, originalRules, kRuleTablesSize);
            Put<uint8_t>(sprite + kSpriteStartAIOffset + 6, race);
            Put<uint8_t>(sprite + kSpriteStartAIOffset + 7, subRace);
            Put<uint32_t>(sprite + 0x5A4 + 0x268, specialization);
            const uint8_t derived = classIndex >= 0 && classIndex < 11 ? static_cast<uint8_t>(classIndex) : 0;
            Put<uint8_t>(sprite + 0x920 + 0x46 + 1 + derived, classLevel);
            void* minString = OriginalBlock(4);
            void* maxString = OriginalBlock(4);
            void* modString = OriginalBlock(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(minString, nullptr, minName);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(maxString, nullptr, maxName);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(modString, nullptr, modName);
            originalAbility = 0xAA;
            reinterpret_cast<ResetAbilityFn>(kResetAbility)(nullptr, nullptr, sprite, minString, maxString,
                modString, &originalAbility, &originalMin, &originalMax, &originalMod);
        });

        std::memset(ourScreenStorage.data(), 0, ourScreenStorage.size());
        std::memset(ourSpriteStorage.data(), 0, ourSpriteStorage.size());
        ourSprite->m_startTypeAI.m_nRace = race;
        ourSprite->m_startTypeAI.m_nSubRace = subRace;
        ourSprite->m_baseStats.m_specialization = specialization;
        if (classIndex >= 0 && classIndex < 11) {
            ourSprite->m_derivedStats.m_nClassLevels[classIndex] = classLevel;
        }
        BYTE ourAbility = 0xAA;
        BYTE ourMin = 0xAA;
        BYTE ourMax = 0xAA;
        INT ourMod = 0x12345678;
        ourScreen->ResetAbility(ourSprite, CString(minName), CString(maxName), CString(modName), ourAbility, ourMin,
            ourMax, ourMod);

        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int32_t>(originalAbility), static_cast<int32_t>(ourAbility));
        oracle::Compare(ctx, static_cast<int32_t>(originalMin), static_cast<int32_t>(ourMin));
        oracle::Compare(ctx, static_cast<int32_t>(originalMax), static_cast<int32_t>(ourMax));
        oracle::Compare(ctx, originalMod, ourMod);
    };

    for (const RaceChoice& race : races) {
        for (int ability = 0; ability < 6; ability++) {
            char minName[16];
            char maxName[16];
            char modName[16];
            std::snprintf(minName, sizeof(minName), "MIN_%s", kAbilityNames[ability]);
            std::snprintf(maxName, sizeof(maxName), "MAX_%s", kAbilityNames[ability]);
            std::snprintf(modName, sizeof(modName), "MOD_%s", kAbilityNames[ability]);
            check(race.race, race.subRace, 4, 5, 0, ability, minName, maxName, modName);
        }
    }

    for (int classIndex = 0; classIndex < 11; classIndex++) {
        check(1, 0, classIndex, 7, 0, 0, "MIN_STR", "MAX_STR", "MOD_STR");
        check(2, 1, classIndex, 9, 0, 3, "MIN_INT", "MAX_INT", "MOD_INT");
    }

    const DWORD specializations[] = { 0, SPECMASK_CLERIC_ILMATER, SPECMASK_CLERIC_TALOS, SPECMASK_MONK_OLD_ORDER,
        SPECMASK_MONK_DARK_MOON, SPECMASK_PALADIN_HELM, SPECMASK_WIZARD_EVOKER, SPECMASK_WIZARD_TRANSMUTER,
        SPECMASK_WIZARD_UNIVERSAL };
    for (DWORD spec : specializations) {
        check(1, 0, CAIOBJECTTYPE_C_CLERIC - 1, 3, spec, 1, "MIN_DEX", "MAX_DEX", "MOD_DEX");
        check(1, 0, CAIOBJECTTYPE_C_WIZARD - 1, 4, spec, 2, "MIN_CON", "MAX_CON", "MOD_CON");
    }

    // Multi-class best-class pick and tie (first highest wins).
    for (int variant = 0; variant < 4; variant++) {
        uint8_t levels[11] = {};
        if (variant == 0) {
            levels[4] = 5;
            levels[2] = 3;
        } else if (variant == 1) {
            levels[4] = 5;
            levels[2] = 5;
        } else if (variant == 2) {
            levels[0] = 1;
            levels[10] = 9;
        } else {
            levels[8] = 12;
        }
        const uint8_t* levelsPtr = levels;
        char label[64];
        std::snprintf(label, sizeof(label), "multiclass variant %d", variant);
        ctx.SetInputs(label);
        BYTE originalMin = 0xAA;
        BYTE originalMax = 0xAA;
        INT originalMod = 0x12345678;
        BYTE originalAbility = 0xAA;
        ctx.CallOriginal([&] {
            uint8_t* sprite = OriginalBlock(0x7800);
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(0x2000);
            uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game));
            std::memcpy(chitin + kObjectGameOffset, &gamePointer, 4);
            SetOriginalPointer(kBaldurChitin, chitin);
            SetOriginalPointer(kChitin, chitin);
            std::memcpy(game, originalRules, kRuleTablesSize);
            Put<uint8_t>(sprite + kSpriteStartAIOffset + 6, 1);
            Put<uint8_t>(sprite + kSpriteStartAIOffset + 7, 0);
            std::memcpy(sprite + 0x920 + 0x47, levelsPtr, 11);
            void* minString = OriginalBlock(4);
            void* maxString = OriginalBlock(4);
            void* modString = OriginalBlock(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(minString, nullptr, "MIN_WIS");
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(maxString, nullptr, "MAX_WIS");
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(modString, nullptr, "MOD_WIS");
            reinterpret_cast<ResetAbilityFn>(kResetAbility)(nullptr, nullptr, sprite, minString, maxString,
                modString, &originalAbility, &originalMin, &originalMax, &originalMod);
        });
        std::memset(ourScreenStorage.data(), 0, ourScreenStorage.size());
        std::memset(ourSpriteStorage.data(), 0, ourSpriteStorage.size());
        ourSprite->m_startTypeAI.m_nRace = 1;
        ourSprite->m_startTypeAI.m_nSubRace = 0;
        std::memcpy(ourSprite->m_derivedStats.m_nClassLevels, levelsPtr, 11);
        BYTE ourAbility = 0xAA;
        BYTE ourMin = 0xAA;
        BYTE ourMax = 0xAA;
        INT ourMod = 0x12345678;
        ourScreen->ResetAbility(ourSprite, CString("MIN_WIS"), CString("MAX_WIS"), CString("MOD_WIS"), ourAbility,
            ourMin, ourMax, ourMod);
        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int32_t>(originalMin), static_cast<int32_t>(ourMin));
        oracle::Compare(ctx, static_cast<int32_t>(originalMax), static_cast<int32_t>(ourMax));
        oracle::Compare(ctx, originalMod, ourMod);
    }
}

// ---------------------------------------------------------------------------
// 0x5EDAB0 CUIControlButtonCharacterAbilitiesPlusMinus::OnLButtonDown and
// 0x5EE000 CUIControlButtonCharacterAbilitiesHotArea::OnHotAreaClick

constexpr uintptr_t kAbilitiesPlusMinusDown = 0x5EDAB0;
constexpr size_t kScreenEngineCharacterOffset = 0x1C60;
constexpr size_t kControlPanelOffset = 0x06;
constexpr size_t kControlActiveOffset = 0x1E;
constexpr size_t kControlMouseButtonsOffset = 0x138;
constexpr uintptr_t kAbilitiesHotAreaClick = 0x5EE000;
constexpr uintptr_t kCharacterUpdateHelp = 0x5E6840;
constexpr uintptr_t kPlusMinusBaseDown = 0x4E6520;
constexpr uintptr_t kOriginalMapOperator = 0x7FC1A5;
constexpr size_t kAbilityPanelSize = 0x40;
constexpr size_t kAbilityControlSize = 0x180;

struct AbilityResult {
    int32_t result = 0;
    std::string minToken;
    std::string maxToken;
    HelpCall help;
    BaseDownCall base;
};

std::string OurToken(CTlkTable& tlk, const CString& key)
{
    CString value;
    if (!tlk.m_mapTokens.Lookup(key, value)) {
        return "<missing>";
    }
    return std::string(static_cast<const char*>(value));
}

void PrepareOurTlk(CBaldurChitin* chitin)
{
    new (&chitin->m_cTlkTable) CTlkTable();
}

AbilityResult RunAbilityOriginal(CaseContext& ctx, uint32_t controlId, bool active, BYTE mouseButtons,
    const BYTE* minValues, const BYTE* maxValues, DWORD panelId)
{
    (void)minValues;
    AbilityResult result;
    g_helpCall = HelpCall {};
    g_baseDownCall = BaseDownCall {};
    g_originalTokenSlots.clear();

    ctx.CallOriginal([&] {
        uint8_t* chitin = OriginalBlock(0x2000);
        uint8_t* screen = OriginalBlock(0x2000);
        uint8_t* panel = OriginalBlock(kAbilityPanelSize);
        uint8_t* control = OriginalBlock(kAbilityControlSize);
        uint32_t screenPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen));
        std::memcpy(chitin + kScreenEngineCharacterOffset, &screenPointer, 4);
        SetOriginalPointer(kBaldurChitin, chitin);
        SetOriginalPointer(kChitin, chitin);
        Put<uint32_t>(panel + kPanelIdOffset, panelId);
        Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<uint32_t>(control + kControlIdOffset, controlId);
        Put<uint8_t>(control + kControlActiveOffset, active ? 1 : 0);
        Put<uint8_t>(control + kControlMouseButtonsOffset, mouseButtons);
        for (int i = 0; i < 6; i++) {
            Put<uint8_t>(screen + kScreenMinOffset + i, minValues[i]);
            Put<uint8_t>(screen + kScreenMaxOffset + i, maxValues[i]);
        }
        oracle_test::EntryPatch helpPatch(kCharacterUpdateHelp, reinterpret_cast<const void*>(&RecordCharacterUpdateHelp));
        oracle_test::EntryPatch basePatch(kPlusMinusBaseDown, reinterpret_cast<const void*>(&RecordBaseDown));
        oracle_test::EntryPatch mapPatch(kOriginalMapOperator, reinterpret_cast<const void*>(&RecordOriginalMapOperator));
        result.result = reinterpret_cast<int32_t(__fastcall*)(void*, void*, int32_t, int32_t)>(kAbilitiesPlusMinusDown)(
            control, nullptr, 0, 0);
        result.minToken = ReadOriginalToken(g_originalTokenSlots, "MINIMUM");
        result.maxToken = ReadOriginalToken(g_originalTokenSlots, "MAXIMUM");
    });
    result.help = g_helpCall;
    result.base = g_baseDownCall;
    return result;
}

void SetOurAbilityScores(CScreenCharacter* screen, const BYTE* minValues, const BYTE* maxValues)
{
    screen->m_nMinSTR = minValues[0];
    screen->m_nMinDEX = minValues[1];
    screen->m_nMinCON = minValues[2];
    screen->m_nMinINT = minValues[3];
    screen->m_nMinWIS = minValues[4];
    screen->m_nMinCHR = minValues[5];
    screen->m_nMaxSTR = maxValues[0];
    screen->m_nMaxDEX = maxValues[1];
    screen->m_nMaxCON = maxValues[2];
    screen->m_nMaxINT = maxValues[3];
    screen->m_nMaxWIS = maxValues[4];
    screen->m_nMaxCHR = maxValues[5];
}

AbilityResult RunAbilityOurs(uint32_t controlId, bool active, BYTE mouseButtons, const BYTE* minValues,
    const BYTE* maxValues, DWORD panelId)
{
    AbilityResult result;
    g_helpCall = HelpCall {};
    g_baseDownCall = BaseDownCall {};

    std::vector<uint8_t> chitinStorage(sizeof(CBaldurChitin), 0);
    std::vector<uint8_t> screenStorage(0x2000, 0);
    std::vector<uint8_t> panelStorage(kAbilityPanelSize, 0);
    std::vector<uint8_t> controlStorage(kAbilityControlSize, 0);
    auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.data());
    auto* screen = reinterpret_cast<CScreenCharacter*>(screenStorage.data());
    auto* panel = reinterpret_cast<CUIPanel*>(panelStorage.data());
    auto* control = reinterpret_cast<CUIControlButtonCharacterAbilitiesPlusMinus*>(controlStorage.data());
    PrepareOurTlk(chitin);
    chitin->m_pEngineCharacter = screen;
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    OurGlobalsReset reset;
    panel->m_nID = panelId;
    control->m_pPanel = panel;
    control->m_nID = controlId;
    control->m_bActive = active ? TRUE : FALSE;
    control->m_nMouseButtons = mouseButtons;
    SetOurAbilityScores(screen, minValues, maxValues);
    oracle_test::EntryPatch helpPatch(OurCharUpdateHelp(), reinterpret_cast<const void*>(&RecordCharacterUpdateHelp));
    oracle_test::EntryPatch basePatch(OurPlusMinusDown(), reinterpret_cast<const void*>(&RecordBaseDown));
    result.result = control->CUIControlButtonCharacterAbilitiesPlusMinus::OnLButtonDown(CPoint(0, 0)) ? 1 : 0;
    result.minToken = OurToken(chitin->m_cTlkTable, CString("MINIMUM"));
    result.maxToken = OurToken(chitin->m_cTlkTable, CString("MAXIMUM"));
    result.help = g_helpCall;
    result.base = g_baseDownCall;
    return result;
}

void CompareAbilityResult(CaseContext& ctx, const AbilityResult& original, const AbilityResult& ours)
{
    oracle::Compare(ctx, original.result, ours.result);
    oracle::Compare(ctx, original.minToken, ours.minToken);
    oracle::Compare(ctx, original.maxToken, ours.maxToken);
    oracle::Compare(ctx, original.help.calls, ours.help.calls);
    oracle::Compare(ctx, original.help.panelId, ours.help.panelId);
    oracle::Compare(ctx, original.help.textId, ours.help.textId);
    oracle::Compare(ctx, original.help.strId, ours.help.strId);
    oracle::Compare(ctx, original.base.calls, ours.base.calls);
    oracle::Compare(ctx, original.base.x, ours.base.x);
    oracle::Compare(ctx, original.base.y, ours.base.y);
}

void CharacterAbilitiesPlusMinusDown(CaseContext& ctx)
{
    BYTE minValues[6] = { 3, 4, 5, 6, 7, 8 };
    BYTE maxValues[6] = { 18, 19, 20, 21, 22, 23 };
    const uint32_t ids[] = { 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27 };
    for (uint32_t id : ids) {
        for (bool active : { false, true }) {
            for (BYTE buttons : { static_cast<BYTE>(0), static_cast<BYTE>(1), static_cast<BYTE>(2),
                     static_cast<BYTE>(3) }) {
                char label[96];
                std::snprintf(label, sizeof(label), "id %u, active %d, buttons 0x%X", id, active ? 1 : 0, buttons);
                ctx.SetInputs(label);
                AbilityResult original = RunAbilityOriginal(ctx, id, active, buttons, minValues, maxValues, 7);
                AbilityResult ours = RunAbilityOurs(id, active, buttons, minValues, maxValues, 7);
                ctx.CountInputs(1);
                CompareAbilityResult(ctx, original, ours);
            }
        }
    }
    // Different minimum/maximum bytes, panel ids, and point passes.
    for (int variant = 0; variant < 3; variant++) {
        for (int i = 0; i < 6; i++) {
            minValues[i] = static_cast<BYTE>(variant == 0 ? 0 : (variant == 1 ? 50 : 255));
            maxValues[i] = static_cast<BYTE>(variant == 0 ? 0 : (variant == 1 ? 100 : 18));
        }
        for (uint32_t id : ids) {
            char label[96];
            std::snprintf(label, sizeof(label), "variant %d, id %u", variant, id);
            ctx.SetInputs(label);
            AbilityResult original = RunAbilityOriginal(ctx, id, true, 1, minValues, maxValues,
                static_cast<DWORD>(57 + variant));
            AbilityResult ours = RunAbilityOurs(id, true, 1, minValues, maxValues, static_cast<DWORD>(57 + variant));
            ctx.CountInputs(1);
            CompareAbilityResult(ctx, original, ours);
        }
    }
}

void CharacterAbilitiesHotArea(CaseContext& ctx)
{
    BYTE minValues[6] = { 3, 4, 5, 6, 7, 8 };
    BYTE maxValues[6] = { 18, 19, 20, 21, 22, 23 };
    const uint32_t ids[] = { 30, 31, 32, 33, 34, 35 };

    AbilityResult resultsOriginal[12];
    AbilityResult resultsOurs[12];
    int count = 0;
    for (uint32_t id : ids) {
        for (int variant = 0; variant < 2; variant++) {
            for (int i = 0; i < 6; i++) {
                minValues[i] = static_cast<BYTE>(variant == 0 ? 3 + i : 0);
                maxValues[i] = static_cast<BYTE>(variant == 0 ? 18 + i : 255);
            }
            char label[96];
            std::snprintf(label, sizeof(label), "id %u, variant %d", id, variant);
            ctx.SetInputs(label);

            g_helpCall = HelpCall {};
            g_originalTokenSlots.clear();
            ctx.CallOriginal([&] {
                uint8_t* chitin = OriginalBlock(0x2000);
                uint8_t* screen = OriginalBlock(0x2000);
                uint8_t* panel = OriginalBlock(kAbilityPanelSize);
                uint8_t* control = OriginalBlock(kAbilityControlSize);
                uint32_t screenPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen));
                std::memcpy(chitin + kScreenEngineCharacterOffset, &screenPointer, 4);
                SetOriginalPointer(kBaldurChitin, chitin);
                SetOriginalPointer(kChitin, chitin);
                Put<uint32_t>(panel + kPanelIdOffset, 7);
                Put<uint32_t>(control + kControlPanelOffset,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
                Put<uint32_t>(control + kControlIdOffset, id);
                for (int i = 0; i < 6; i++) {
                    Put<uint8_t>(screen + kScreenMinOffset + i, minValues[i]);
                    Put<uint8_t>(screen + kScreenMaxOffset + i, maxValues[i]);
                }
                oracle_test::EntryPatch helpPatch(kCharacterUpdateHelp,
                    reinterpret_cast<const void*>(&RecordCharacterUpdateHelp));
                oracle_test::EntryPatch mapPatch(kOriginalMapOperator,
                    reinterpret_cast<const void*>(&RecordOriginalMapOperator));
                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kAbilitiesHotAreaClick)(
                    control, nullptr, 0, 0);
            });
            AbilityResult orig;
            orig.minToken = ReadOriginalToken(g_originalTokenSlots, "MINIMUM");
            orig.maxToken = ReadOriginalToken(g_originalTokenSlots, "MAXIMUM");
            orig.help = g_helpCall;
            resultsOriginal[count] = orig;

            g_helpCall = HelpCall {};
            std::vector<uint8_t> chitinStorage(sizeof(CBaldurChitin), 0);
            std::vector<uint8_t> screenStorage(0x2000, 0);
            std::vector<uint8_t> panelStorage(kAbilityPanelSize, 0);
            std::vector<uint8_t> controlStorage(kAbilityControlSize, 0);
            auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.data());
            auto* screen = reinterpret_cast<CScreenCharacter*>(screenStorage.data());
            auto* panel = reinterpret_cast<CUIPanel*>(panelStorage.data());
            auto* control = reinterpret_cast<CUIControlButtonCharacterAbilitiesHotArea*>(controlStorage.data());
            PrepareOurTlk(chitin);
            chitin->m_pEngineCharacter = screen;
            g_pBaldurChitin = chitin;
            g_pChitin = reinterpret_cast<CChitin*>(chitin);
            OurGlobalsReset reset;
            panel->m_nID = 7;
            control->m_pPanel = panel;
            control->m_nID = id;
            SetOurAbilityScores(screen, minValues, maxValues);
            oracle_test::EntryPatch helpPatch(OurCharUpdateHelp(),
                reinterpret_cast<const void*>(&RecordCharacterUpdateHelp));
            control->CUIControlButtonCharacterAbilitiesHotArea::OnHotAreaClick(CPoint(0, 0));
            AbilityResult ours;
            ours.minToken = OurToken(chitin->m_cTlkTable, CString("MINIMUM"));
            ours.maxToken = OurToken(chitin->m_cTlkTable, CString("MAXIMUM"));
            ours.help = g_helpCall;
            resultsOurs[count] = ours;
            count++;
        }
    }
    for (int i = 0; i < count; i++) {
        ctx.SetInputs("hot area input " + std::to_string(i));
        ctx.CountInputs(1);
        CompareAbilityResult(ctx, resultsOriginal[i], resultsOurs[i]);
    }
}

// ---------------------------------------------------------------------------
// Scroll bars: 0x5EE3F0/0x5EE4F0 (hated race), 0x5F6BD0 (feats),
// 0x5F9580/0x5F9640/0x5F9720 (information popup 57).

constexpr uintptr_t kHatedPageUp = 0x5EE3F0;
constexpr uintptr_t kHatedPageDown = 0x5EE4F0;
constexpr uintptr_t kHatedInvalidate = 0x5EE6D0;
constexpr uintptr_t kFeatsOnScroll = 0x5F6BD0;
constexpr uintptr_t kFeatsInvalidate = 0x5F6CA0;
constexpr uintptr_t kInfoPageUp = 0x5F9580;
constexpr uintptr_t kInfoPageDown = 0x5F9640;
constexpr uintptr_t kInfoOnScroll = 0x5F9720;
constexpr uintptr_t kCharUpdatePopupPanel = 0x5E0B20;
constexpr uintptr_t kScrollAdjust = 0x4E4C80;
constexpr size_t kScreenTopFeatOffset = 0x64A;
constexpr size_t kScreenTopHatedRaceOffset = 0x7F6;
constexpr size_t kScreenInfoCountOffset = 0x184E;
constexpr size_t kScreenInfoTopOffset = 0x1852;
constexpr size_t kScrollControlSize = 0x200;
constexpr size_t kScrollField142Offset = 0x142;
constexpr size_t kScrollField144Offset = 0x144;
constexpr size_t kScrollField146Offset = 0x146;

struct PopupCall {
    int32_t calls = 0;
    DWORD panelId = 0;
    void* sprite = 0;
};

PopupCall g_popupCall;

void __fastcall RecordUpdatePopupPanel(void*, void*, DWORD panelId, void* sprite)
{
    g_popupCall.calls++;
    g_popupCall.panelId = panelId;
    g_popupCall.sprite = sprite;
}

void* g_scrollVtable[0x84 / 4];

void InitScrollVtable()
{
    if (g_scrollVtable[0] != nullptr) {
        return;
    }
    for (void*& slot : g_scrollVtable) {
        slot = reinterpret_cast<void*>(&RecordInvalidateRect);
    }
}

uint8_t* MakeScrollControl(int16_t range, int16_t position)
{
    auto* control = new uint8_t[kScrollControlSize]();
    Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(g_scrollVtable)));
    Put<int16_t>(control + kScrollField142Offset, range);
    Put<int16_t>(control + kScrollField144Offset, position);
    Put<uint8_t>(control + kScrollField146Offset, 0);
    return control;
}

int16_t ReadScrollPosition(const uint8_t* control)
{
    int16_t value = 0;
    std::memcpy(&value, control + kScrollField144Offset, sizeof(value));
    return value;
}

void PrepareOurScrollControl(uint8_t* control, int16_t range, int16_t position)
{
    *reinterpret_cast<void**>(control) = g_scrollVtable;
    auto* typed = reinterpret_cast<CUIControlScrollBar*>(control);
    typed->field_142 = range;
    typed->field_144 = position;
    typed->field_146 = 0;
}

int16_t ReadOurScrollPosition(const uint8_t* control)
{
    return reinterpret_cast<const CUIControlScrollBar*>(control)->field_144;
}

struct ScrollResult {
    int32_t top = 0;
    int32_t scrollPosition = 0;
    int32_t invalidateCalls = 0;
    PopupCall popup;
};

void CharacterHatedRacePage(CaseContext& ctx)
{
    InitScrollVtable();
    OurGlobalsReset reset;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalScreen = nullptr;
    ctx.SetInputs("building the original's blocks");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(0x2000);
        originalScreen = OriginalBlock(0x2000);
        uint8_t* originalGame = OriginalBlock(0x100);
        uint32_t screenPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalScreen));
        uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalGame));
        std::memcpy(originalChitin + kScreenEngineCharacterOffset, &screenPointer, 4);
        std::memcpy(originalChitin + kObjectGameOffset, &gamePointer, 4);
        SetOriginalPointer(kBaldurChitin, originalChitin);
        SetOriginalPointer(kChitin, originalChitin);
    });

    std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
    std::vector<uint8_t> ourScreenStorage(0x2000, 0);
    std::vector<uint8_t> ourGameStorage(0x100, 0);
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    auto* ourScreen = reinterpret_cast<CScreenCharacter*>(ourScreenStorage.data());
    ourChitin->m_pObjectGame = reinterpret_cast<CInfGame*>(ourGameStorage.data());
    ourChitin->m_pEngineCharacter = ourScreen;
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    auto check = [&](bool pageUp, int32_t top, DWORD lines, int16_t scrollRange, int16_t scrollPosition) {
        char label[128];
        std::snprintf(label, sizeof(label), "%s top %d, lines 0x%X, range %d, pos %d",
            pageUp ? "page up" : "page down", top, lines, scrollRange, scrollPosition);
        ctx.SetInputs(label);
        uint8_t* control = MakeScrollControl(scrollRange, scrollPosition);

        ScrollResult original;
        ctx.CallOriginal([&] {
            Put<int32_t>(originalScreen + kScreenTopHatedRaceOffset, top);
            g_invalidateCall = InvalidCall {};
            oracle_test::EntryPatch invalidatePatch(kHatedInvalidate,
                reinterpret_cast<const void*>(&RecordInvalidateRect));
            reinterpret_cast<void(__fastcall*)(void*, void*, DWORD)>(pageUp ? kHatedPageUp : kHatedPageDown)(
                control, nullptr, lines);
            int32_t newTop = 0;
            std::memcpy(&newTop, originalScreen + kScreenTopHatedRaceOffset, 4);
            original.top = newTop;
        });
        original.scrollPosition = ReadScrollPosition(control);
        original.invalidateCalls = g_invalidateCall.calls;

        // reset control for our side
        PrepareOurScrollControl(control, scrollRange, scrollPosition);
        ourScreen->m_nTopHatedRace = top;
        g_invalidateCall = InvalidCall {};
        ScrollResult ours;
        {
            oracle_test::EntryPatch invalidatePatch(OurHatedInvalidate(),
                reinterpret_cast<const void*>(&RecordInvalidateRect));
            auto* typed = reinterpret_cast<CUIControlScrollBarCharacterHatedRace*>(control);
            if (pageUp) {
                typed->CUIControlScrollBarCharacterHatedRace::OnPageUp(lines);
            } else {
                typed->CUIControlScrollBarCharacterHatedRace::OnPageDown(lines);
            }
        }
        ours.top = ourScreen->m_nTopHatedRace;
        ours.scrollPosition = ReadOurScrollPosition(control);
        ours.invalidateCalls = g_invalidateCall.calls;

        ctx.CountInputs(1);
        oracle::Compare(ctx, original.top, ours.top);
        oracle::Compare(ctx, original.scrollPosition, ours.scrollPosition);
        oracle::Compare(ctx, original.invalidateCalls, ours.invalidateCalls);
    };

    const DWORD lineValues[] = { 0, 1, 2, 3, 5, 10, 11, 12, 16, 20, 0xFFFFFFFFu };
    for (DWORD lines : lineValues) {
        for (int32_t top = 0; top <= 16; top++) {
            check(true, top, lines, 100, 0);
            check(false, top, lines, 100, 0);
        }
    }
    for (int16_t range : { static_cast<int16_t>(1), static_cast<int16_t>(16), static_cast<int16_t>(100),
             static_cast<int16_t>(32767) }) {
        check(true, 8, 3, range, 0);
        check(false, 2, 5, range, 0);
    }
}

void CharacterFeatsScroll(CaseContext& ctx)
{
    InitScrollVtable();
    OurGlobalsReset reset;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalScreen = nullptr;
    ctx.SetInputs("building the original's blocks");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(0x2000);
        originalScreen = OriginalBlock(0x2000);
        uint32_t screenPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalScreen));
        std::memcpy(originalChitin + kScreenEngineCharacterOffset, &screenPointer, 4);
        SetOriginalPointer(kBaldurChitin, originalChitin);
        SetOriginalPointer(kChitin, originalChitin);
    });
    std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
    std::vector<uint8_t> ourScreenStorage(0x2000, 0);
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    auto* ourScreen = reinterpret_cast<CScreenCharacter*>(ourScreenStorage.data());
    ourChitin->m_pEngineCharacter = ourScreen;
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    const int16_t positions[] = { 0, 1, 5, 10, 20, 40, 64, 66, 70, 100, 255, -1 };
    const int16_t ranges[] = { 1, 2, 5, 7, 20, 50, 100, 127, -1, -50 };
    for (int16_t position : positions) {
        for (int16_t range : ranges) {
            char label[96];
            std::snprintf(label, sizeof(label), "position %d, range %d", position, range);
            ctx.SetInputs(label);
            uint8_t* control = MakeScrollControl(range, position);

            ScrollResult original;
            ctx.CallOriginal([&] {
                int16_t initial = 7;
                std::memcpy(originalScreen + kScreenTopFeatOffset, &initial, 2);
                g_invalidateCall = InvalidCall {};
                oracle_test::EntryPatch invalidatePatch(kFeatsInvalidate,
                    reinterpret_cast<const void*>(&RecordInvalidateRect));
                reinterpret_cast<void(__fastcall*)(void*, void*)>(kFeatsOnScroll)(control, nullptr);
                int16_t newTop = 0;
                std::memcpy(&newTop, originalScreen + kScreenTopFeatOffset, 2);
                original.top = newTop;
            });
            original.scrollPosition = ReadScrollPosition(control);
            original.invalidateCalls = g_invalidateCall.calls;

            PrepareOurScrollControl(control, range, position);
            ourScreen->m_nTopFeat = 7;
            g_invalidateCall = InvalidCall {};
            ScrollResult ours;
            {
                oracle_test::EntryPatch invalidatePatch(OurFeatsInvalidate(),
                    reinterpret_cast<const void*>(&RecordInvalidateRect));
                auto* typed = reinterpret_cast<CUIControlScrollBarCharacterFeats*>(control);
                typed->CUIControlScrollBarCharacterFeats::OnScroll();
            }
            ours.top = ourScreen->m_nTopFeat;
            ours.scrollPosition = ReadOurScrollPosition(control);
            ours.invalidateCalls = g_invalidateCall.calls;

            ctx.CountInputs(1);
            oracle::Compare(ctx, original.top, ours.top);
            oracle::Compare(ctx, original.scrollPosition, ours.scrollPosition);
            oracle::Compare(ctx, original.invalidateCalls, ours.invalidateCalls);
        }
    }
}

void CharacterInfoScroll(CaseContext& ctx)
{
    InitScrollVtable();
    OurGlobalsReset reset;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalScreen = nullptr;
    ctx.SetInputs("building the original's blocks");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(0x2000);
        originalScreen = OriginalBlock(0x2000);
        uint32_t screenPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalScreen));
        std::memcpy(originalChitin + kScreenEngineCharacterOffset, &screenPointer, 4);
        SetOriginalPointer(kBaldurChitin, originalChitin);
        SetOriginalPointer(kChitin, originalChitin);
    });
    std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
    std::vector<uint8_t> ourScreenStorage(0x2000, 0);
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    auto* ourScreen = reinterpret_cast<CScreenCharacter*>(ourScreenStorage.data());
    ourChitin->m_pEngineCharacter = ourScreen;
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    const DWORD lineValues[] = { 0, 1, 2, 5, 10, 11, 12, 15, 0xFFFFFFFFu };
    const int32_t counts[] = { 0, 10, 11, 12, 13, 15, 20, 25, 40 };
    for (int32_t count : counts) {
        for (int32_t top = 0; top <= 30; top += 3) {
            for (DWORD lines : lineValues) {
                for (int which = 0; which < 2; which++) {
                    char label[128];
                    std::snprintf(label, sizeof(label), "%s count %d, top %d, lines 0x%X",
                        which == 0 ? "page up" : "page down", count, top, lines);
                    ctx.SetInputs(label);
                    uint8_t* control = MakeScrollControl(100, 0);
                    PopupCall originalPopup = PopupCall {};
                    g_popupCall = PopupCall {};
                    int32_t originalTop = 0;
                    int32_t originalScroll = 0;
                    int32_t originalInvalid = 0;
                    ctx.CallOriginal([&] {
                        Put<int32_t>(originalScreen + kScreenInfoCountOffset, count);
                        Put<int32_t>(originalScreen + kScreenInfoTopOffset, top);
                        g_popupCall = PopupCall {};
                        g_invalidateCall = InvalidCall {};
                        oracle_test::EntryPatch popupPatch(kCharUpdatePopupPanel,
                            reinterpret_cast<const void*>(&RecordUpdatePopupPanel));
                        reinterpret_cast<void(__fastcall*)(void*, void*, DWORD)>(
                            which == 0 ? kInfoPageUp : kInfoPageDown)(control, nullptr, lines);
                        std::memcpy(&originalTop, originalScreen + kScreenInfoTopOffset, 4);
                        originalPopup = g_popupCall;
                        originalScroll = ReadScrollPosition(control);
                        originalInvalid = g_invalidateCall.calls;
                    });

                    PrepareOurScrollControl(control, 100, 0);
                    ourScreen->field_184E = count;
                    ourScreen->field_1852 = top;
                    g_popupCall = PopupCall {};
                    g_invalidateCall = InvalidCall {};
                    int32_t ourTop = 0;
                    int32_t ourScroll = 0;
                    int32_t ourInvalid = 0;
                    PopupCall ourPopup = PopupCall {};
                    {
                        oracle_test::EntryPatch popupPatch(OurCharUpdatePopupPanel(),
                            reinterpret_cast<const void*>(&RecordUpdatePopupPanel));
                        auto* typed = reinterpret_cast<CUIControlScrollbarCharacter5F9410*>(control);
                        if (which == 0) {
                            typed->CUIControlScrollbarCharacter5F9410::OnPageUp(lines);
                        } else {
                            typed->CUIControlScrollbarCharacter5F9410::OnPageDown(lines);
                        }
                    }
                    ourTop = ourScreen->field_1852;
                    ourPopup = g_popupCall;
                    ourScroll = ReadOurScrollPosition(control);
                    ourInvalid = g_invalidateCall.calls;

                    ctx.CountInputs(1);
                    oracle::Compare(ctx, originalTop, ourTop);
                    oracle::Compare(ctx, originalScroll, ourScroll);
                    oracle::Compare(ctx, originalInvalid, ourInvalid);
                    oracle::Compare(ctx, originalPopup.calls, ourPopup.calls);
                    oracle::Compare(ctx, originalPopup.panelId, ourPopup.panelId);
                    oracle::Compare(ctx, originalPopup.sprite, ourPopup.sprite);
                }
            }
        }
        // OnScroll: the thumb position controls the top.
        for (int16_t position : { static_cast<int16_t>(0), static_cast<int16_t>(1), static_cast<int16_t>(2),
                 static_cast<int16_t>(5), static_cast<int16_t>(10), static_cast<int16_t>(50), static_cast<int16_t>(100),
                 static_cast<int16_t>(200), static_cast<int16_t>(-1) }) {
            for (int16_t range : { static_cast<int16_t>(1), static_cast<int16_t>(5), static_cast<int16_t>(100),
                     static_cast<int16_t>(255) }) {
                char label[128];
                std::snprintf(label, sizeof(label), "onscroll count %d, pos %d, range %d", count, position, range);
                ctx.SetInputs(label);
                uint8_t* control = MakeScrollControl(range, position);
                int32_t originalTop = 0;
                int32_t originalScroll = 0;
                PopupCall originalPopup = PopupCall {};
                ctx.CallOriginal([&] {
                    Put<int32_t>(originalScreen + kScreenInfoCountOffset,
                        static_cast<uint32_t>(count));
                    Put<int32_t>(originalScreen + kScreenInfoTopOffset, 99);
                    g_popupCall = PopupCall {};
                    oracle_test::EntryPatch popupPatch(kCharUpdatePopupPanel,
                        reinterpret_cast<const void*>(&RecordUpdatePopupPanel));
                    reinterpret_cast<void(__fastcall*)(void*, void*)>(kInfoOnScroll)(control, nullptr);
                    std::memcpy(&originalTop, originalScreen + kScreenInfoTopOffset, 4);
                    originalPopup = g_popupCall;
                    originalScroll = ReadScrollPosition(control);
                });
                PrepareOurScrollControl(control, range, position);
                ourScreen->field_184E = count;
                ourScreen->field_1852 = 99;
                g_popupCall = PopupCall {};
                int32_t ourTop = 0;
                int32_t ourScroll = 0;
                PopupCall ourPopup = PopupCall {};
                {
                    oracle_test::EntryPatch popupPatch(OurCharUpdatePopupPanel(),
                        reinterpret_cast<const void*>(&RecordUpdatePopupPanel));
                    auto* typed = reinterpret_cast<CUIControlScrollbarCharacter5F9410*>(control);
                    typed->CUIControlScrollbarCharacter5F9410::OnScroll();
                }
                ourTop = ourScreen->field_1852;
                ourPopup = g_popupCall;
                ourScroll = ReadOurScrollPosition(control);
                ctx.CountInputs(1);
                oracle::Compare(ctx, originalTop, ourTop);
                oracle::Compare(ctx, originalScroll, ourScroll);
                oracle::Compare(ctx, originalPopup.calls, ourPopup.calls);
                oracle::Compare(ctx, originalPopup.panelId, ourPopup.panelId);
                oracle::Compare(ctx, originalPopup.sprite, ourPopup.sprite);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x6595A0 CUIControlButtonOptionsHotArea::OnHotAreaClick

constexpr uintptr_t kOptionsHotAreaClick = 0x6595A0;
constexpr uintptr_t kOptionsUpdateHelp = 0x657360;
constexpr size_t kOptionsPanelSize = 0x40;
constexpr size_t kOptionsControlSize = 0x40;
constexpr size_t kEngineOptionsOffset = 0x1C78;

struct OptionsHelpCall {
    int32_t calls = 0;
    DWORD panelId = 0;
    DWORD textId = 0;
    DWORD strId = 0;
};

OptionsHelpCall g_optionsHelp;

void __fastcall RecordOptionsHelpHook(void*, void*, DWORD panelId, DWORD textId, DWORD strId)
{
    g_optionsHelp.calls++;
    g_optionsHelp.panelId = panelId;
    g_optionsHelp.textId = textId;
    g_optionsHelp.strId = strId;
}

void OptionsHotArea(CaseContext& ctx)
{
    struct Entry {
        DWORD panel;
        DWORD control;
    };
    const Entry entries[] = {
        { 6, 35 },
        { 6, 36 },
        { 6, 37 },
        { 6, 38 },
        { 6, 44 },
        { 6, 46 },
        { 6, 48 },
        { 6, 50 },
        { 6, 52 },
        { 6, 54 },
        { 7, 16 },
        { 7, 17 },
        { 7, 18 },
        { 7, 19 },
        { 7, 20 },
        { 7, 28 },
        { 8, 21 },
        { 8, 22 },
        { 8, 23 },
        { 8, 24 },
        { 8, 25 },
        { 8, 27 },
        { 8, 44 },
        { 8, 46 },
        { 8, 49 },
        { 9, 30 },
        { 9, 31 },
        { 9, 32 },
        { 9, 33 },
        { 9, 34 },
        { 9, 35 },
        { 9, 36 },
        { 9, 37 },
        { 10, 17 },
        { 10, 18 },
        { 10, 19 },
        { 10, 20 },
        { 10, 21 },
        { 10, 22 },
        { 10, 24 },
        { 10, 28 },
        { 10, 31 },
        { 10, 34 },
        { 10, 37 },
        { 12, 18 },
        { 12, 19 },
        { 12, 20 },
        { 12, 21 },
        { 12, 57 },
    };

    auto check = [&](DWORD panelId, DWORD controlId, DWORD goreOption) {
        char label[96];
        std::snprintf(label, sizeof(label), "panel %u, control %u, gore %u", panelId, controlId, goreOption);
        ctx.SetInputs(label);

        OptionsHelpCall original = OptionsHelpCall {};
        g_optionsHelp = OptionsHelpCall {};
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(0x5000);
            uint8_t* screen = OriginalBlock(0x2000);
            uint8_t* panel = OriginalBlock(kOptionsPanelSize);
            uint8_t* control = OriginalBlock(kOptionsControlSize);
            uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game));
            uint32_t screenPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen));
            std::memcpy(chitin + kObjectGameOffset, &gamePointer, 4);
            std::memcpy(chitin + kEngineOptionsOffset, &screenPointer, 4);
            SetOriginalPointer(kBaldurChitin, chitin);
            SetOriginalPointer(kChitin, chitin);
            Put<uint32_t>(game + 0x43EE, goreOption);
            Put<uint32_t>(panel + kPanelIdOffset, panelId);
            Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            Put<uint32_t>(control + kControlIdOffset, controlId);
            oracle_test::EntryPatch helpPatch(kOptionsUpdateHelp,
                reinterpret_cast<const void*>(&RecordOptionsHelpHook));
            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOptionsHotAreaClick)(
                control, nullptr, 0, 0);
        });
        original = g_optionsHelp;

        g_optionsHelp = OptionsHelpCall {};
        std::vector<uint8_t> chitinStorage(sizeof(CBaldurChitin), 0);
        std::vector<uint8_t> gameStorage(0x5000, 0);
        std::vector<uint8_t> screenStorage(0x2000, 0);
        std::vector<uint8_t> panelStorage(kOptionsPanelSize, 0);
        std::vector<uint8_t> controlStorage(kOptionsControlSize, 0);
        auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.data());
        auto* game = reinterpret_cast<CInfGame*>(gameStorage.data());
        auto* screen = reinterpret_cast<CScreenOptions*>(screenStorage.data());
        auto* panel = reinterpret_cast<CUIPanel*>(panelStorage.data());
        auto* control = reinterpret_cast<CUIControlButtonOptionsHotArea*>(controlStorage.data());
        chitin->m_pObjectGame = game;
        chitin->m_pEngineOptions = screen;
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        OurGlobalsReset reset;
        game->m_cOptions.m_nGoreOption = goreOption;
        panel->m_nID = panelId;
        control->m_pPanel = panel;
        control->m_nID = controlId;
        oracle_test::EntryPatch helpPatch(OurOptionsUpdateHelp(),
            reinterpret_cast<const void*>(&RecordOptionsHelpHook));
        control->CUIControlButtonOptionsHotArea::OnHotAreaClick(CPoint(0, 0));
        OptionsHelpCall ours = g_optionsHelp;

        ctx.CountInputs(1);
        oracle::Compare(ctx, original.calls, ours.calls);
        oracle::Compare(ctx, original.panelId, ours.panelId);
        oracle::Compare(ctx, original.textId, ours.textId);
        oracle::Compare(ctx, original.strId, ours.strId);
    };

    for (const Entry& entry : entries) {
        if (entry.panel == 8 && entry.control == 27) {
            check(entry.panel, entry.control, 0);
            check(entry.panel, entry.control, 1);
        } else {
            check(entry.panel, entry.control, 0);
        }
    }
}

} // namespace

ORACLE_CASE("combat/dex_armor_class", DexArmorClass);

// CUtil::SplitString (0x780CF0): the line loop, including its double-byte
// handling. __cdecl, nine arguments pushed right to left (the suggested split
// length, the remainder flag, bDemanded, bDivideWords, the output array, the
// maximum count, the line length, the source CString and the font).
//
// The font is a synthetic one: a zeroed CVidFont whose pRes (+0xA8) points at
// a zeroed CResCell whose parsed flag (+0x50), BAM header (+0x54), frames
// (+0x5C), sequences (+0x60) and frame list (+0x64) describe one 5x7 frame, so
// every character is 5 px wide (CVidFont::GetStringLength 0x792D40 reads the
// frame). The chitin's font name (+0x2E8) points at an empty string so the
// font takes the BAM path (strcmp at 0x792D5A). bDemanded is TRUE so nothing
// goes through the resource manager.
//
// Only the single-byte arm is oracle-tested: IsDBCSLeadByte (the host's) uses
// the ANSI code page, so with the flag on a Western rig the original would
// treat no byte as a lead byte while our shim returns FALSE for every byte;
// the double-byte branch has the unit test (tests/test_ui_misc.cpp, whose
// lead-byte table makes a pair straddle the budget).
using SplitStringFn = uint8_t(__cdecl*)(const void* pFont, const void* sSource, uint16_t nLineLength,
    uint8_t nMaxStrings, void* pStringsOut, int32_t bDivideWords, int32_t bDemanded,
    int32_t bCheckRemainderForNewLine, uint16_t nSuggestedSplitLength);
constexpr uintptr_t kSplitString = 0x780CF0;
constexpr size_t kFontNameOffset = 0x2E8; // CChitin::m_sFontName
constexpr size_t kFontResOffset = 0xA8; // CVidCell::pRes
constexpr size_t kCellParsedOffset = 0x50;
constexpr size_t kCellBamHeaderOffset = 0x54;
constexpr size_t kCellFramesOffset = 0x5C;
constexpr size_t kCellSequencesOffset = 0x60;
constexpr size_t kCellFrameListOffset = 0x64;
constexpr size_t kCellFrameListSizeOffset = 0x68;
constexpr size_t kCellCacheHeaderOffset = 0x7E;

// The original CString: the buffer pointer is the member, the length word at
// data - 8, the bytes at the pointer (messages_wire's ReadCString).
std::string ReadCStringAt(const uint8_t* member)
{
    const char* data = nullptr;
    std::memcpy(&data, member, sizeof(data));
    if (data == nullptr) {
        return std::string();
    }
    int32_t length = 0;
    std::memcpy(&length, data - 8, sizeof(length));
    return length > 0 ? std::string(data, static_cast<size_t>(length)) : std::string();
}

void CaseSplitString(CaseContext& ctx)
{
    OurGlobalsReset reset;
    uint8_t* chitin = nullptr;
    uint8_t* font = nullptr;
    uint8_t* cell = nullptr;
    uint8_t* bam = nullptr;
    uint8_t* frame = nullptr;
    uint8_t* sequence = nullptr;
    uint8_t* frameList = nullptr;
    uint8_t* empty = nullptr;
    ctx.SetInputs("building the original's chitin and font");
    ctx.CallOriginal([&] {
        chitin = OriginalBlock(0x1000);
        font = OriginalBlock(0x1000);
        cell = OriginalBlock(0x100);
        bam = OriginalBlock(0x20);
        frame = OriginalBlock(0x10);
        sequence = OriginalBlock(8);
        frameList = OriginalBlock(8);
        empty = OriginalBlock(1);
        SetOriginalPointer(kChitin, chitin);

        auto putPointer = [](uint8_t* at, size_t offset, const void* value) {
            const uint32_t pointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(value));
            std::memcpy(at + offset, &pointer, 4);
        };
        putPointer(chitin, kFontNameOffset, empty);
        const uint16_t noDbcs = 0;
        std::memcpy(chitin + kDbcsOffset, &noDbcs, 2);
        putPointer(font, kFontResOffset, cell);
        const uint8_t parsed = 1;
        std::memcpy(cell + kCellParsedOffset, &parsed, 1);
        putPointer(cell, kCellBamHeaderOffset, bam);
        putPointer(cell, kCellFramesOffset, frame);
        putPointer(cell, kCellSequencesOffset, sequence);
        putPointer(cell, kCellFrameListOffset, frameList);
        const uint16_t frameListSize = 1;
        std::memcpy(cell + kCellFrameListSizeOffset, &frameListSize, 2);
        const uint8_t cacheHeader = 0;
        std::memcpy(cell + kCellCacheHeaderOffset, &cacheHeader, 1);

        // BAMHEADER: nFrames (8), nSequences (10).
        const uint16_t oneFrame = 1;
        std::memcpy(bam + 8, &oneFrame, 2);
        const uint8_t oneSequence = 1;
        std::memcpy(bam + 10, &oneSequence, 1);
        // FRAMEENTRY: nWidth (0) 5, nHeight (2) 7.
        const uint16_t five = 5;
        const uint16_t seven = 7;
        std::memcpy(frame, &five, 2);
        std::memcpy(frame + 2, &seven, 2);
        // SEQUENCEENTRY: nFrames (0) 1, nStartingFrame (2) 0.
        std::memcpy(sequence, &oneFrame, 2);
        // The frame list's single index 0.
        const uint16_t zero = 0;
        std::memcpy(frameList, &zero, 2);
    });

    std::vector<uint8_t> ourChitinStorage(sizeof(CChitin), 0);
    auto* ourChitin = reinterpret_cast<CChitin*>(ourChitinStorage.data());
    // SplitString's font reads the chitin's font name, a CString (a bare
    // zeroed CChitin cannot hold one), so construct just that member.
    new (&ourChitin->m_sFontName) CString();
    struct FontNameReset {
        CString* pName;
        ~FontNameReset() { pName->~CString(); }
    } nameReset { &ourChitin->m_sFontName };
    ourChitin->m_sFontName = "";
    ourChitin->field_1A0 = 0;
    g_pChitin = ourChitin;

    std::vector<uint8_t> ourFontStorage(sizeof(CVidFont), 0);
    std::vector<uint8_t> ourCellStorage(sizeof(CResCell), 0);
    auto* ourFont = reinterpret_cast<CVidFont*>(ourFontStorage.data());
    auto* ourCell = reinterpret_cast<CResCell*>(ourCellStorage.data());
    BAMHEADER ourBam = {};
    ourBam.nFrames = 1;
    ourBam.nSequences = 1;
    FRAMEENTRY ourFrame = {};
    ourFrame.nWidth = 5;
    ourFrame.nHeight = 7;
    SEQUENCEENTRY ourSequence = { 1, 0 };
    WORD ourFrameList = 0;
    ourCell->m_bParsed = TRUE;
    ourCell->m_pBamHeader = &ourBam;
    ourCell->m_pFrames = &ourFrame;
    ourCell->m_pSequences = &ourSequence;
    ourCell->m_pFrameList = &ourFrameList;
    ourCell->m_nFrameListSize = 1;
    ourCell->m_bCacheHeader = FALSE;
    static_cast<CResHelper<CResCell, 1000>&>(*ourFont).pRes = ourCell;

    uint64_t state = ctx.seed ^ 0x780CF0ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const char alphabet[] = "ab c\r\n\x81\xE9";

    auto checkInput = [&](const std::string& source, uint16_t lineLength, uint8_t maxStrings, int32_t divideWords,
                          int32_t checkRemainder, uint16_t suggested) {
        char inputs[160];
        std::snprintf(inputs, sizeof(inputs), "\"%s\" len %u max %u divide %d rem %d suggested %u",
            source.c_str(), lineLength, maxStrings, divideWords, checkRemainder, suggested);
        ctx.SetInputs(inputs);

        std::vector<std::string> originalLines(8);
        uint8_t originalResult = 0;
        ctx.CallOriginal([&] {
            void* sSource = reinterpret_cast<OriginalNewFn>(kOriginalNew)(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(sSource, nullptr, source.c_str());
            uint8_t* out = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(4 * 8));
            for (int i = 0; i < 8; i++) {
                reinterpret_cast<OriginalCStringFn>(kOriginalCString)(out + i * 4, nullptr, "");
            }
            originalResult = reinterpret_cast<SplitStringFn>(kSplitString)(font, sSource, lineLength, maxStrings,
                out, divideWords, TRUE, checkRemainder, suggested);
            for (int i = 0; i < originalResult && i < 8; i++) {
                originalLines[i] = ReadCStringAt(out + i * 4);
            }
        });

        CString ourLines[8];
        const BYTE ourResult = CUtil::SplitString(ourFont, CString(source.c_str()), lineLength, maxStrings, ourLines,
            divideWords, TRUE, checkRemainder, suggested);
        ctx.CountInputs(1);

        oracle::Compare(ctx, static_cast<int32_t>(originalResult), static_cast<int32_t>(ourResult));
        for (int i = 0; i < originalResult && i < 8; i++) {
            oracle::Compare(ctx, originalLines[i], std::string(static_cast<const char*>(ourLines[i])));
        }
    };

    const char* fixed[] = { "", "a", "ab", "abc", "abcdef", "ab cd", "ab\ncd", "a\r\nb", "   ", "\x81"
                                                                                                "A",
        "a\xE9"
        "b\x81",
        "abcdefghij" };
    const uint16_t lengths[] = { 0, 1, 5, 10, 15, 20, 40 };
    const uint8_t maxima[] = { 0, 1, 2, 3, 5 };
    for (const char* source : fixed) {
        for (uint16_t lineLength : lengths) {
            for (uint8_t maxStrings : maxima) {
                checkInput(source, lineLength, maxStrings, 1, 0, 0);
                checkInput(source, lineLength, maxStrings, 0, 1, 10);
            }
        }
    }
    for (long long n = 0; n < ctx.iterations; n++) {
        std::string source;
        const uint32_t length = next() % 26;
        for (uint32_t i = 0; i < length; i++) {
            source += alphabet[next() % (sizeof(alphabet) - 1)];
        }
        checkInput(source, static_cast<uint16_t>(next() % 41), static_cast<uint8_t>(next() % 6),
            static_cast<int32_t>(next() % 2), static_cast<int32_t>(next() % 2), static_cast<uint16_t>(next() % 41));
    }
}

ORACLE_CASE("util/find_one_of", FindOneOf);
ORACLE_CASE("util/split_string", CaseSplitString);
ORACLE_CASE("rules/hp_con_bonus", HpConBonus);
ORACLE_CASE("ui/ime_composition_rect", CompositionWindowRect);
ORACLE_CASE("ui/on_mouse_wheel", EngineOnMouseWheel);
ORACLE_CASE("ui/character_on_mouse_move", CharacterOnMouseMove);
ORACLE_CASE("ui/character_reset_ability", CharacterResetAbility);
ORACLE_CASE("ui/character_abilities_button_down", CharacterAbilitiesPlusMinusDown);
ORACLE_CASE("ui/character_abilities_hot_area", CharacterAbilitiesHotArea);
ORACLE_CASE("ui/character_hated_race_page", CharacterHatedRacePage);
ORACLE_CASE("ui/character_feats_scroll", CharacterFeatsScroll);
ORACLE_CASE("ui/character_info_scroll", CharacterInfoScroll);
ORACLE_CASE("ui/options_hot_area", OptionsHotArea);
