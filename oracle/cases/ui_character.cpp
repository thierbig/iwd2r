// The character screen's fixture-shaped rows, the original's against ours:
// CScreenCharacter::GetCurrentPortrait (0x5D7B80), the specialization
// button's GetSpecialization (0x5ED5A0), CScreenCharacter::
// IsDoneButtonClickable (0x5E1F50), CScreenCharacter_CheckSummonPopup
// (0x5E0FD0) and CScreenCharacter::CheckMultiPlayerViewableModifyable
// (0x5E94C0).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures (the shared CScreenCharacter block A2's rows also need):
// - A zeroed block of our class' size on our side, its members set by name;
//   a zeroed block of the exe's size on the original's, its members set at
//   the offsets the evidence names. Membership drift that the field map
//   below reconciles: our m_lPopupStack sits at +0x62A against the exe's
//   +0x632 (our CTypedPtrList is 8 bytes wider there), so the popup stack is
//   built through the list API on our side and as a hand-made CList node on
//   the original's (head at +0x632, the panel at node+8).
// - g_pBaldurChitin is a zeroed CBaldurChitin on our side and a zeroed block
//   reached through 0x8CF6DC on the original's, with m_pEngineCharacter
//   (+0x1C60) and m_pObjectGame (+0x1C54) pointing at zeroed blocks.
// - A zeroed CGameSprite block on each side (0x7800 bytes for the exe): the
//   gender byte (+0x3E4A), the embedded CDerivedStats (+0x920: level +0x46,
//   class levels +0x47, ranger is index 7) and the base stats' favored
//   enemies (+0x7F7, the same byte CAMPAIGN uses).
// - The done-button popup 13 needs a panel control 6 answering the virtual
//   GetText at vtable +0x6C: a fake control whose vtable slot 0x6C hands back
//   a CString built in the caller's return slot (ours' constructor on our
//   side, the original's CString_Construct 0x7FCC88 on its).
//
// Not cased here, and why:
// - CheckSummonPopup arm 8 (bard/sorcerer) reads the game's KNOWN-spells
//   tables and Demands SPL-backed CSpells; arm 56 reads the FEATS table (and
//   for a cleric writes feat values). Neither table is in the runner's data
//   directory, and arm 8's spell lists are the state the survey's
//   NEEDS-STATE verdict names. The sweep drives every other arm, and arm 8's
//   non-caster early return.
// - IsDoneButtonClickable's default arm asserts through CUtil::UtilAssert,
//   which suspends threads through g_pChitin engine state a case cannot set
//   up (the store_chat precedent), so the sweep stays on the mapped ids.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDerivedStats.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGamePermission.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenCharacter.h"
#include "CScreenCreateChar.h"
#include "CUIControlBase.h"
#include "CUIControlEdit.h"
#include "CUIPanel.h"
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

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
// CString::CString(LPCSTR) (0x7FCC88): this in ecx, the text at [esp+4],
// ret 4.
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kChitin = 0x8CF6D8;

constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kEngineCharacterOffset = 0x1C60;

// The exe's CScreenCharacter: past m_field_1852 (+0x1852).
constexpr size_t kOriginalScreenSize = 0x1900;
// The exe's CGameSprite block (ui_misc's 0x723EA0 recipe).
constexpr size_t kOriginalSpriteSize = 0x7800;
// The exe's CInfGame block: Orderable reads m_nTimeStop at +0x4B40, past the
// members these cases set, so the block covers them.
constexpr size_t kOriginalGameSize = 0x5200;
// The exe's CUIPanel: past m_bActive (+0xF4) and m_rDirty (+0xF8).
constexpr size_t kOriginalPanelSize = 0x110;
// A control block: past the vtable and m_ptOrigin/m_size.
constexpr size_t kOriginalControlSize = 0x40;
// A CList node: next at +0, the datum at +8.
constexpr size_t kOriginalNodeSize = 0x10;

// The exe's CScreenCharacter members these cases write.
constexpr size_t kClassOffset = 0x106;
constexpr size_t kCurrentPortraitOffset = 0x802;
constexpr size_t kSpecializationOffset = 0x846;
constexpr size_t kExtraFeatsOffset = 0x646;
constexpr size_t kExtraMageSpellsOffset = 0x7B6;
constexpr size_t kScriptIndexOffset = 0x7C2;
constexpr size_t kExtraSkillPointsOffset = 0x798;
constexpr size_t kPortraitLargeOffset = 0x806;
constexpr size_t kPortraitSmallOffset = 0x80A;
constexpr size_t kCustomSoundSetOffset = 0x812;
constexpr size_t kExtraAbilityPointsOffset = 0x1778;
constexpr size_t kSpellLevelOffset = 0x1776;
constexpr size_t kHatedRaceIndexOffset = 0x17A0;
constexpr size_t kLevelUpSkillPointsOffset = 0x2BC;
constexpr size_t kLevelUpFeatsOffset = 0x64C;
constexpr size_t kPopupStackOffset = 0x632;
constexpr size_t kTempDerivedStatsOffset = 0x85E;
constexpr size_t kBeforeLevelUpDerivedStatsOffset = 0x862;
constexpr size_t kSelectedCharacterOffset = 0x28;

// The exe's CGameSprite / CCreatureFileHeader / CDerivedStats members.
constexpr size_t kSpriteDerivedStatsOffset = 0x920;
constexpr size_t kGenderOffset = 0x3E4A;
constexpr size_t kFavoredEnemiesOffset = 0x7F7;
constexpr size_t kDerivedLevelOffset = 0x46;
constexpr size_t kDerivedClassLevelsOffset = 0x47;

// The exe's CUIPanel / CUIControlBase members.
constexpr size_t kPanelControlsOffset = 0x08;
constexpr size_t kPanelIdOffset = 0x20;
constexpr size_t kControlIdOffset = 0x0A;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

template <class T>
void Put(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

void SetOriginalPointer(uintptr_t global, const void* value)
{
    Put<uint32_t>(reinterpret_cast<uint8_t*>(global), static_cast<uint32_t>(reinterpret_cast<uintptr_t>(value)));
}

struct OurGlobalsReset {
    ~OurGlobalsReset()
    {
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
};

// The same chitin/game/engine triple on our side: our globals point at
// zeroed storage, so the engine code the cases call reads the members set by
// name rather than the running engine's.
struct OurEngine {
    uint8_t* chitin;
    uint8_t* game;
    uint8_t* screen;

    CBaldurChitin* Chitin() const { return reinterpret_cast<CBaldurChitin*>(chitin); }
    CInfGame* Game() const { return reinterpret_cast<CInfGame*>(game); }
    CScreenCharacter* Screen() const { return reinterpret_cast<CScreenCharacter*>(screen); }
};

OurEngine BuildOurEngine()
{
    OurEngine engine = {};
    engine.chitin = new uint8_t[sizeof(CBaldurChitin)]();
    engine.game = new uint8_t[sizeof(CInfGame)]();
    engine.screen = new uint8_t[sizeof(CScreenCharacter)]();
    auto* chitin = reinterpret_cast<CBaldurChitin*>(engine.chitin);
    chitin->m_pObjectGame = reinterpret_cast<CInfGame*>(engine.game);
    chitin->m_pEngineCharacter = reinterpret_cast<CScreenCharacter*>(engine.screen);
    g_pBaldurChitin = chitin;
    auto* screen = reinterpret_cast<CScreenCharacter*>(engine.screen);
    new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
    return engine;
}

struct OriginalEngine {
    uint8_t* chitin;
    uint8_t* game;
    uint8_t* screen;
};

OriginalEngine BuildOriginalEngine()
{
    OriginalEngine engine = {};
    engine.chitin = OriginalBlock(0x2000);
    engine.game = OriginalBlock(kOriginalGameSize);
    engine.screen = OriginalBlock(kOriginalScreenSize);
    Put<uint32_t>(engine.chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine.game)));
    Put<uint32_t>(engine.chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine.screen)));
    // The exe's two globals name one object; the port splits them, so both
    // receive this block (the network state lives in the chitin).
    SetOriginalPointer(kBaldurChitin, engine.chitin);
    SetOriginalPointer(kChitin, engine.chitin);
    return engine;
}

// ---------------------------------------------------------------------------
// 0x5D7B80 CScreenCharacter::GetCurrentPortrait

// CString __thiscall(CString& sret, CGameSprite* sprite), ret 8.
using GetCurrentPortraitFn = void*(__fastcall*)(void* self, void* edx, void* sret, const void* sprite);
constexpr uintptr_t kGetCurrentPortrait = 0x5D7B80;

void CheckPortrait(CaseContext& ctx, int32_t gender, int32_t portrait)
{
    ctx.SetInputs("gender " + std::to_string(gender) + ", portrait " + std::to_string(portrait));

    const OurEngine our = BuildOurEngine();
    our.Screen()->m_nCurrentPortrait = portrait;
    auto* oursSprite = new uint8_t[sizeof(CGameSprite)]();
    reinterpret_cast<CGameSprite*>(oursSprite)->m_startTypeAI.m_nGender = static_cast<BYTE>(gender);
    const CString ours = our.Screen()->GetCurrentPortrait(reinterpret_cast<CGameSprite*>(oursSprite));

    std::string originalText;
    ctx.CallOriginal([&] {
        const OriginalEngine engine = BuildOriginalEngine();
        uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
        Put<uint8_t>(engine.screen + kCurrentPortraitOffset, static_cast<uint8_t>(portrait));
        Put<uint8_t>(sprite + kGenderOffset, static_cast<uint8_t>(gender));
        uint32_t out[4] = {};
        reinterpret_cast<GetCurrentPortraitFn>(kGetCurrentPortrait)(engine.screen, nullptr, out, sprite);
        const char* text = *reinterpret_cast<const char* const*>(out);
        originalText = text != nullptr ? text : "";
    });

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalText, std::string(static_cast<const char*>(ours)));
}

// Every portrait index of both tables, and one past each count (the exe's
// table read is unchecked, so the case must not walk past what both tables
// hold); then the unknown-gender assert arm is skipped (its UtilAssert needs
// g_pChitin engine state).
void GetCurrentPortrait(CaseContext& ctx)
{
    for (const int32_t gender : { static_cast<int32_t>(CAIOBJECTTYPE_SEX_MALE), static_cast<int32_t>(CAIOBJECTTYPE_SEX_FEMALE) }) {
        const DWORD count = gender == CAIOBJECTTYPE_SEX_MALE ? CScreenCreateChar::MALE_PORTRAITS_COUNT
                                                             : CScreenCreateChar::FEMALE_PORTRAITS_COUNT;
        for (DWORD index = 0; index < count; index++) {
            CheckPortrait(ctx, gender, static_cast<int32_t>(index));
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5ED5A0 CUIControlButtonCharacterSpecializationSelection::GetSpecialization

// DWORD __thiscall(void), ret 0.
using GetSpecializationFn = uint32_t(__fastcall*)(const void* self, void* edx);
constexpr uintptr_t kGetSpecialization = 0x5ED5A0;

void CheckSpecialization(CaseContext& ctx, BYTE nClass, uint32_t nID)
{
    ctx.SetInputs("class " + std::to_string(nClass) + ", button id " + std::to_string(nID));

    const OurEngine our = BuildOurEngine();
    our.Screen()->m_nClass = nClass;
    auto* ours = reinterpret_cast<CUIControlButtonCharacterSpecializationSelection*>(
        new uint8_t[sizeof(CUIControlButtonCharacterSpecializationSelection)]());
    ours->m_nID = nID;
    const DWORD oursResult = ours->GetSpecialization();

    uint32_t originalResult = 0;
    ctx.CallOriginal([&] {
        const OriginalEngine engine = BuildOriginalEngine();
        uint8_t* control = OriginalBlock(kOriginalControlSize);
        Put<uint8_t>(engine.screen + kClassOffset, nClass);
        Put<uint32_t>(control + kControlIdOffset, nID);
        originalResult = reinterpret_cast<GetSpecializationFn>(kGetSpecialization)(control, nullptr);
    });

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, oursResult);
}

// Every class the map names plus the ones it does not, over the button ids
// the popup lays out (2..10) and the ids around them.
void Specialization(CaseContext& ctx)
{
    const BYTE classes[] = {
        0,
        CAIOBJECTTYPE_C_BARD,
        CAIOBJECTTYPE_C_CLERIC,
        4,
        5,
        CAIOBJECTTYPE_C_MONK,
        CAIOBJECTTYPE_C_PALADIN,
        CAIOBJECTTYPE_C_RANGER,
        9,
        CAIOBJECTTYPE_C_SORCERER,
        CAIOBJECTTYPE_C_WIZARD,
        12,
        0xFF,
    };
    for (const BYTE nClass : classes) {
        for (uint32_t nID = 0; nID <= 12; nID++) {
            CheckSpecialization(ctx, nClass, nID);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5E1F50 CScreenCharacter::IsDoneButtonClickable

// BOOL __thiscall(CGameSprite* sprite), ret 4.
using IsDoneClickableFn = int32_t(__fastcall*)(const void* self, void* edx, const void* sprite);
constexpr uintptr_t kIsDoneClickable = 0x5E1F50;

void* g_oursVtable[0x20];
void* g_originalVtable[0x20];

uintptr_t __fastcall NeutralStub(const void*, void*)
{
    return 0;
}

void* __fastcall OursGetText(void*, void*, void* sret)
{
    new (sret) CString("export name");
    return sret;
}

void* __fastcall OursGetBlankText(void*, void*, void* sret)
{
    new (sret) CString(" \t ");
    return sret;
}

void* __fastcall OriginalGetText(void*, void*, void* sret)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(sret, nullptr, "export name");
    return sret;
}

void* __fastcall OriginalGetBlankText(void*, void*, void* sret)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(sret, nullptr, " \t ");
    return sret;
}

void InitVtables()
{
    if (g_oursVtable[0] != 0) {
        return;
    }
    for (void*& slot : g_oursVtable) {
        slot = reinterpret_cast<void*>(&NeutralStub);
    }
    for (void*& slot : g_originalVtable) {
        slot = reinterpret_cast<void*>(&NeutralStub);
    }
    g_oursVtable[27] = reinterpret_cast<void*>(&OursGetText); // GetText at 0x6C
    g_originalVtable[27] = reinterpret_cast<void*>(&OriginalGetText);
}

// The popup arm's inputs: the screen fields each id reads, plus the popup 13
// edit's text.
struct DoneInputs {
    DWORD popup = 54;
    BYTE nClass = 0;
    DWORD nSpecialization = 0;
    int32_t nExtraAbilityPoints = 0;
    int32_t nExtraMageSpells = 0;
    int32_t nScriptIndex = 0;
    int32_t nPortraitLargeIndex = 0;
    int32_t nPortraitSmallIndex = 0;
    int32_t nCustomSoundSetIndex = 0;
    int32_t nExtraSkillPoints = 0;
    int32_t nExtraFeats = 0;
    int32_t nHatedRaceIndex = 0;
    int16_t favoredEnemy = -1;
    bool editBlank = false;
};

void CheckDone(CaseContext& ctx, const DoneInputs& in)
{
    std::string label = "popup " + std::to_string(in.popup) + ", class " + std::to_string(in.nClass);
    if (in.popup == 13) {
        label += in.editBlank ? ", a blank export name" : ", an export name";
    }
    ctx.SetInputs(label);

    InitVtables();
    const OurEngine our = BuildOurEngine();
    our.Screen()->m_nClass = in.nClass;
    our.Screen()->m_nSpecialization = in.nSpecialization;
    our.Screen()->m_nExtraAbilityPoints = in.nExtraAbilityPoints;
    our.Screen()->m_nExtraMageSpells = in.nExtraMageSpells;
    our.Screen()->m_nScriptIndex = in.nScriptIndex;
    our.Screen()->m_nPortraitLargeIndex = in.nPortraitLargeIndex;
    our.Screen()->m_nPortraitSmallIndex = in.nPortraitSmallIndex;
    our.Screen()->m_nCustomSoundSetIndex = in.nCustomSoundSetIndex;
    our.Screen()->m_nExtraSkillPoints = in.nExtraSkillPoints;
    our.Screen()->m_nExtraFeats = in.nExtraFeats;
    our.Screen()->m_nHatedRaceIndex = in.nHatedRaceIndex;

    auto* oursSprite = new uint8_t[sizeof(CGameSprite)]();
    auto* oursBase = reinterpret_cast<CGameSprite*>(oursSprite);
    oursBase->m_baseStats.m_favoredEnemies[in.nHatedRaceIndex] = static_cast<BYTE>(in.favoredEnemy);

    auto* oursPanel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
    oursPanel->m_nID = in.popup;
    new (&oursPanel->m_lControls) CTypedPtrList<CPtrList, CUIControlBase*>();
    if (in.popup == 13) {
        g_oursVtable[27] = reinterpret_cast<void*>(in.editBlank ? &OursGetBlankText : &OursGetText);
        uint8_t* oursEdit = new uint8_t[0x80]();
        *reinterpret_cast<void***>(oursEdit) = g_oursVtable;
        auto* edit = reinterpret_cast<CUIControlEdit*>(oursEdit);
        edit->m_nID = 6;
        oursPanel->m_lControls.AddTail(edit);
    }
    our.Screen()->m_lPopupStack.AddTail(oursPanel);
    const BOOL oursResult = our.Screen()->IsDoneButtonClickable(reinterpret_cast<CGameSprite*>(oursSprite));

    int32_t originalResult = 0;
    ctx.CallOriginal([&] {
        const OriginalEngine engine = BuildOriginalEngine();
        uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
        uint8_t* panel = OriginalBlock(kOriginalPanelSize);
        Put<uint8_t>(engine.screen + kClassOffset, in.nClass);
        Put<uint32_t>(engine.screen + kSpecializationOffset, in.nSpecialization);
        Put<int32_t>(engine.screen + kExtraAbilityPointsOffset, in.nExtraAbilityPoints);
        Put<int32_t>(engine.screen + kExtraMageSpellsOffset, in.nExtraMageSpells);
        Put<int32_t>(engine.screen + kScriptIndexOffset, in.nScriptIndex);
        Put<int32_t>(engine.screen + kPortraitLargeOffset, in.nPortraitLargeIndex);
        Put<int32_t>(engine.screen + kPortraitSmallOffset, in.nPortraitSmallIndex);
        Put<int32_t>(engine.screen + kCustomSoundSetOffset, in.nCustomSoundSetIndex);
        Put<int32_t>(engine.screen + kExtraSkillPointsOffset, in.nExtraSkillPoints);
        Put<int32_t>(engine.screen + kExtraFeatsOffset, in.nExtraFeats);
        Put<int32_t>(engine.screen + kHatedRaceIndexOffset, in.nHatedRaceIndex);
        Put<uint8_t>(sprite + kFavoredEnemiesOffset + in.nHatedRaceIndex, static_cast<uint8_t>(in.favoredEnemy));

        if (in.popup == 13) {
            uint8_t* edit = OriginalBlock(kOriginalControlSize);
            uint8_t* node = OriginalBlock(kOriginalNodeSize);
            *reinterpret_cast<void***>(edit) = g_originalVtable;
            if (in.editBlank) {
                g_originalVtable[27] = reinterpret_cast<void*>(&OriginalGetBlankText);
            } else {
                g_originalVtable[27] = reinterpret_cast<void*>(&OriginalGetText);
            }
            Put<uint32_t>(edit + kControlIdOffset, 6);
            Put<uint32_t>(node + 8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(edit)));
            Put<uint32_t>(panel + kPanelControlsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
        }
        Put<uint32_t>(panel + kPanelIdOffset, in.popup);

        uint8_t* node = OriginalBlock(kOriginalNodeSize);
        Put<uint32_t>(node + 8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<uint32_t>(engine.screen + kPopupStackOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));

        originalResult = reinterpret_cast<IsDoneClickableFn>(kIsDoneClickable)(engine.screen, nullptr, sprite);
    });

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
}

// The ids the switch maps, each with the field values on both sides of its
// predicate; the ids in the dismiss group; the class arms of the
// specialization popup; and the export-name arm blank and not.
void DoneButtonClickable(CaseContext& ctx)
{
    const DWORD dismissIds[] = { 4, 12, 17, 18, 51, 52, 53, 57 };
    for (const DWORD popup : dismissIds) {
        DoneInputs in;
        in.popup = popup;
        CheckDone(ctx, in);
    }

    for (const DWORD spec : { 0u, 0x400u, 0x800u }) {
        for (const BYTE nClass : { static_cast<BYTE>(0), static_cast<BYTE>(CAIOBJECTTYPE_C_WIZARD),
                 static_cast<BYTE>(CAIOBJECTTYPE_C_PALADIN), static_cast<BYTE>(CAIOBJECTTYPE_C_MONK),
                 static_cast<BYTE>(CAIOBJECTTYPE_C_CLERIC) }) {
            DoneInputs in;
            in.popup = 6;
            in.nClass = nClass;
            in.nSpecialization = spec;
            CheckDone(ctx, in);
        }
    }

    for (const int32_t points : { -1, 0, 1 }) {
        DoneInputs in;
        in.popup = 7;
        in.nExtraAbilityPoints = points;
        CheckDone(ctx, in);
    }

    for (const int32_t spells : { -1, 0, 2 }) {
        DoneInputs in;
        in.popup = 8;
        in.nExtraMageSpells = spells;
        CheckDone(ctx, in);
    }

    for (const int32_t index : { -2, -1, 0, 5 }) {
        DoneInputs in;
        in.popup = 11;
        in.nScriptIndex = index;
        CheckDone(ctx, in);
    }

    for (const bool blank : { false, true }) {
        DoneInputs in;
        in.popup = 13;
        in.editBlank = blank;
        CheckDone(ctx, in);
    }

    for (const int16_t favored : { static_cast<int16_t>(-1), static_cast<int16_t>(0), static_cast<int16_t>(5) }) {
        for (const int32_t index : { 0, 3 }) {
            DoneInputs in;
            in.popup = 16;
            in.nHatedRaceIndex = index;
            in.favoredEnemy = favored;
            CheckDone(ctx, in);
        }
    }

    for (const int32_t small : { -1, 0 }) {
        for (const int32_t large : { -1, 0 }) {
            DoneInputs in;
            in.popup = 19;
            in.nPortraitSmallIndex = small;
            in.nPortraitLargeIndex = large;
            CheckDone(ctx, in);
        }
    }

    for (const int32_t soundSet : { -1, 0 }) {
        DoneInputs in;
        in.popup = 20;
        in.nCustomSoundSetIndex = soundSet;
        CheckDone(ctx, in);
    }

    for (const BYTE nClass : { static_cast<BYTE>(0), static_cast<BYTE>(CAIOBJECTTYPE_C_CLERIC) }) {
        DoneInputs in;
        in.popup = 54;
        in.nClass = nClass;
        CheckDone(ctx, in);
    }

    for (const int32_t points : { -1, 0, 1, 2, 3 }) {
        DoneInputs in;
        in.popup = 55;
        in.nExtraSkillPoints = points;
        CheckDone(ctx, in);
    }

    for (const int32_t feats : { -1, 0, 1 }) {
        DoneInputs in;
        in.popup = 56;
        in.nExtraFeats = feats;
        CheckDone(ctx, in);
    }
}

// ---------------------------------------------------------------------------
// 0x5E0FD0 CScreenCharacter_CheckSummonPopup

// BOOL __thiscall(DWORD popupId, CGameSprite* sprite), ret 8.
using CheckSummonPopupFn = int32_t(__fastcall*)(const void* self, void* edx, uint32_t popupId, const void* sprite);
constexpr uintptr_t kCheckSummonPopup = 0x5E0FD0;

struct SummonInputs {
    DWORD popup = 54;
    BYTE nClass = 0;
    int32_t spriteLevel = 0;
    int32_t tempLevel = 0;
    int32_t beforeLevelUpClassLevel = 0;
    int32_t spriteClassLevel = 0;
    int32_t skillPoints = 0;
    int32_t extraFeats = 0;
    int hatedSlots = 0;
    BYTE hatedRaces[6] = {};
};

void CheckSummon(CaseContext& ctx, const SummonInputs& in)
{
    std::string label = "popup " + std::to_string(in.popup) + ", class " + std::to_string(in.nClass)
        + ", sprite level " + std::to_string(in.spriteLevel) + ", temp level " + std::to_string(in.tempLevel);
    if (in.popup == 6) {
        label += ", class level before the level-up " + std::to_string(in.beforeLevelUpClassLevel);
    } else if (in.popup == 16) {
        label += ", ranger level " + std::to_string(in.spriteClassLevel);
        label += ", " + std::to_string(in.hatedSlots) + " hated races filled";
    }
    ctx.SetInputs(label);

    const OurEngine our = BuildOurEngine();
    our.Screen()->m_nClass = in.nClass;
    our.Screen()->m_nLevelUpSkillPoints = in.skillPoints;
    our.Screen()->m_nLevelUpFeats = in.extraFeats;
    our.Screen()->m_nSpellLevel = 0;

    auto* tempDerived = reinterpret_cast<CDerivedStats*>(new uint8_t[sizeof(CDerivedStats)]());
    tempDerived->m_nLevel = static_cast<BYTE>(in.tempLevel);
    our.Screen()->m_pTempDerivedStats = tempDerived;

    auto* beforeDerived = reinterpret_cast<CDerivedStats*>(new uint8_t[sizeof(CDerivedStats)]());
    beforeDerived->m_nLevel = static_cast<BYTE>(in.beforeLevelUpClassLevel);
    if (in.nClass >= 1 && in.nClass <= CAIOBJECT_CLASS_MAX) {
        beforeDerived->m_nClassLevels[in.nClass - 1] = static_cast<BYTE>(in.beforeLevelUpClassLevel);
    }
    our.Screen()->m_pBeforeLevelUpDerivedStats = beforeDerived;

    auto* oursSprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
    oursSprite->m_derivedStats.m_nLevel = static_cast<BYTE>(in.spriteLevel);
    oursSprite->m_derivedStats.m_rangerLevel = static_cast<BYTE>(in.spriteClassLevel);
    for (int i = 0; i < 6; i++) {
        oursSprite->m_baseStats.m_favoredEnemies[i] = in.hatedRaces[i];
    }
    const BOOL oursResult = our.Screen()->CheckSummonPopup(in.popup, oursSprite);

    int32_t originalResult = 0;
    ctx.CallOriginal([&] {
        const OriginalEngine engine = BuildOriginalEngine();
        uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
        uint8_t* tempDerived = OriginalBlock(0x100);
        uint8_t* beforeDerived = OriginalBlock(0x100);

        Put<uint8_t>(engine.screen + kClassOffset, in.nClass);
        Put<int32_t>(engine.screen + kLevelUpSkillPointsOffset, in.skillPoints);
        Put<int32_t>(engine.screen + kLevelUpFeatsOffset, in.extraFeats);
        Put<uint8_t>(engine.screen + kSpellLevelOffset, 0);
        Put<uint32_t>(engine.screen + kTempDerivedStatsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempDerived)));
        Put<uint32_t>(engine.screen + kBeforeLevelUpDerivedStatsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(beforeDerived)));
        Put<uint8_t>(tempDerived + kDerivedLevelOffset, static_cast<uint8_t>(in.tempLevel));
        if (in.nClass >= 1 && in.nClass <= CAIOBJECT_CLASS_MAX) {
            Put<uint8_t>(beforeDerived + kDerivedClassLevelsOffset + (in.nClass - 1),
                static_cast<uint8_t>(in.beforeLevelUpClassLevel));
        }

        Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + kDerivedLevelOffset, static_cast<uint8_t>(in.spriteLevel));
        Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + kDerivedClassLevelsOffset + 7,
            static_cast<uint8_t>(in.spriteClassLevel)); // CAIOBJECTTYPE_C_RANGER - 1
        for (int i = 0; i < 6; i++) {
            Put<uint8_t>(sprite + kFavoredEnemiesOffset + i, in.hatedRaces[i]);
        }

        originalResult = reinterpret_cast<CheckSummonPopupFn>(kCheckSummonPopup)(engine.screen, nullptr, in.popup, sprite);
    });

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, static_cast<int32_t>(oursResult));
}

// The class arm 6 over every class and the before-level-up class level 0 and
// above; arm 7 over sprite/temp levels either side of the four-level step;
// arm 16 as ranger and not, with the favored-enemy slots 0..6; 54, 55 and the
// ids outside the switch. Arm 8 is only driven through its non-bard,
// non-sorcerer early return; arms 8's spell walk and 56 are not cased (the
// file header says why).
void SummonPopup(CaseContext& ctx)
{
    const BYTE classes[] = {
        0,
        1,
        CAIOBJECTTYPE_C_BARD,
        CAIOBJECTTYPE_C_CLERIC,
        4,
        5,
        CAIOBJECTTYPE_C_MONK,
        CAIOBJECTTYPE_C_PALADIN,
        CAIOBJECTTYPE_C_RANGER,
        9,
        CAIOBJECTTYPE_C_SORCERER,
        CAIOBJECTTYPE_C_WIZARD,
        0xFF,
    };
    // Arm 6 calls GetClassLevel with the screen's class, which asserts outside
    // 1..CAIOBJECT_CLASS_MAX on both sides, so that arm sweeps the valid
    // classes only.
    for (BYTE nClass = 1; nClass <= CAIOBJECT_CLASS_MAX; nClass++) {
        for (const int32_t classLevel : { 0, 1, 5 }) {
            SummonInputs in;
            in.popup = 6;
            in.nClass = nClass;
            in.beforeLevelUpClassLevel = classLevel;
            CheckSummon(ctx, in);
        }
    }

    for (const int32_t spriteLevel : { 0, 3, 4, 5, 8, 9, 12, 20 }) {
        for (const int32_t tempLevel : { 0, 4, 8 }) {
            SummonInputs in;
            in.popup = 7;
            in.spriteLevel = spriteLevel;
            in.tempLevel = tempLevel;
            CheckSummon(ctx, in);
        }
    }

    for (const BYTE nClass : { static_cast<BYTE>(CAIOBJECTTYPE_C_RANGER), static_cast<BYTE>(CAIOBJECTTYPE_C_CLERIC) }) {
        for (const int32_t rangerLevel : { 0, 4, 5, 9, 10, 12 }) {
            for (const int slots : { 0, 1, 3, 5, 6 }) {
                SummonInputs in;
                in.popup = 16;
                in.nClass = nClass;
                in.spriteClassLevel = rangerLevel;
                in.hatedSlots = slots;
                for (int i = 0; i < 6; i++) {
                    in.hatedRaces[i] = i < slots ? static_cast<BYTE>(i) : static_cast<BYTE>(0xFF);
                }
                CheckSummon(ctx, in);
            }
        }
    }

    {
        SummonInputs in;
        in.popup = 54;
        CheckSummon(ctx, in);
    }

    for (const int32_t points : { -1, 0, 1, 3 }) {
        SummonInputs in;
        in.popup = 55;
        in.skillPoints = points;
        CheckSummon(ctx, in);
    }

    for (const BYTE nClass : classes) {
        if (nClass == CAIOBJECTTYPE_C_BARD || nClass == CAIOBJECTTYPE_C_SORCERER) {
            continue; // arm 8's KNOWN-spells walk needs the game's tables
        }
        SummonInputs in;
        in.popup = 8;
        in.nClass = nClass;
        CheckSummon(ctx, in);
    }

    for (const DWORD popup : { 0u, 1u, 5u, 9u, 17u, 53u, 57u, 99u }) {
        SummonInputs in;
        in.popup = popup;
        CheckSummon(ctx, in);
    }
}

// ---------------------------------------------------------------------------
// 0x5E94C0 CScreenCharacter::CheckMultiPlayerViewableModifyable

// void __thiscall(void), ret 0.
using CheckViewableFn = void(__fastcall*)(const void* self, void* edx);
constexpr uintptr_t kCheckViewable = 0x5E94C0;

// The exe's CInfGame members the body reads: m_characterPortraits (+0x382E),
// m_nCharacters (+0x3846), the single-player permission array (+0x1BAA:
// CHAR_RECORDS at +3, LEADER at +6) and the object array (+0x372C).
constexpr size_t kCharacterPortraitsOffset = 0x382E;
constexpr size_t kNumCharactersOffset = 0x3846;
constexpr size_t kPermissionsOffset = 0x1BAA;
constexpr size_t kObjectArrayOffset = 0x372C;
constexpr size_t kArrayPointerOffset = 0x20;
constexpr size_t kArraySizeOffset = 0x24;
constexpr size_t kArrayMaxIndexOffset = 0x28;
constexpr size_t kArrayNextIdOffset = 0x2A;
constexpr size_t kObjectArrayEntrySize = 0x0C;
// The exe's CGameObject / CGameSprite / CChitin members.
constexpr size_t kRemotePlayerIdOffset = 0x62;
constexpr size_t kViewableOffset = 0x7FA;
constexpr size_t kModifyableOffset = 0x7FE;
constexpr size_t kNetworkProviderOffset = 0x96E;
constexpr size_t kNetworkSessionOpenOffset = 0x1032;
constexpr size_t kNetworkHostingOffset = 0x1033;
constexpr size_t kNetworkLocalPlayerOffset = 0x104C;

constexpr LONG kCharacterId = 1;

struct ViewableInputs {
    int32_t provider = 0; // 0 is CNetwork::SERV_PROV_NULL
    uint32_t localPlayer = 0;
    uint32_t remotePlayer = 0;
    bool sessionOpen = false;
    bool hosting = false;
    bool leaderPermission = false;
    bool charRecordsPermission = false;
    uint32_t generalState = 0;
};

void CheckViewable(CaseContext& ctx, const ViewableInputs& in)
{
    ctx.SetInputs(std::string("provider ") + std::to_string(in.provider) + ", local player "
        + std::to_string(in.localPlayer) + ", remote player " + std::to_string(in.remotePlayer)
        + (in.sessionOpen ? ", session open" : ", no session")
        + (in.hosting ? ", hosting" : ", not hosting")
        + (in.leaderPermission ? ", LEADER allowed" : ", LEADER denied")
        + (in.charRecordsPermission ? ", CHAR_RECORDS allowed" : ", CHAR_RECORDS denied")
        + (in.generalState != 0 ? ", dead" : ", alive"));

    const OurEngine our = BuildOurEngine();
    auto* chitin = our.Chitin();
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    chitin->cNetwork.m_nServiceProvider = in.provider;
    chitin->cNetwork.m_idLocalPlayer = static_cast<PLAYER_ID>(in.localPlayer);
    chitin->cNetwork.m_bConnectionEstablished = in.sessionOpen ? TRUE : FALSE;
    chitin->cNetwork.m_bIsHost = in.hosting ? TRUE : FALSE;

    auto* game = our.Game();
    game->m_nCharacters = 1;
    game->m_characterPortraits[0] = kCharacterId;
    game->m_singlePlayerPermissions.SetSinglePermission(CGamePermission::LEADER, in.leaderPermission ? TRUE : FALSE);
    game->m_singlePlayerPermissions.SetSinglePermission(CGamePermission::CHAR_RECORDS, in.charRecordsPermission ? TRUE : FALSE);

    auto* oursEntries = new CGameObjectArrayEntry[1];
    std::memset(oursEntries, 0, sizeof(CGameObjectArrayEntry));
    oursEntries[0].m_objectId = static_cast<SHORT>(kCharacterId);
    oursEntries[0].m_objectPtr = reinterpret_cast<CGameObject*>(new uint8_t[sizeof(CGameSprite)]());
    game->m_cObjectArray.m_pArray = oursEntries;
    game->m_cObjectArray.m_nArraySize = 1;
    game->m_cObjectArray.m_nMaxArrayIndex = 0;
    game->m_cObjectArray.m_nNextObjectId = static_cast<SHORT>(kCharacterId + 1);
    auto* oursSprite = reinterpret_cast<CGameSprite*>(oursEntries[0].m_objectPtr);
    oursSprite->m_remotePlayerID = in.remotePlayer;
    oursSprite->m_derivedStats.m_generalState = in.generalState;
    our.Screen()->m_nSelectedCharacter = 0;

    our.Screen()->CheckMultiPlayerViewableModifyable();
    const BOOL oursViewable = our.Screen()->m_bMultiPlayerViewable;
    const BOOL oursModifyable = our.Screen()->m_bMultiPlayerModifyable;

    int32_t originalViewable = 0;
    int32_t originalModifyable = 0;
    ctx.CallOriginal([&] {
        const OriginalEngine engine = BuildOriginalEngine();
        uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
        uint8_t* entries = OriginalBlock(kObjectArrayEntrySize);

        Put<int32_t>(engine.chitin + kNetworkProviderOffset, in.provider);
        Put<uint32_t>(engine.chitin + kNetworkLocalPlayerOffset, in.localPlayer);
        Put<uint8_t>(engine.chitin + kNetworkSessionOpenOffset, in.sessionOpen ? 1 : 0);
        Put<uint8_t>(engine.chitin + kNetworkHostingOffset, in.hosting ? 1 : 0);

        Put<int16_t>(engine.game + kNumCharactersOffset, 1);
        Put<int32_t>(engine.game + kCharacterPortraitsOffset, kCharacterId);
        Put<uint8_t>(engine.game + kPermissionsOffset + CGamePermission::CHAR_RECORDS,
            in.charRecordsPermission ? 1 : 0);
        Put<uint8_t>(engine.game + kPermissionsOffset + CGamePermission::LEADER,
            in.leaderPermission ? 1 : 0);

        Put<int16_t>(entries + 0x06, static_cast<int16_t>(kCharacterId));
        Put<uint32_t>(entries + 0x08, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sprite)));
        uint8_t* array = engine.game + kObjectArrayOffset;
        Put<uint32_t>(array + kArrayPointerOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(entries)));
        Put<uint16_t>(array + kArraySizeOffset, 1); // m_nArraySize is a SHORT
        Put<int16_t>(array + kArrayMaxIndexOffset, 0);
        Put<int16_t>(array + kArrayNextIdOffset, static_cast<int16_t>(kCharacterId + 1));

        Put<uint32_t>(sprite + kRemotePlayerIdOffset, in.remotePlayer);
        Put<uint32_t>(sprite + kSpriteDerivedStatsOffset, in.generalState);
        Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);

        reinterpret_cast<CheckViewableFn>(kCheckViewable)(engine.screen, nullptr);
        originalViewable = static_cast<int32_t>(*reinterpret_cast<uint32_t*>(engine.screen + kViewableOffset));
        originalModifyable = static_cast<int32_t>(*reinterpret_cast<uint32_t*>(engine.screen + kModifyableOffset));
    });

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalViewable, static_cast<int32_t>(oursViewable));
    oracle::Compare(ctx, originalModifyable, static_cast<int32_t>(oursModifyable));
}

// The provider gate (null, matching and not-matching player ids) against the
// session/permission fallback, and the dead sprite that stays viewable but
// loses only modifiable.
void Viewable(CaseContext& ctx)
{
    for (const int32_t provider : { 0, 1 }) {
        for (const uint32_t local : { 0u, 7u }) {
            for (const uint32_t remote : { 0u, 7u }) {
                for (const bool dead : { false, true }) {
                    ViewableInputs in;
                    in.provider = provider;
                    in.localPlayer = local;
                    in.remotePlayer = remote;
                    in.generalState = dead ? STATE_DEAD : 0;
                    CheckViewable(ctx, in);
                }
            }
        }
    }

    for (const bool open : { false, true }) {
        for (const bool hosting : { false, true }) {
            for (const bool leader : { false, true }) {
                for (const bool records : { false, true }) {
                    ViewableInputs in;
                    in.provider = 1;
                    in.localPlayer = 7;
                    in.remotePlayer = 9; // not ours: viewable falls to the session
                    in.sessionOpen = open;
                    in.hosting = hosting;
                    in.leaderPermission = leader;
                    in.charRecordsPermission = records;
                    CheckViewable(ctx, in);
                }
            }
        }
    }
}
} // namespace

ORACLE_CASE("ui_character/get_current_portrait", GetCurrentPortrait);
ORACLE_CASE("ui_character/get_specialization", Specialization);
ORACLE_CASE("ui_character/is_done_button_clickable", DoneButtonClickable);
ORACLE_CASE("ui_character/check_summon_popup", SummonPopup);
ORACLE_CASE("ui_character/check_multi_player_viewable", Viewable);
