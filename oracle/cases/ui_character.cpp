// The character screen's fixture-shaped rows, the original's against ours:
// CScreenCharacter::GetCurrentPortrait (0x5D7B80), the specialization
// button's GetSpecialization (0x5ED5A0), CScreenCharacter::
// IsDoneButtonClickable (0x5E1F50), CScreenCharacter_CheckSummonPopup
// (0x5E0FD0), CScreenCharacter::CheckMultiPlayerViewableModifyable
// (0x5E94C0), CScreenCharacter::CScreenCharacter (0x5D5220),
// CScreenCharacter_OnKeyDown (0x5D72D0), CScreenCharacter::EnableMainPanel
// (0x5DBB20), CScreenCharacter::UpdatePopupPanel (0x5E0B20),
// CUIControlButtonCharacterAbilitiesPlusMinus::AdjustValue (0x5EDD50),
// CUIControlButtonCharacterFeatsPlusMinus::AdjustValue (0x5F6FD0) and (the
// batch's missed sibling) CUIControlButtonCharacterSkillsPlusMinus::
// AdjustValue (0x5F8610). The remaining batches' rows are registered
// ORACLE_CASE_PENDING at the bottom with their measured walls.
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
// - The control rows share a fake object-array entry with m_cs initialized
//   (ours constructs CCriticalSection; the original gets the exe's
//   CCriticalSection vtable 0x848218 and InitializeOriginalCriticalSection),
//   synthesized C2DArray tables laid into the original's layout by hand and
//   parsed by ours through LoadText, and panel 9 as the top popup so
//   UpdatePopupPanel's no-op arm lets AdjustValue return after its writes.
// - The constructor runs on poisoned storage with cVideo.m_pVidModes[0]
//   pre-set to a non-null fake mode and pActiveEngine NULL, so
//   CWarp::SetVideoMode(0) stores the mode and returns without consulting the
//   video layer; the ctor's writes are compared field by field.
// - OnKeyDown fills a fake screen vtable (SelectEngine +0x2C, GetManager
//   +0xCC, OnPortraitLClick +0xE0, OnRestButtonClick +0xF0), a fake manager
//   panel 18 with controls 1/2 and a fake focused control, then compares the
//   recorded call sequence.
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
#include "C2DArray.h"
#include "CAIScript.h"
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDerivedStats.h"
#include "CDimm.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGamePermission.h"
#include "CGameSprite.h"
#include "CIcon.h"
#include "CInfGame.h"
#include "CMessage.h"
#include "CMultiplayerSettings.h"
#include "CRuleTables.h"
#include "CScreenCharacter.h"
#include "CScreenCreateChar.h"
#include "CScreenWorld.h"
#include "CSpell.h"
#include "CUIControlBase.h"
#include "CUIControlButton.h"
#include "CUIControlFactory.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidCell.h"
#include "CVidMode.h"
#include "CWarp.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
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
// ---------------------------------------------------------------------------
// Shared UI fixture helpers for the control/screen rows below.

constexpr size_t kListObjectHead = 0x4;
constexpr size_t kListObjectCount = 0xC;
constexpr size_t kNodeDataOffset = 0x8;
constexpr size_t kListNodeBlock = 0xC;
constexpr size_t kCharPanelActive = 0xF4;
constexpr size_t kCharPanelEnabled = 0x10E;
constexpr size_t kCharPanelBlock = 0x130;
constexpr size_t kCharControlBlockSize = 0x40;
constexpr size_t kManagerBlock = 0x200;
constexpr size_t kManagerPanels = 0xAE;

void PutListObject(uint8_t* list, const uint8_t* const* elements, size_t count)
{
    uint8_t* previous = nullptr;
    uint8_t* head = nullptr;
    for (size_t i = 0; i < count; i++) {
        uint8_t* node = new uint8_t[kListNodeBlock]();
        Put<uint32_t>(node + kNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(elements[i])));
        if (previous != nullptr) {
            Put<uint32_t>(previous, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
        } else {
            head = node;
        }
        previous = node;
    }
    Put<uint32_t>(list + kListObjectHead, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(head)));
    Put<uint32_t>(list + kListObjectHead + 4, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(previous)));
    Put<uint32_t>(list + kListObjectCount, static_cast<uint32_t>(count));
}

uint8_t* MakePanelBlock(uint32_t id)
{
    uint8_t* panel = new uint8_t[kCharPanelBlock]();
    Put<uint32_t>(panel + kPanelIdOffset, id);
    return panel;
}

uint8_t* MakeControlBlock(uint32_t id, void** vtable)
{
    uint8_t* control = new uint8_t[kCharControlBlockSize]();
    Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(vtable)));
    Put<uint32_t>(control + kControlIdOffset, id);
    return control;
}

// ---------------------------------------------------------------------------
// 0x5DBB20 CScreenCharacter::EnableMainPanel

// The screen's trailing virtuals (+0xF8 CheckEnablePortaits, +0xFC
// CheckEnableLeftPanel) go to recording stubs on both sides.
constexpr size_t kCharVtableBytes = 0x140;
void* g_charVtable[kCharVtableBytes / 4];

uint32_t g_enablePortraitsCalls;
uint32_t g_enablePortraitsArg;
uint32_t g_enableLeftCalls;

void __fastcall EnableRecordPortraits(void*, void*, uint32_t panelId)
{
    g_enablePortraitsCalls++;
    g_enablePortraitsArg = panelId;
}

void __fastcall EnableRecordLeft(void*, void*)
{
    g_enableLeftCalls++;
}

void* __fastcall CharNoopStub(void*, void*)
{
    return nullptr;
}

void** CharVtable()
{
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : g_charVtable) {
            slot = reinterpret_cast<void*>(&CharNoopStub);
        }
        g_charVtable[0xF8 / 4] = reinterpret_cast<void*>(&EnableRecordPortraits);
        g_charVtable[0xFC / 4] = reinterpret_cast<void*>(&EnableRecordLeft);
        initialized = true;
    }
    return g_charVtable;
}

struct EnableResult {
    uint32_t mainEnabled;
    uint32_t mainActive;
    uint32_t leftEnabled;
    uint32_t rightEnabled;
    uint32_t portraitsCalls;
    uint32_t portraitsArg;
    uint32_t leftPanelCalls;
};

EnableResult RunOriginalEnable(BOOL enable, bool ourPanelsEnabled)
{
    uint8_t* chitin = OriginalBlock(0x2000);
    uint8_t* game = OriginalBlock(kOriginalGameSize);
    uint8_t* screen = OriginalBlock(kOriginalScreenSize);
    uint8_t* mainPanel = MakePanelBlock(2);
    uint8_t* leftPanel = MakePanelBlock(0);
    uint8_t* rightPanel = MakePanelBlock(1);
    if (ourPanelsEnabled) {
        Put<uint32_t>(mainPanel + kCharPanelEnabled, 1);
        Put<uint32_t>(leftPanel + kCharPanelEnabled, 1);
        Put<uint32_t>(rightPanel + kCharPanelEnabled, 1);
    }
    const uint8_t* panels[] = { mainPanel, leftPanel, rightPanel };
    PutListObject(screen + 0x30 + kManagerPanels, panels, 3);
    Put<uint32_t>(screen + 0x30 + 0x4, 1);
    Put<uint32_t>(screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(CharVtable())));
    Put<uint32_t>(chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint32_t>(chitin + 0x4A28, 0);
    SetOriginalPointer(kBaldurChitin, chitin);
    SetOriginalPointer(kChitin, chitin);
    g_enablePortraitsCalls = 0;
    g_enablePortraitsArg = 0;
    g_enableLeftCalls = 0;
    reinterpret_cast<void(__fastcall*)(void*, void*, BOOL)>(0x5DBB20)(screen, nullptr, enable);
    EnableResult out = {};
    std::memcpy(&out.mainEnabled, mainPanel + kCharPanelEnabled, 4);
    std::memcpy(&out.mainActive, mainPanel + kCharPanelActive, 4);
    std::memcpy(&out.leftEnabled, leftPanel + kCharPanelEnabled, 4);
    std::memcpy(&out.rightEnabled, rightPanel + kCharPanelEnabled, 4);
    out.portraitsCalls = g_enablePortraitsCalls;
    out.portraitsArg = g_enablePortraitsArg;
    out.leftPanelCalls = g_enableLeftCalls;
    return out;
}

EnableResult RunOursEnable(BOOL enable, bool ourPanelsEnabled)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* screen = reinterpret_cast<CScreenCharacter*>(new uint8_t[sizeof(CScreenCharacter)]());
    uint8_t* mainPanel = MakePanelBlock(2);
    uint8_t* leftPanel = MakePanelBlock(0);
    uint8_t* rightPanel = MakePanelBlock(1);
    if (ourPanelsEnabled) {
        Put<uint32_t>(mainPanel + kCharPanelEnabled, 1);
        Put<uint32_t>(leftPanel + kCharPanelEnabled, 1);
        Put<uint32_t>(rightPanel + kCharPanelEnabled, 1);
    }
    const uint8_t* panels[] = { mainPanel, leftPanel, rightPanel };
    PutListObject(reinterpret_cast<uint8_t*>(&screen->m_cUIManager) + kManagerPanels, panels, 3);
    screen->m_cUIManager.m_bInitialized = TRUE;
    Put<uint32_t>(reinterpret_cast<uint8_t*>(screen), static_cast<uint32_t>(reinterpret_cast<uintptr_t>(CharVtable())));
    chitin->m_pObjectGame = game;
    chitin->field_4A28 = 0;
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    g_enablePortraitsCalls = 0;
    g_enablePortraitsArg = 0;
    g_enableLeftCalls = 0;
    screen->EnableMainPanel(enable);
    EnableResult out = {};
    std::memcpy(&out.mainEnabled, mainPanel + kCharPanelEnabled, 4);
    std::memcpy(&out.mainActive, mainPanel + kCharPanelActive, 4);
    std::memcpy(&out.leftEnabled, leftPanel + kCharPanelEnabled, 4);
    std::memcpy(&out.rightEnabled, rightPanel + kCharPanelEnabled, 4);
    out.portraitsCalls = g_enablePortraitsCalls;
    out.portraitsArg = g_enablePortraitsArg;
    out.leftPanelCalls = g_enableLeftCalls;
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    return out;
}

void EnableMainPanelCase(CaseContext& ctx)
{
    // The disable arm with the three main panels already disabled (the exe's
    // SetEnabled leaves them alone) is the fixture-safe half: the enable arm
    // reaches PlayGUISound, and a panel transition reaches InvalidateRect's
    // MFC critical section, neither of which a zeroed fixture carries.
    ctx.SetInputs("disable, panels disabled");
    EnableResult original = {};
    ctx.CallOriginal([&] { original = RunOriginalEnable(FALSE, false); });
    const EnableResult ours = RunOursEnable(FALSE, false);
    ctx.CountInputs(1);
    oracle::Compare(ctx, original.mainEnabled, ours.mainEnabled);
    oracle::Compare(ctx, original.mainActive, ours.mainActive);
    oracle::Compare(ctx, original.leftEnabled, ours.leftEnabled);
    oracle::Compare(ctx, original.rightEnabled, ours.rightEnabled);
    oracle::Compare(ctx, original.portraitsCalls, ours.portraitsCalls);
    oracle::Compare(ctx, original.portraitsArg, ours.portraitsArg);
    oracle::Compare(ctx, original.leftPanelCalls, ours.leftPanelCalls);
}

// ---------------------------------------------------------------------------
// 0x5D72D0 CScreenCharacter::OnKeyDown

constexpr size_t kCharKeyFlagsOffset = 0x5D0;
constexpr size_t kCharCtrlKeyOffset = 0x7B4;
constexpr size_t kChitinActiveEngine = 0x3C4;
constexpr size_t kChitinInventory = 0x1C68;
constexpr size_t kCharWorld = 0x1C88;
constexpr size_t kGameKeymapOffset = 0x4514;
constexpr size_t kGameKeymapFlagsOffset = 0x4688;
constexpr size_t kWarpVidMode = 0x4;
constexpr size_t kControlPanelVtableClick = 0x68;
constexpr size_t kControlBaseVtableKeyDown = 0x2C;

enum KeyCall {
    kKeySelectEngine = 1,
    kKeyPortraitClick = 2,
    kKeyRestClick = 3,
    kKeyControlClick = 4,
    kKeyControlKey = 5,
    kKeyPrintScreen = 6,
    kKeyUnexpected = 99,
};

struct KeyRecord {
    uint32_t tag;
    uint32_t a;
    uint32_t b;
    bool operator==(const KeyRecord& o) const { return tag == o.tag && a == o.a && b == o.b; }
};

struct KeyLog {
    KeyRecord items[32];
    int count = 0;
};

KeyLog g_keyLog;
uint8_t* g_keyWorld;
uint8_t* g_keyManager;

void KeyAdd(uint32_t tag, uint32_t a = 0, uint32_t b = 0)
{
    if (g_keyLog.count < 32) {
        g_keyLog.items[g_keyLog.count] = KeyRecord { tag, a, b };
    }
    g_keyLog.count++;
}

void __fastcall KeyRecordSelectEngine(void* self, void* edx, void* warp)
{
    (void)self;
    (void)edx;
    KeyAdd(kKeySelectEngine, warp == g_keyWorld ? 1u : 0u, 0);
}

void* __fastcall KeyGetManager(void*, void*)
{
    return g_keyManager;
}

void __fastcall KeyRecordPortrait(void*, void*, uint32_t nPortrait)
{
    KeyAdd(kKeyPortraitClick, nPortrait, 0);
}

void __fastcall KeyRecordRest(void*, void*)
{
    KeyAdd(kKeyRestClick, 0, 0);
}

void __fastcall KeyRecordControlClick(void* self, void* edx, int32_t x, int32_t y)
{
    (void)edx;
    uint32_t id = 0;
    std::memcpy(&id, reinterpret_cast<uint8_t*>(self) + kControlIdOffset, 4);
    KeyAdd(kKeyControlClick, id, static_cast<uint32_t>(x) | (static_cast<uint32_t>(y) << 16));
}

void __fastcall KeyRecordControlKey(void* self, void* edx, int32_t key)
{
    (void)edx;
    uint32_t id = 0;
    std::memcpy(&id, reinterpret_cast<uint8_t*>(self) + kControlIdOffset, 4);
    KeyAdd(kKeyControlKey, id, static_cast<uint32_t>(key) & 0xFFFFu);
}

void __fastcall KeyRecordPrintScreen(void*, void*)
{
    KeyAdd(kKeyPrintScreen, 0, 0);
}

void* __fastcall KeyTrap(void*, void*)
{
    KeyAdd(kKeyUnexpected, 0, 0);
    return nullptr;
}

void** KeyScreenVtable()
{
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : g_charVtable) {
            slot = reinterpret_cast<void*>(&KeyTrap);
        }
        g_charVtable[0x2C / 4] = reinterpret_cast<void*>(&KeyRecordSelectEngine);
        g_charVtable[0xCC / 4] = reinterpret_cast<void*>(&KeyGetManager);
        g_charVtable[0xE0 / 4] = reinterpret_cast<void*>(&KeyRecordPortrait);
        g_charVtable[0xF0 / 4] = reinterpret_cast<void*>(&KeyRecordRest);
        initialized = true;
    }
    return g_charVtable;
}

void** KeyControlVtable()
{
    static bool initialized = false;
    static void* slots[kCharVtableBytes / 4];
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&KeyTrap);
        }
        slots[kControlBaseVtableKeyDown / 4] = reinterpret_cast<void*>(&KeyRecordControlKey);
        slots[kControlPanelVtableClick / 4] = reinterpret_cast<void*>(&KeyRecordControlClick);
        initialized = true;
    }
    return slots;
}

void** KeyVidVtable()
{
    static bool initialized = false;
    static void* slots[0x120 / 4];
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&KeyTrap);
        }
        slots[0xEC / 4] = reinterpret_cast<void*>(&KeyRecordPrintScreen);
        initialized = true;
    }
    return slots;
}

struct KeyInput {
    std::string name;
    std::vector<uint8_t> keys;
    uint32_t popupId = 0; // 0: no popup
    uint8_t ctrlKeyDown = 0;
    int keymapIndex = -1;
    uint8_t keymapKey = 0;
    uint8_t keymapFlag = 0;
    int focusedId = -1;
    bool snapshot = false;
};

KeyLog RunOriginalKey(const KeyInput& in)
{
    uint8_t* chitin = OriginalBlock(0x2000);
    uint8_t* game = OriginalBlock(kOriginalGameSize);
    uint8_t* world = OriginalBlock(0x100);
    uint8_t* screen = OriginalBlock(kOriginalScreenSize);
    Put<uint32_t>(screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(KeyScreenVtable())));
    for (size_t i = 0; i < in.keys.size(); i++) {
        Put<uint8_t>(screen + kCharKeyFlagsOffset + i, in.keys[i]);
    }
    Put<uint8_t>(screen + kCharCtrlKeyOffset, in.ctrlKeyDown);

    if (in.popupId != 0) {
        uint8_t* panel = OriginalBlock(kOriginalPanelSize);
        Put<uint32_t>(panel + kPanelIdOffset, in.popupId);
        uint8_t* node = OriginalBlock(kListNodeBlock);
        Put<uint32_t>(node + kNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<uint32_t>(screen + kPopupStackOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
    }

    if (in.keymapIndex >= 0) {
        Put<uint8_t>(game + kGameKeymapOffset + in.keymapIndex, in.keymapKey);
        Put<uint8_t>(game + kGameKeymapFlagsOffset + in.keymapIndex, in.keymapFlag);
    }

    uint8_t* focusControl = nullptr;
    if (in.focusedId >= 0) {
        focusControl = MakeControlBlock(static_cast<uint32_t>(in.focusedId), KeyControlVtable());
        Put<uint32_t>(screen + 0x30 + 0x14, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(focusControl)));
        Put<uint8_t>(screen + 0x30 + 0x2C, CUIManager::KEYBOARD);
    }

    // The appearance popup's panels 18 with controls 1/2 and the manager.
    uint8_t* manager = new uint8_t[kManagerBlock]();
    Put<uint32_t>(manager + 0x4, 1);
    uint8_t* panel18 = MakePanelBlock(18);
    uint8_t* button1 = MakeControlBlock(1, KeyControlVtable());
    uint8_t* button2 = MakeControlBlock(2, KeyControlVtable());
    const uint8_t* controls18[] = { button1, button2 };
    PutListObject(panel18 + 0x4, controls18, 2);
    const uint8_t* panels[] = { panel18 };
    PutListObject(manager + kManagerPanels, panels, 1);
    g_keyManager = manager;
    g_keyWorld = world;

    // Active engine / video mode for the snapshot key and the left-panel no-op.
    if (in.snapshot) {
        uint8_t* vidMode = new uint8_t[0x80]();
        Put<uint32_t>(vidMode, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(KeyVidVtable())));
        Put<uint32_t>(world + kWarpVidMode, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(vidMode)));
    }

    Put<uint32_t>(chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint32_t>(chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen)));
    Put<uint32_t>(chitin + kChitinActiveEngine, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(world)));
    Put<uint32_t>(chitin + kCharWorld, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(world)));
    SetOriginalPointer(kBaldurChitin, chitin);
    SetOriginalPointer(kChitin, chitin);
    g_keyLog = KeyLog {};
    const SHORT count = static_cast<SHORT>(in.keys.size());
    if (count > 0) {
        reinterpret_cast<void(__fastcall*)(void*, void*, SHORT)>(0x5D72D0)(screen, nullptr, count);
    }
    return g_keyLog;
}

KeyLog RunOursKey(const KeyInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* world = reinterpret_cast<uint8_t*>(new uint8_t[0x100]());
    auto* screen = reinterpret_cast<CScreenCharacter*>(new uint8_t[sizeof(CScreenCharacter)]());
    Put<uint32_t>(reinterpret_cast<uint8_t*>(screen), static_cast<uint32_t>(reinterpret_cast<uintptr_t>(KeyScreenVtable())));
    for (size_t i = 0; i < in.keys.size(); i++) {
        screen->m_pVirtualKeysFlags[i] = in.keys[i];
    }
    screen->m_bCtrlKeyDown = in.ctrlKeyDown;
    new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
    if (in.popupId != 0) {
        uint8_t* panel = MakePanelBlock(in.popupId);
        screen->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panel));
    }
    if (in.keymapIndex >= 0) {
        game->m_pKeymap[in.keymapIndex] = in.keymapKey;
        game->m_pKeymapFlags[in.keymapIndex] = in.keymapFlag;
    }
    if (in.focusedId >= 0) {
        uint8_t* focusControl = MakeControlBlock(static_cast<uint32_t>(in.focusedId), KeyControlVtable());
        screen->m_cUIManager.m_pFocusedControl = reinterpret_cast<CUIControlBase*>(focusControl);
        screen->m_cUIManager.m_nCaptureType = CUIManager::KEYBOARD;
    }

    uint8_t* manager = new uint8_t[kManagerBlock]();
    Put<uint32_t>(manager + 0x4, 1);
    uint8_t* panel18 = MakePanelBlock(18);
    uint8_t* button1 = MakeControlBlock(1, KeyControlVtable());
    uint8_t* button2 = MakeControlBlock(2, KeyControlVtable());
    const uint8_t* controls18[] = { button1, button2 };
    PutListObject(panel18 + 0x4, controls18, 2);
    const uint8_t* panels[] = { panel18 };
    PutListObject(manager + kManagerPanels, panels, 1);
    g_keyManager = manager;
    g_keyWorld = world;

    if (in.snapshot) {
        uint8_t* vidMode = new uint8_t[0x80]();
        Put<uint32_t>(vidMode, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(KeyVidVtable())));
        Put<uint32_t>(world + kWarpVidMode, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(vidMode)));
    }

    chitin->m_pObjectGame = game;
    chitin->m_pEngineCharacter = screen;
    chitin->m_pEngineWorld = reinterpret_cast<CScreenWorld*>(world);
    chitin->pActiveEngine = reinterpret_cast<CWarp*>(world);
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    g_keyLog = KeyLog {};
    const SHORT count = static_cast<SHORT>(in.keys.size());
    if (count > 0) {
        screen->CScreenCharacter::OnKeyDown(count);
    }
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    return g_keyLog;
}

void CheckKey(CaseContext& ctx, const KeyInput& in)
{
    ctx.SetInputs(in.name);
    KeyLog original;
    ctx.CallOriginal([&] { original = RunOriginalKey(in); });
    const KeyLog ours = RunOursKey(in);
    ctx.CountInputs(1);
    oracle::Compare(ctx, static_cast<int32_t>(original.count), static_cast<int32_t>(ours.count));
    const int shared = original.count < ours.count ? original.count : ours.count;
    for (int i = 0; i < shared && i < 32; i++) {
        oracle::Compare(ctx, std::to_string(original.items[i].tag) + ":" + std::to_string(original.items[i].a) + ":" + std::to_string(original.items[i].b),
            std::to_string(ours.items[i].tag) + ":" + std::to_string(ours.items[i].a) + ":"
                + std::to_string(ours.items[i].b));
    }
}

void OnKeyDownCase(CaseContext& ctx)
{
    {
        KeyInput in;
        in.name = "escape, no popup, select the world";
        in.keys = { 0x1B };
        CheckKey(ctx, in);
    }
    for (uint8_t key = '1'; key <= '6'; key++) {
        KeyInput in;
        in.name = std::string("portrait key ") + static_cast<char>(key) + ", no popup";
        in.keys = { key };
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "portrait key 2 with a popup";
        in.keys = { '2' };
        in.popupId = 18;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "enter on popup 51 falls through without Done";
        in.keys = { 0x0D };
        in.popupId = 51;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "left arrow on popup 18 clicks control 1";
        in.keys = { 0x25 };
        in.popupId = 18;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "numpad right on popup 18 clicks control 2";
        in.keys = { 0x66 };
        in.popupId = 18;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "left arrow on another popup does nothing";
        in.keys = { 0x25 };
        in.popupId = 16;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "print screen reaches the active video mode";
        in.keys = { 0x2C };
        in.snapshot = true;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "keymap rest key with ctrl state matching";
        in.keys = { 0x41 };
        in.keymapIndex = 29;
        in.keymapKey = 0x41;
        in.keymapFlag = 0;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "keymap rest key with ctrl state mismatching";
        in.keys = { 0x41 };
        in.ctrlKeyDown = 1;
        in.keymapIndex = 29;
        in.keymapKey = 0x41;
        in.keymapFlag = 0;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "keymap world button while already on the world";
        in.keys = { 0x42 };
        in.keymapIndex = 2;
        in.keymapKey = 0x42;
        in.keymapFlag = 0;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "focused control takes the key before the switch";
        in.keys = { 0x5A };
        in.focusedId = 7;
        CheckKey(ctx, in);
    }
    {
        KeyInput in;
        in.name = "uim hidden sends the key to the switch";
        in.keys = { 0x5A };
        in.keymapIndex = -1;
        CheckKey(ctx, in);
    }
}

// ---------------------------------------------------------------------------
// Shared object-array and rule-table fixtures for the sprite/control rows.

constexpr size_t kGameObjectArray = 0x372C;
constexpr size_t kObjectArrayCsVtable = 0x848218;
constexpr size_t kObjectArrayEntries = 0x20;
constexpr size_t kObjectArraySize = 0x24;
constexpr size_t kObjectArrayMaxIndex = 0x28;
constexpr size_t kObjectArrayNextId = 0x2A;
constexpr size_t kSpriteBaseStats = 0x5A4;
constexpr size_t kSpriteFeats = kSpriteBaseStats + 0x1B8;
constexpr size_t kCreatureAbilityBase = 0x25E;

void InitOurObjectArray(CInfGame* game, CGameSprite* sprite, LONG id)
{
    new (&game->m_cObjectArray.m_cs) CCriticalSection();
    auto* entries = new CGameObjectArrayEntry[1];
    std::memset(entries, 0, sizeof(CGameObjectArrayEntry));
    entries[0].m_objectId = static_cast<SHORT>(id);
    entries[0].m_objectPtr = reinterpret_cast<CGameObject*>(sprite);
    game->m_cObjectArray.m_pArray = entries;
    game->m_cObjectArray.m_nArraySize = 1;
    game->m_cObjectArray.m_nMaxArrayIndex = 0;
    game->m_cObjectArray.m_nNextObjectId = static_cast<SHORT>(id + 1);
}

void InitOriginalObjectArray(uint8_t* game, uint8_t* entries, uint8_t* sprite, LONG id)
{
    uint8_t* array = game + kGameObjectArray;
    Put<uint32_t>(array, static_cast<uint32_t>(kObjectArrayCsVtable));
    InitializeOriginalCriticalSection(array + 8);
    Put<uint32_t>(array + kObjectArrayEntries, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(entries)));
    Put<uint16_t>(array + kObjectArraySize, 1);
    Put<int16_t>(array + kObjectArrayMaxIndex, 0);
    Put<int16_t>(array + kObjectArrayNextId, static_cast<int16_t>(id + 1));
    Put<int16_t>(entries + 0x6, static_cast<int16_t>(id));
    Put<uint32_t>(entries + 0x8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(sprite)));
}

uint32_t OriginalCStringArray(const std::vector<std::string>& texts)
{
    auto* block = static_cast<uint32_t*>(
        reinterpret_cast<OriginalNewFn>(kOriginalNew)(4 + 4 * static_cast<uint32_t>(texts.size())));
    block[0] = static_cast<uint32_t>(texts.size());
    for (size_t i = 0; i < texts.size(); i++) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i].c_str());
    }
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(block + 1));
}

void FillOriginalC2DArray(uint8_t* at, const std::vector<std::string>& cols,
    const std::vector<std::string>& rows, const std::vector<std::string>& cells, const std::string& def)
{
    const uint32_t namesX = OriginalCStringArray(cols);
    const uint32_t namesY = OriginalCStringArray(rows);
    const uint32_t values = OriginalCStringArray(cells);
    Put<uint32_t>(at + 0x10, namesX);
    Put<uint32_t>(at + 0x14, namesY);
    Put<uint32_t>(at + 0x18, values);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at + 0x1C, nullptr, def.c_str());
    Put<int16_t>(at + 0x20, static_cast<int16_t>(cols.size()));
    Put<int16_t>(at + 0x22, static_cast<int16_t>(rows.size()));
}

std::string TableText(const std::vector<std::string>& cols, const std::vector<std::string>& rows,
    const std::vector<std::string>& cells, const std::string& def)
{
    std::string text = "2DA V1.0\n" + def + "\n";
    for (size_t x = 0; x < cols.size(); x++) {
        text += (x == 0 ? " " : " ") + cols[x];
    }
    text += "\n";
    for (size_t y = 0; y < rows.size(); y++) {
        text += rows[y];
        for (size_t x = 0; x < cols.size(); x++) {
            text += " " + cells[y * cols.size() + x];
        }
        text += "\n";
    }
    return text;
}

// ---------------------------------------------------------------------------
// 0x5EDD50 CUIControlButtonCharacterAbilitiesPlusMinus::AdjustValue

using AbilitiesAdjustFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kAbilitiesAdjust = 0x5EDD50;

constexpr size_t kCharTempBaseStatsOffset = 0x85A;
constexpr size_t kCharExtraAbilityPointsOffset = 0x1778;
constexpr size_t kCharAbilityMinsOffset = 0x177C;
constexpr size_t kCharAbilityMaxsOffset = 0x1782;
constexpr size_t kCharField1840Offset = 0x1840;
constexpr size_t kControlPanelOffset = 0x6;

struct AbilityInput {
    DWORD buttonId;
    BYTE base;
    BYTE value;
    BYTE min;
    BYTE max;
    int32_t points;
};

struct AbilityResult {
    BYTE base[6];
    BYTE value[6];
    int32_t points;
    bool operator==(const AbilityResult& o) const
    {
        return points == o.points && std::memcmp(base, o.base, 6) == 0 && std::memcmp(value, o.value, 6) == 0;
    }
};

void __fastcall CallOursAbilitiesAdjust(void* self, void* edx)
{
    (void)edx;
    auto* control = static_cast<CUIControlButtonCharacterAbilitiesPlusMinus*>(self);
    control->CUIControlButtonCharacterAbilitiesPlusMinus::AdjustValue();
}

constexpr int kAbilityIndex[6] = { 0, 3, 4, 1, 2, 5 }; // STR DEX CON INT WIS CHR -> CRE offsets

AbilityResult RunOriginalAbility(const AbilityInput& in)
{
    uint8_t* chitin = OriginalBlock(0x2000);
    uint8_t* game = OriginalBlock(kOriginalGameSize);
    uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
    uint8_t* entries = OriginalBlock(0x0C);
    uint8_t* screen = OriginalBlock(kOriginalScreenSize);
    uint8_t* tempBase = OriginalBlock(0x300);
    uint8_t* panel = MakePanelBlock(9);
    uint8_t* control = new uint8_t[0x80]();

    const int slot = (in.buttonId - 16) / 2;
    const int creOffset = kAbilityIndex[slot < 6 ? slot : 0];
    Put<uint8_t>(tempBase + kCreatureAbilityBase + creOffset, in.base);
    Put<uint8_t>(sprite + kSpriteBaseStats + kCreatureAbilityBase + creOffset, in.value);
    Put<uint8_t>(screen + kCharAbilityMinsOffset + slot, in.min);
    Put<uint8_t>(screen + kCharAbilityMaxsOffset + slot, in.max);
    Put<int32_t>(screen + kCharExtraAbilityPointsOffset, in.points);
    Put<int32_t>(screen + kCharField1840Offset, 1);
    Put<uint32_t>(screen + kCharTempBaseStatsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempBase)));
    Put<uint32_t>(control + kControlIdOffset, in.buttonId);
    Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));

    InitOriginalObjectArray(game, entries, sprite, 1);
    Put<uint32_t>(chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint32_t>(chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen)));
    SetOriginalPointer(kBaldurChitin, chitin);
    SetOriginalPointer(kChitin, chitin);
    reinterpret_cast<AbilitiesAdjustFn>(kAbilitiesAdjust)(control, nullptr);

    AbilityResult out = {};
    out.points = *reinterpret_cast<int32_t*>(screen + kCharExtraAbilityPointsOffset);
    for (int i = 0; i < 6; i++) {
        out.base[i] = tempBase[kCreatureAbilityBase + kAbilityIndex[i]];
        out.value[i] = sprite[kSpriteBaseStats + kCreatureAbilityBase + kAbilityIndex[i]];
    }
    return out;
}

AbilityResult RunOursAbility(const AbilityInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
    auto* screen = reinterpret_cast<CScreenCharacter*>(new uint8_t[sizeof(CScreenCharacter)]());
    auto* tempBase = reinterpret_cast<CCreatureFileHeader*>(new uint8_t[sizeof(CCreatureFileHeader)]());
    uint8_t* panel = MakePanelBlock(9);
    auto* control = reinterpret_cast<CUIControlButtonCharacterAbilitiesPlusMinus*>(new uint8_t[0x80]());

    const int slot = (in.buttonId - 16) / 2;
    const int creOffset = kAbilityIndex[slot < 6 ? slot : 0];
    BYTE* baseFields[6] = { &tempBase->m_STRBase, &tempBase->m_DEXBase, &tempBase->m_CONBase,
        &tempBase->m_INTBase, &tempBase->m_WISBase, &tempBase->m_CHRBase };
    BYTE* valueFields[6] = { &sprite->m_baseStats.m_STRBase, &sprite->m_baseStats.m_DEXBase,
        &sprite->m_baseStats.m_CONBase, &sprite->m_baseStats.m_INTBase, &sprite->m_baseStats.m_WISBase,
        &sprite->m_baseStats.m_CHRBase };
    BYTE* minFields[6] = { &screen->m_nMinSTR, &screen->m_nMinDEX, &screen->m_nMinCON, &screen->m_nMinINT,
        &screen->m_nMinWIS, &screen->m_nMinCHR };
    BYTE* maxFields[6] = { &screen->m_nMaxSTR, &screen->m_nMaxDEX, &screen->m_nMaxCON, &screen->m_nMaxINT,
        &screen->m_nMaxWIS, &screen->m_nMaxCHR };
    *baseFields[slot] = in.base;
    *valueFields[slot] = in.value;
    *minFields[slot] = in.min;
    *maxFields[slot] = in.max;
    (void)creOffset;
    screen->m_nExtraAbilityPoints = in.points;
    screen->field_1840 = 1;
    screen->m_pTempBaseStats = tempBase;
    control->m_nID = in.buttonId;
    control->m_pPanel = reinterpret_cast<CUIPanel*>(panel);

    InitOurObjectArray(game, sprite, 1);
    chitin->m_pObjectGame = game;
    chitin->m_pEngineCharacter = screen;
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    CallOursAbilitiesAdjust(control, nullptr);
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;

    AbilityResult out = {};
    out.points = screen->m_nExtraAbilityPoints;
    for (int i = 0; i < 6; i++) {
        out.base[i] = *baseFields[i];
        out.value[i] = *valueFields[i];
    }
    return out;
}

void AbilitiesAdjustCase(CaseContext& ctx)
{
    struct Arm {
        const char* name;
        DWORD button;
        BYTE base;
        BYTE value;
        BYTE min;
        BYTE max;
        int32_t points;
    };
    const Arm arms[] = {
        { "increase STR", 16, 10, 12, 8, 18, 2 },
        { "decrease STR", 17, 10, 12, 8, 18, 0 },
        { "increase DEX", 18, 10, 12, 8, 18, 1 },
        { "decrease DEC", 19, 10, 12, 8, 18, 0 },
        { "inc with no points left", 16, 10, 12, 8, 18, 0 },
        { "dec at the kept base", 17, 12, 12, 8, 18, 0 },
        { "inc at max with points", 16, 10, 18, 8, 18, 2 },
        { "dec at min above base", 17, 10, 10, 10, 18, 0 },
        { "increase CON", 20, 10, 12, 8, 18, 2 },
        { "decrease CON", 21, 10, 12, 8, 18, 0 },
        { "increase INT", 22, 10, 12, 8, 18, 2 },
        { "decrease INT", 23, 10, 12, 8, 18, 0 },
        { "increase WIS", 24, 10, 12, 8, 18, 2 },
        { "decrease WIS", 25, 10, 12, 8, 18, 0 },
        { "increase CHR", 26, 10, 12, 8, 18, 2 },
        { "decrease CHR", 27, 10, 12, 8, 18, 0 },
    };
    for (const Arm& arm : arms) {
        // The boundary arms that call UpdateHelp are not run: they need the
        // dialog TLK table and a live CUIControlTextDisplay (the file header's
        // wall). Keep the change and no-op arms.
        if ((arm.points > 0 && arm.value >= arm.max) || (arm.button % 2 == 1 && arm.value == arm.min && arm.value > arm.base)) {
            continue;
        }
        AbilityInput in = { arm.button, arm.base, arm.value, arm.min, arm.max, arm.points };
        ctx.SetInputs(arm.name);
        AbilityResult original = {};
        ctx.CallOriginal([&] { original = RunOriginalAbility(in); });
        const AbilityResult ours = RunOursAbility(in);
        ctx.CountInputs(1);
        for (int i = 0; i < 6; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.base[i]), static_cast<int32_t>(ours.base[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.value[i]), static_cast<int32_t>(ours.value[i]));
        }
        oracle::Compare(ctx, original.points, ours.points);
    }
}

// ---------------------------------------------------------------------------
// 0x5F6FD0 CUIControlButtonCharacterFeatsPlusMinus::AdjustValue

using FeatsAdjustFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kFeatsAdjust = 0x5F6FD0;

constexpr size_t kCharTopFeatOffset = 0x64A;
constexpr size_t kCharExtraFeatsOffset = 0x646;
constexpr size_t kCharStoredFeatsOffset = 0x650;
constexpr size_t kRuleFeatsOffset = 0xAC;

const DWORD kFeatIds[9] = { 10, 12, 15, 25, 26, 32, 34, 48, 70 };

struct FeatInput {
    DWORD buttonId;
    SHORT topFeat;
    int32_t extraFeats;
    bool bitSet;
    int32_t storedFeats;
};

struct FeatResult {
    DWORD feats[3];
    int32_t extraFeats;
    int32_t storedFeats[75];

    bool operator==(const FeatResult& o) const
    {
        return feats[0] == o.feats[0] && feats[1] == o.feats[1] && feats[2] == o.feats[2]
            && extraFeats == o.extraFeats && std::memcmp(storedFeats, o.storedFeats, sizeof(storedFeats)) == 0;
    }
};

FeatResult RunOriginalFeat(const FeatInput& in)
{
    uint8_t* chitin = OriginalBlock(0x2000);
    uint8_t* game = OriginalBlock(kOriginalGameSize);
    uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
    uint8_t* entries = OriginalBlock(0x0C);
    uint8_t* screen = OriginalBlock(kOriginalScreenSize);
    uint8_t* panel = MakePanelBlock(9);
    uint8_t* node = OriginalBlock(kListNodeBlock);
    uint8_t* control = new uint8_t[0x80]();

    const DWORD offset = (in.buttonId - 14) >> 1;
    const DWORD featId = kFeatIds[(in.topFeat + offset) % 9];
    if (in.bitSet) {
        Put<uint32_t>(sprite + kSpriteFeats + (featId >> 5) * 4, 1u << (featId & 0x1F));
    }
    Put<int16_t>(screen + kCharTopFeatOffset, in.topFeat);
    Put<int32_t>(screen + kCharExtraFeatsOffset, in.extraFeats);
    Put<int32_t>(screen + kCharStoredFeatsOffset + featId * 4, in.storedFeats);
    Put<int32_t>(screen + kCharField1840Offset, 1);
    Put<uint32_t>(panel + kPanelIdOffset, 9);
    Put<uint32_t>(node + kNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
    Put<uint32_t>(screen + kPopupStackOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
    Put<uint32_t>(control + kControlIdOffset, in.buttonId);

    const std::vector<std::string> cols = { "ID" };
    std::vector<std::string> rows;
    std::vector<std::string> cells;
    for (int i = 0; i < 9; i++) {
        rows.push_back("R" + std::to_string(i));
        cells.push_back(std::to_string(kFeatIds[i]));
    }
    FillOriginalC2DArray(game + kRuleFeatsOffset, cols, rows, cells, "10");

    InitOriginalObjectArray(game, entries, sprite, 1);
    Put<uint32_t>(chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint32_t>(chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen)));
    SetOriginalPointer(kBaldurChitin, chitin);
    SetOriginalPointer(kChitin, chitin);
    reinterpret_cast<FeatsAdjustFn>(kFeatsAdjust)(control, nullptr);

    FeatResult out = {};
    for (int i = 0; i < 3; i++) {
        out.feats[i] = *reinterpret_cast<uint32_t*>(sprite + kSpriteFeats + i * 4);
    }
    out.extraFeats = *reinterpret_cast<int32_t*>(screen + kCharExtraFeatsOffset);
    std::memcpy(out.storedFeats, screen + kCharStoredFeatsOffset, sizeof(out.storedFeats));
    return out;
}

FeatResult RunOursFeat(const FeatInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
    auto* screen = reinterpret_cast<CScreenCharacter*>(new uint8_t[sizeof(CScreenCharacter)]());
    uint8_t* panel = MakePanelBlock(9);
    auto* control = reinterpret_cast<CUIControlButtonCharacterFeatsPlusMinus*>(new uint8_t[0x80]());

    const DWORD offset = (in.buttonId - 14) >> 1;
    const DWORD featId = kFeatIds[(in.topFeat + offset) % 9];
    if (in.bitSet) {
        sprite->m_baseStats.m_feats[featId >> 5] |= 1u << (featId & 0x1F);
    }
    screen->m_nTopFeat = in.topFeat;
    screen->m_nExtraFeats = in.extraFeats;
    screen->m_storedFeats[featId] = in.storedFeats;
    screen->field_1840 = 1;
    new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
    screen->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panel));
    control->m_nID = in.buttonId;

    new (&game->m_ruleTables.m_tFeats) C2DArray();
    std::vector<std::string> cols = { "ID" };
    std::vector<std::string> rows;
    std::vector<std::string> cells;
    for (int i = 0; i < 9; i++) {
        rows.push_back("R" + std::to_string(i));
        cells.push_back(std::to_string(kFeatIds[i]));
    }
    game->m_ruleTables.m_tFeats.LoadText(CString(TableText(cols, rows, cells, "10").c_str()));

    InitOurObjectArray(game, sprite, 1);
    chitin->m_pObjectGame = game;
    chitin->m_pEngineCharacter = screen;
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    control->CUIControlButtonCharacterFeatsPlusMinus::AdjustValue();
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;

    FeatResult out = {};
    for (int i = 0; i < 3; i++) {
        out.feats[i] = sprite->m_baseStats.m_feats[i];
    }
    out.extraFeats = screen->m_nExtraFeats;
    std::memcpy(out.storedFeats, screen->m_storedFeats, sizeof(out.storedFeats));
    return out;
}

void FeatsAdjustCase(CaseContext& ctx)
{
    struct Arm {
        const char* name;
        FeatInput in;
    };
    std::vector<Arm> arms;
    for (DWORD button : { 14u, 15u, 16u, 17u, 20u, 23u, 30u, 31u }) {
        const bool inc = (button % 2) == 0;
        if (inc) {
            arms.push_back({ "increase a feat", FeatInput { button, 0, 2, false, 0 } });
            arms.push_back({ "increase with no points left", FeatInput { button, 0, 0, false, 0 } });
            arms.push_back({ "increase an already-set feat", FeatInput { button, 0, 1, true, 0 } });
        } else {
            arms.push_back({ "decrease a feat", FeatInput { button, 0, 0, true, 0 } });
            arms.push_back({ "decrease with the feat unset", FeatInput { button, 0, 0, false, 0 } });
            arms.push_back({ "decrease below the stored value", FeatInput { button, 0, 0, true, 1 } });
        }
    }
    arms.push_back({ "top feat 2 shifts the row", FeatInput { 14, 2, 2, false, 0 } });
    for (const Arm& arm : arms) {
        ctx.SetInputs(std::string(arm.name) + ", button " + std::to_string(arm.in.buttonId));
        FeatResult original = {};
        ctx.CallOriginal([&] { original = RunOriginalFeat(arm.in); });
        const FeatResult ours = RunOursFeat(arm.in);
        ctx.CountInputs(1);
        for (int i = 0; i < 3; i++) {
            oracle::Compare(ctx, original.feats[i], ours.feats[i]);
        }
        oracle::Compare(ctx, original.extraFeats, ours.extraFeats);
        for (int i = 0; i < 75; i++) {
            oracle::Compare(ctx, original.storedFeats[i], ours.storedFeats[i]);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5F8610 CUIControlButtonCharacterSkillsPlusMinus::AdjustValue

using SkillsAdjustFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kSkillsAdjust = 0x5F8610;

constexpr size_t kCharTopSkillOffset = 0x2BA;
constexpr size_t kCharClassOffset = 0x106;
constexpr size_t kCharStoredSkillsOffset = 0x2C0;
constexpr size_t kRuleSkillCostsOffset = 0xD78;
constexpr size_t kSpriteDerivedClassLevels = 0x47;
constexpr size_t kSpriteSkills = kSpriteBaseStats + 0x210;

struct SkillInput {
    DWORD buttonId;
    SHORT topSkill;
    BYTE nClass;
    BYTE skill;
    int32_t points;
    int32_t stored;
};

struct SkillResult {
    BYTE skills[64];
    int32_t points;
};

void FillSkillsTablesOurs(CInfGame* game)
{
    std::vector<std::string> cols = { "ID", "DESC" };
    std::vector<std::string> rows;
    std::vector<std::string> cells;
    for (int i = 0; i < 9; i++) {
        rows.push_back("S" + std::to_string(i));
        cells.push_back(std::to_string(i));
        cells.push_back("0");
    }
    new (&game->m_ruleTables.m_tSkills) C2DArray();
    game->m_ruleTables.m_tSkills.LoadText(CString(TableText(cols, rows, cells, "0").c_str()));

    std::vector<std::string> costCols;
    for (int c = 0; c < 11; c++) {
        costCols.push_back("C" + std::to_string(c));
    }
    std::vector<std::string> costCells;
    for (int y = 0; y < 9; y++) {
        for (int x = 0; x < 11; x++) {
            costCells.push_back(x == 0 ? "1" : "0");
        }
    }
    new (&game->m_ruleTables.m_tSkillCosts) C2DArray();
    game->m_ruleTables.m_tSkillCosts.LoadText(CString(TableText(costCols, rows, costCells, "0").c_str()));
}

void FillSkillsTablesOriginal(uint8_t* game)
{
    std::vector<std::string> cols = { "ID", "DESC" };
    std::vector<std::string> rows;
    std::vector<std::string> cells;
    for (int i = 0; i < 9; i++) {
        rows.push_back("S" + std::to_string(i));
        cells.push_back(std::to_string(i));
        cells.push_back("0");
    }
    FillOriginalC2DArray(game + 0xD0, cols, rows, cells, "0");

    std::vector<std::string> costCols;
    for (int c = 0; c < 11; c++) {
        costCols.push_back("C" + std::to_string(c));
    }
    std::vector<std::string> costCells;
    for (int y = 0; y < 9; y++) {
        for (int x = 0; x < 11; x++) {
            costCells.push_back(x == 0 ? "1" : "0");
        }
    }
    FillOriginalC2DArray(game + kRuleSkillCostsOffset, costCols, rows, costCells, "0");
}

SkillResult RunOriginalSkill(const SkillInput& in)
{
    uint8_t* chitin = OriginalBlock(0x2000);
    uint8_t* game = OriginalBlock(kOriginalGameSize);
    uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
    uint8_t* entries = OriginalBlock(0x0C);
    uint8_t* screen = OriginalBlock(kOriginalScreenSize);
    uint8_t* panel = MakePanelBlock(9);
    uint8_t* node = OriginalBlock(kListNodeBlock);
    uint8_t* control = new uint8_t[0x80]();

    const DWORD offset = (in.buttonId - 14) >> 1;
    const DWORD id = (in.topSkill + offset) % 9;
    Put<uint8_t>(sprite + kSpriteSkills + id, in.skill);
    Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + kSpriteDerivedClassLevels, 1);
    Put<int16_t>(screen + kCharTopSkillOffset, in.topSkill);
    Put<uint8_t>(screen + kCharClassOffset, in.nClass);
    Put<int32_t>(screen + 0x798, in.points);
    Put<int32_t>(screen + kCharStoredSkillsOffset + id * 4, in.stored);
    Put<int32_t>(screen + kCharField1840Offset, 1);
    Put<uint32_t>(panel + kPanelIdOffset, 9);
    Put<uint32_t>(node + kNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
    Put<uint32_t>(screen + kPopupStackOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
    Put<uint32_t>(control + kControlIdOffset, in.buttonId);
    Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));

    FillSkillsTablesOriginal(game);
    InitOriginalObjectArray(game, entries, sprite, 1);
    Put<uint32_t>(chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint32_t>(chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen)));
    SetOriginalPointer(kBaldurChitin, chitin);
    SetOriginalPointer(kChitin, chitin);
    reinterpret_cast<SkillsAdjustFn>(kSkillsAdjust)(control, nullptr);

    SkillResult out = {};
    std::memcpy(out.skills, sprite + kSpriteSkills, 9);
    out.points = *reinterpret_cast<int32_t*>(screen + 0x798);
    return out;
}

SkillResult RunOursSkill(const SkillInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
    auto* screen = reinterpret_cast<CScreenCharacter*>(new uint8_t[sizeof(CScreenCharacter)]());
    uint8_t* panel = MakePanelBlock(9);
    auto* control = reinterpret_cast<CUIControlButtonCharacterSkillsPlusMinus*>(new uint8_t[0x80]());

    const DWORD offset = (in.buttonId - 14) >> 1;
    const DWORD id = (in.topSkill + offset) % 9;
    sprite->m_baseStats.m_skills[id] = in.skill;
    sprite->m_derivedStats.m_nClassLevels[0] = 1;
    screen->m_nTopSkill = in.topSkill;
    screen->m_nClass = in.nClass;
    screen->m_nExtraSkillPoints = in.points;
    screen->m_storedSkills[id] = in.stored;
    screen->field_1840 = 1;
    new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
    screen->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panel));
    control->m_nID = in.buttonId;
    control->m_pPanel = reinterpret_cast<CUIPanel*>(panel);

    FillSkillsTablesOurs(game);
    InitOurObjectArray(game, sprite, 1);
    chitin->m_pObjectGame = game;
    chitin->m_pEngineCharacter = screen;
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    control->CUIControlButtonCharacterSkillsPlusMinus::AdjustValue();
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;

    SkillResult out = {};
    std::memcpy(out.skills, sprite->m_baseStats.m_skills, 9);
    out.points = screen->m_nExtraSkillPoints;
    return out;
}

void SkillsAdjustCase(CaseContext& ctx)
{
    struct Arm {
        const char* name;
        DWORD button;
        SHORT topSkill;
        BYTE nClass;
        BYTE skill;
        int32_t points;
        int32_t stored;
    };
    for (DWORD button = 14; button <= 31; button++) {
        const bool inc = (button % 2) == 0;
        std::vector<Arm> arms;
        if (inc) {
            arms.push_back({ "increase with points for the cost", button, 0, 1, 0, 5, 0 });
            arms.push_back({ "increase with no points left", button, 0, 1, 0, 0, 0 });
            arms.push_back({ "increase a skill already at its cap", button, 0, 1, 4, 5, 0 });
            arms.push_back({ "increase where the other class is not the cost", button, 0, 2, 0, 5, 0 });
        } else {
            arms.push_back({ "decrease a raised skill", button, 0, 1, 2, 0, 0 });
            arms.push_back({ "decrease a zero skill", button, 0, 1, 0, 0, 0 });
            arms.push_back({ "decrease below the stored value", button, 0, 1, 2, 0, 2 });
        }
        for (const Arm& arm : arms) {
            SkillInput in = { arm.button, arm.topSkill, arm.nClass, arm.skill, arm.points, arm.stored };
            ctx.SetInputs(std::string(arm.name) + ", button " + std::to_string(arm.button));
            SkillResult original = {};
            ctx.CallOriginal([&] { original = RunOriginalSkill(in); });
            const SkillResult ours = RunOursSkill(in);
            ctx.CountInputs(1);
            for (int i = 0; i < 9; i++) {
                oracle::Compare(ctx, static_cast<int32_t>(original.skills[i]), static_cast<int32_t>(ours.skills[i]));
            }
            oracle::Compare(ctx, original.points, ours.points);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5E0B20 CScreenCharacter::UpdatePopupPanel

using UpdatePopupPanelFn = void(__fastcall*)(void* self, void* edx, DWORD dwPanelId, void* sprite);
constexpr uintptr_t kUpdatePopupPanel = 0x5E0B20;

constexpr size_t kCharCurrentScrollBarOffset = 0xFA;
constexpr size_t kCharScriptIndexOffset = 0x7C2;
constexpr size_t kCharCustomSoundSetIndexOffset = 0x812;
constexpr size_t kControlMouseButtonsOffset = 0x138;
constexpr size_t kControlActiveOffset = 0x1E;
constexpr size_t kControlButtonEnabledOffset = 0x646;
constexpr size_t kControlButtonActiveOffset = 0x1E;

struct PopupResult {
    int32_t tag;
    int32_t buttonField[4];

    bool operator==(const PopupResult& o) const
    {
        return tag == o.tag && std::memcmp(buttonField, o.buttonField, sizeof(buttonField)) == 0;
    }
};

// Builds the panel set the arms read: 11 (controls 3, 5), 12 (1), 13
// (1, 4, 6 edit), 20 (6, 7, 10), 51 (3), 52 (1), 53 (1). Control blocks are
// plain byte blocks; only the edit at panel 13 control 6 carries a vtable
// (the GetText seam).
struct PopupFixture {
    uint8_t* screen;
    uint8_t* panels[7];
    uint8_t* controls[10];
    uint8_t* panel11ctrl3;
    uint8_t* panel12ctrl1;
    uint8_t* panel51ctrl3;
    uint8_t* panel52ctrl1;
    uint8_t* panel53ctrl1;
    uint8_t* panel13ctrl1;
    uint8_t* panel20ctrl6;
    uint8_t* button11;
    uint8_t* button13;
    uint8_t* button20a;
    uint8_t* button20b;
};

// One fixture per side; `original` selects the raw vtable choice.
PopupFixture BuildPopupFixture(bool original)
{
    (void)original;
    PopupFixture f = {};
    auto makePanel = [](uint32_t id) { return MakePanelBlock(id); };
    auto makeControl = [](uint32_t id) { return MakeControlBlock(id, nullptr); };
    auto makeButton = [](uint32_t id) {
        uint8_t* control = new uint8_t[0x680]();
        Put<uint32_t>(control + kControlIdOffset, id);
        return control;
    };
    uint8_t* panel11 = makePanel(11);
    uint8_t* panel12 = makePanel(12);
    uint8_t* panel13 = makePanel(13);
    uint8_t* panel20 = makePanel(20);
    uint8_t* panel51 = makePanel(51);
    uint8_t* panel52 = makePanel(52);
    uint8_t* panel53 = makePanel(53);
    f.panels[0] = panel11;
    f.panels[1] = panel12;
    f.panels[2] = panel13;
    f.panels[3] = panel20;
    f.panels[4] = panel51;
    f.panels[5] = panel52;
    f.panels[6] = panel53;

    f.panel11ctrl3 = makeControl(3);
    f.button11 = makeButton(5);
    f.panel12ctrl1 = makeControl(1);
    f.panel13ctrl1 = makeControl(1);
    f.button13 = makeButton(4);
    InitVtables();
    uint8_t* edit13 = new uint8_t[0x80]();
    Put<uint32_t>(edit13, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(original ? g_originalVtable : g_oursVtable)));
    Put<uint32_t>(edit13 + kControlIdOffset, 6);
    if (original) {
        g_originalVtable[27] = reinterpret_cast<void*>(&OriginalGetBlankText);
    } else {
        g_oursVtable[27] = reinterpret_cast<void*>(&OursGetBlankText);
    }
    f.panel20ctrl6 = makeControl(6);
    f.button20a = makeButton(7);
    f.button20b = makeButton(10);
    f.panel51ctrl3 = makeControl(3);
    f.panel52ctrl1 = makeControl(1);
    f.panel53ctrl1 = makeControl(1);

    const uint8_t* c11[] = { f.panel11ctrl3, f.button11 };
    PutListObject(panel11 + 0x4, c11, 2);
    const uint8_t* c12[] = { f.panel12ctrl1 };
    PutListObject(panel12 + 0x4, c12, 1);
    const uint8_t* c13[] = { f.panel13ctrl1, f.button13, edit13 };
    PutListObject(panel13 + 0x4, c13, 3);
    const uint8_t* c20[] = { f.panel20ctrl6, f.button20a, f.button20b };
    PutListObject(panel20 + 0x4, c20, 3);
    const uint8_t* c51[] = { f.panel51ctrl3 };
    PutListObject(panel51 + 0x4, c51, 1);
    const uint8_t* c52[] = { f.panel52ctrl1 };
    PutListObject(panel52 + 0x4, c52, 1);
    const uint8_t* c53[] = { f.panel53ctrl1 };
    PutListObject(panel53 + 0x4, c53, 1);

    // Match the SetEnabled predicates so the buttons take the no-op branch.
    Put<uint32_t>(f.button11 + kControlButtonEnabledOffset, 1);
    Put<uint32_t>(f.button11 + kControlButtonActiveOffset, 1);
    Put<uint32_t>(f.button13 + kControlButtonEnabledOffset, 0);
    Put<uint32_t>(f.button13 + kControlButtonActiveOffset, 0);
    Put<uint32_t>(f.button20a + kControlButtonEnabledOffset, 1);
    Put<uint32_t>(f.button20a + kControlButtonActiveOffset, 1);
    Put<uint32_t>(f.button20b + kControlButtonEnabledOffset, 1);
    Put<uint32_t>(f.button20b + kControlButtonActiveOffset, 1);
    return f;
}

int32_t PopupTag(const PopupFixture& f, const uint8_t* bar)
{
    if (bar == nullptr)
        return 0;
    if (bar == f.panel12ctrl1)
        return 1;
    if (bar == f.panel51ctrl3)
        return 2;
    if (bar == f.panel52ctrl1)
        return 3;
    if (bar == f.panel53ctrl1)
        return 4;
    if (bar == f.panel11ctrl3)
        return 5;
    if (bar == f.panel13ctrl1)
        return 6;
    if (bar == f.panel20ctrl6)
        return 7;
    return 99;
}

PopupResult RunOriginalPopup(DWORD panelId)
{
    uint8_t* chitin = OriginalBlock(0x2000);
    uint8_t* game = OriginalBlock(kOriginalGameSize);
    uint8_t* screen = OriginalBlock(kOriginalScreenSize);
    uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
    PopupFixture f = BuildPopupFixture(true);
    f.screen = screen;

    PutListObject(screen + 0x30 + kManagerPanels, f.panels, 7);
    Put<uint32_t>(screen + 0x30 + 0x4, 1);
    if (panelId == 11 || panelId == 13 || panelId == 20) {
        uint8_t* top = panelId == 11 ? f.panels[0] : (panelId == 13 ? f.panels[2] : f.panels[3]);
        uint8_t* node = OriginalBlock(kListNodeBlock);
        Put<uint32_t>(node + kNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(top)));
        Put<uint32_t>(screen + kPopupStackOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
    }
    Put<int32_t>(screen + kCharCurrentScrollBarOffset, static_cast<int32_t>(reinterpret_cast<uintptr_t>(f.panel11ctrl3)));
    Put<int32_t>(screen + kCharScriptIndexOffset, 0);
    Put<int32_t>(screen + kCharCustomSoundSetIndexOffset, 0);
    Put<uint32_t>(chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint32_t>(chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(screen)));
    SetOriginalPointer(kBaldurChitin, chitin);
    SetOriginalPointer(kChitin, chitin);
    reinterpret_cast<UpdatePopupPanelFn>(kUpdatePopupPanel)(screen, nullptr, panelId, sprite);

    PopupResult out = {};
    out.tag = PopupTag(f, *reinterpret_cast<uint8_t* const*>(screen + kCharCurrentScrollBarOffset));
    out.buttonField[0] = *reinterpret_cast<int32_t*>(f.button11 + kControlButtonEnabledOffset);
    out.buttonField[1] = *reinterpret_cast<int32_t*>(f.button13 + kControlButtonEnabledOffset);
    out.buttonField[2] = *reinterpret_cast<int32_t*>(f.button20a + kControlButtonEnabledOffset);
    out.buttonField[3] = *reinterpret_cast<int32_t*>(f.button20b + kControlButtonEnabledOffset);
    return out;
}

PopupResult RunOursPopup(DWORD panelId)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* screen = reinterpret_cast<CScreenCharacter*>(new uint8_t[sizeof(CScreenCharacter)]());
    auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
    PopupFixture f = BuildPopupFixture(false);
    f.screen = reinterpret_cast<uint8_t*>(screen);

    PutListObject(reinterpret_cast<uint8_t*>(&screen->m_cUIManager) + kManagerPanels, f.panels, 7);
    screen->m_cUIManager.m_bInitialized = TRUE;
    new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
    if (panelId == 11 || panelId == 13 || panelId == 20) {
        uint8_t* top = panelId == 11 ? f.panels[0] : (panelId == 13 ? f.panels[2] : f.panels[3]);
        screen->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(top));
    }
    screen->m_pCurrentScrollBar = reinterpret_cast<CUIControlScrollBar*>(f.panel11ctrl3);
    screen->m_nScriptIndex = 0;
    screen->m_nCustomSoundSetIndex = 0;
    chitin->m_pObjectGame = game;
    chitin->m_pEngineCharacter = screen;
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    screen->UpdatePopupPanel(panelId, sprite);
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;

    PopupResult out = {};
    out.tag = PopupTag(f, reinterpret_cast<uint8_t*>(screen->m_pCurrentScrollBar));
    out.buttonField[0] = *reinterpret_cast<int32_t*>(f.button11 + kControlButtonEnabledOffset);
    out.buttonField[1] = *reinterpret_cast<int32_t*>(f.button13 + kControlButtonEnabledOffset);
    out.buttonField[2] = *reinterpret_cast<int32_t*>(f.button20a + kControlButtonEnabledOffset);
    out.buttonField[3] = *reinterpret_cast<int32_t*>(f.button20b + kControlButtonEnabledOffset);
    return out;
}

void UpdatePopupPanelCase(CaseContext& ctx)
{
    // The arms checked here are the dispatch-only ones: 9/10/50 do nothing,
    // 11/12/13/20/51/52/53 pick the scroll bar and the Done/Play buttons'
    // predicates without touching fonts or the dialog table. The per-arm
    // Update* bodies (4, 6, 7, 8, 16, 17, 18, 19, 54, 55, 56, 57) all go
    // through UpdateLabel or CUIControlTextDisplay and are the wall the
    // file header names.
    for (const DWORD panelId : { 9u, 10u, 50u, 11u, 12u, 13u, 20u, 51u, 52u, 53u }) {
        ctx.SetInputs("popup " + std::to_string(panelId));
        PopupResult original = {};
        ctx.CallOriginal([&] { original = RunOriginalPopup(panelId); });
        const PopupResult ours = RunOursPopup(panelId);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.tag, ours.tag);
        for (int i = 0; i < 4; i++) {
            oracle::Compare(ctx, original.buttonField[i], ours.buttonField[i]);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5D5220 CScreenCharacter::CScreenCharacter

using ScreenCtorFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kScreenCtor = 0x5D5220;

constexpr size_t kChitinCVideo = 0x7EA;
constexpr size_t kVideoVidModes = 0x14E;
constexpr size_t kChitinActiveEngineCtor = 0x3C4;

void ScreenCtorCase(CaseContext& ctx)
{
    ctx.SetInputs("ctor on poisoned storage");
    const uint8_t kPoison = 0xA5;
    const size_t kProtoSize = 0x1900;
    uint8_t* original = nullptr;
    ctx.CallOriginal([&] {
        uint8_t* chitin = OriginalBlock(0x2000);
        uint8_t* fakeVidMode = OriginalBlock(0x80);
        Put<uint32_t>(chitin + kChitinCVideo + kVideoVidModes, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(fakeVidMode)));
        Put<uint32_t>(chitin + kChitinActiveEngineCtor, 0);
        original = OriginalBlock(kProtoSize);
        std::memset(original, kPoison, kProtoSize);
        SetOriginalPointer(kBaldurChitin, chitin);
        SetOriginalPointer(kChitin, chitin);
        reinterpret_cast<ScreenCtorFn>(kScreenCtor)(original, nullptr);
    });

    uint8_t* oursChitinStorage = new uint8_t[sizeof(CBaldurChitin)]();
    auto* oursChitin = reinterpret_cast<CBaldurChitin*>(oursChitinStorage);
    oursChitin->cVideo.m_pVidModes[0] = reinterpret_cast<CVidMode*>(new uint8_t[0x80]());
    oursChitin->pActiveEngine = nullptr;
    g_pBaldurChitin = oursChitin;
    g_pChitin = reinterpret_cast<CChitin*>(oursChitin);
    uint8_t* oursStorage = new uint8_t[sizeof(CScreenCharacter)];
    std::memset(oursStorage, kPoison, sizeof(CScreenCharacter));
    auto* ours = new (oursStorage) CScreenCharacter();
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    ctx.CountInputs(1);

    // The virtual-key table (91 entries: the 90-entry table and the kept
    // one-past-the-table VK_PROCESSKEY write into the flags bytes). The
    // exe's CKeyInfo constructor leaves the byte at +7 (padding) untouched,
    // so only the 7 meaningful bytes of each entry are compared.
    std::string originalKeyBytes;
    std::string oursKeyBytes;
    for (int i = 0; i < 91; i++) {
        originalKeyBytes.append(reinterpret_cast<char*>(original + 0x300 + i * 8), 7);
        oursKeyBytes.append(reinterpret_cast<char*>(ours->m_pVirtualKeys) + i * 8, 7);
    }
    oracle::Compare(ctx, originalKeyBytes, oursKeyBytes);

    // Each of the nine spell lists' cleared +0x14/+0x18 fields.
    for (int i = 0; i < 9; i++) {
        const uint8_t* origList = original + 0x1BA + i * 0x1C;
        uint32_t o14 = 0, o18 = 0;
        std::memcpy(&o14, origList + 0x14, 4);
        std::memcpy(&o18, origList + 0x18, 4);
        oracle::Compare(ctx, o14, static_cast<uint32_t>(ours->m_spells.m_lists[i].field_14));
        oracle::Compare(ctx, o18, static_cast<uint32_t>(ours->m_spells.m_lists[i].field_18));
    }

    // The level-up copies: only their first DWORD is cleared, the rest stays
    // poisoned on both sides.
    oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original + 0x17A8), 24),
        std::string(reinterpret_cast<char*>(ours->m_levelUpFeatFlags), 24));
    oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original + 0x17C0), 64),
        std::string(reinterpret_cast<char*>(ours->m_levelUpFeatValues), 64));
    oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original + 0x1800), 64),
        std::string(reinterpret_cast<char*>(ours->m_levelUpSkills), 64));

    oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original + 0x7E6), 16),
        std::string(reinterpret_cast<char*>(ours->m_hatedRaces), 16));

    struct Scalar {
        const char* name;
        size_t offset;
        int32_t oursValue;
        int width;
    };
    const Scalar scalars[] = {
        { "m_nSelectedCharacter", 0x28, ours->m_nSelectedCharacter, 4 },
        { "m_nPickedCharacter", 0x2C, ours->m_nPickedCharacter, 4 },
        { "m_pCurrentScrollBar", 0xFA, static_cast<int32_t>(reinterpret_cast<uintptr_t>(ours->m_pCurrentScrollBar)), 4 },
        { "m_nClass", 0x106, ours->m_nClass, 1 },
        { "m_bShiftKeyDown", 0x1B0, ours->m_bShiftKeyDown, 4 },
        { "m_bCapsLockKeyOn", 0x1B4, ours->m_bCapsLockKeyOn, 4 },
        { "m_bCtrlKeyDown", 0x7B4, ours->m_bCtrlKeyDown, 1 },
        { "m_nScriptIndex", 0x7C2, ours->m_nScriptIndex, 4 },
        { "m_nErrorState", 0x7C6, ours->m_nErrorState, 4 },
        { "m_nNumErrorButtons", 0x7CE, ours->m_nNumErrorButtons, 4 },
        { "m_nCharacterIndex", 0x7DE, ours->m_nCharacterIndex, 4 },
        { "m_nTopHatedRace", 0x7F6, ours->m_nTopHatedRace, 4 },
        { "m_bMultiPlayerViewable", 0x7FA, ours->m_bMultiPlayerViewable, 4 },
        { "m_bMultiPlayerModifyable", 0x7FE, ours->m_bMultiPlayerModifyable, 4 },
        { "m_nCurrentPortrait", 0x802, ours->m_nCurrentPortrait, 4 },
        { "m_nPortraitLargeIndex", 0x806, ours->m_nPortraitLargeIndex, 4 },
        { "m_nPortraitSmallIndex", 0x80A, ours->m_nPortraitSmallIndex, 4 },
        { "m_nCustomSoundSetIndex", 0x812, ours->m_nCustomSoundSetIndex, 4 },
        { "m_nCustomSoundIndex", 0x816, ours->m_nCustomSoundIndex, 4 },
        { "field_81A", 0x81A, ours->field_81A, 1 },
        { "m_nSpecialization", 0x846, static_cast<int32_t>(ours->m_nSpecialization), 4 },
        { "field_1772", 0x1772, ours->field_1772, 4 },
        { "m_nSpellLevel", 0x1776, ours->m_nSpellLevel, 1 },
        { "m_nHatedRaceIndex", 0x17A0, ours->m_nHatedRaceIndex, 4 },
        { "field_17A4", 0x17A4, ours->field_17A4, 4 },
    };
    for (const Scalar& s : scalars) {
        int32_t originalValue = 0;
        if (s.width == 1) {
            originalValue = original[s.offset];
        } else {
            std::memcpy(&originalValue, original + s.offset, 4);
        }
        if (s.offset == 0xFA) {
            originalValue = originalValue == 0 ? 0 : 1;
            const int32_t oursPointer = s.oursValue == 0 ? 0 : 1;
            oracle::Compare(ctx, originalValue, oursPointer);
        } else {
            oracle::Compare(ctx, originalValue, s.oursValue);
        }
    }
}

// ---------------------------------------------------------------------------
// Wall-attack batch: the character-screen rows whose fixture walls were
// CVidFont/CRes Demand, the TLK table and the CSound path. The rows are called
// on both sides with only those engine callees patched to recording stubs:
// UpdateLabel/HighlightLabel/UpdateText (the label and text-display font
// path), UpdateHelp/UpdatePopupPanel (the popup chains those rows feed),
// CUIControlButton::SetEnabled (its control write), CTlkTable::Fetch (the
// dialog table), CUIControlTextDisplay::RemoveAll/SetTopString and the
// CUIControlButtonPlusMinus/3State base presses. The FEATS and SKILLS 2DA
// texts are synthesized and laid into each side's CRuleTables the way the
// feats/skills AdjustValue cases above do.

volatile int g_wallProbeSink;
std::vector<std::string> g_wallLog;
std::vector<std::string> g_wallTokenSlots;
void* g_wallSprite;
void* g_wallControl;
void* g_wallListNode;
void* g_wallTextDisplay;
void* g_wallDescText;
void* g_wallScreen;
void* g_wallManager;
void* g_wallWorld;
void* g_wallTypeAI;
std::string g_wallFileName = "sheet.txt ";
std::vector<std::string> g_wallScriptNames;
std::string g_wallOriginalScriptList;

int WallSelfTag(const void* self)
{
    if (self == g_wallTextDisplay) {
        return 1;
    }
    if (self == g_wallDescText) {
        return 2;
    }
    return 0;
}

void WallAdd(const std::string& event)
{
    g_wallLog.push_back(event);
}

std::string Num(long long value)
{
    return std::to_string(value);
}

uint32_t WallPanelId(const void* panel)
{
    if (panel == nullptr) {
        return 0xFFFFFFFFu;
    }
    uint32_t id = 0;
    std::memcpy(&id, static_cast<const uint8_t*>(panel) + kPanelIdOffset, 4);
    return id;
}

uint32_t WallControlId(const void* control)
{
    if (control == nullptr) {
        return 0xFFFFFFFFu;
    }
    uint32_t id = 0;
    std::memcpy(&id, static_cast<const uint8_t*>(control) + kControlIdOffset, 4);
    return id;
}

void __fastcall WallNeutralStub(void*, void*)
{
}

void __fastcall WallRecordSetActive(void* self, void* edx, int active)
{
    (void)edx;
    WallAdd("setActive id=" + Num(WallControlId(self)) + " active=" + Num(active));
}

void __fastcall WallRecordSetEnabled(void* self, void* edx, int enabled)
{
    (void)edx;
    WallAdd("setEnabled id=" + Num(WallControlId(self)) + " enabled=" + Num(enabled));
}

void __fastcall WallRecordButtonText(void* self, void* edx, const void* text)
{
    (void)edx;
    const char* chars = text != nullptr ? *reinterpret_cast<const char* const*>(text) : nullptr;
    WallAdd("setText id=" + Num(WallControlId(self)) + " text=" + (chars != nullptr ? chars : "<null>"));
}

void** WallControlVtable()
{
    static void* slots[0x80 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&WallNeutralStub);
        }
        slots[0x04 / 4] = reinterpret_cast<void*>(&WallRecordSetActive);
        slots[0x74 / 4] = reinterpret_cast<void*>(&WallRecordButtonText);
        initialized = true;
    }
    return slots;
}

void* __fastcall WallRecordGetManager(void*, void*)
{
    return g_wallManager;
}

int32_t __fastcall WallRecordGetSelectedCharacter(void*, void*)
{
    if (g_wallScreen == nullptr) {
        return 0;
    }
    int32_t value = 0;
    std::memcpy(&value, static_cast<const uint8_t*>(g_wallScreen) + kSelectedCharacterOffset, 4);
    return value;
}

void** WallScreenVtable()
{
    static void* slots[0x140 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&WallNeutralStub);
        }
        slots[0xCC / 4] = reinterpret_cast<void*>(&WallRecordGetManager);
        slots[0xD0 / 4] = reinterpret_cast<void*>(&WallRecordGetSelectedCharacter);
        initialized = true;
    }
    return slots;
}

void WallLogLabel(void* panel, DWORD id, const char* format, va_list* args)
{
    char buffer[512];
    buffer[0] = '\0';
    if (format != nullptr) {
        std::vsnprintf(buffer, sizeof(buffer), format, *args);
    }
    WallAdd("label panel=" + Num(WallPanelId(panel)) + " id=" + Num(id) + " text=" + buffer);
}

void __cdecl WallRecordUpdateLabelOurs(void* panel, DWORD id, const char* format, ...)
{
    va_list args;
    va_start(args, format);
    WallLogLabel(panel, id, format, &args);
    va_end(args);
}

void __cdecl WallRecordUpdateLabelOriginal(void* self, void* panel, DWORD id, const char* format, ...)
{
    (void)self;
    va_list args;
    va_start(args, format);
    WallLogLabel(panel, id, format, &args);
    va_end(args);
}

void WallLogHighlight(void* panel, DWORD id, int custom, uint32_t color)
{
    WallAdd("highlight panel=" + Num(WallPanelId(panel)) + " id=" + Num(id) + " custom=" + Num(custom)
        + " color=" + Num(color));
}

void __cdecl WallRecordHighlightLabelOurs(void* panel, DWORD id, int custom, uint32_t color)
{
    WallLogHighlight(panel, id, custom, color);
}

void __fastcall WallRecordHighlightLabelOriginal(void* self, void* edx, void* panel, DWORD id, int custom,
    uint32_t color)
{
    (void)self;
    (void)edx;
    WallLogHighlight(panel, id, custom, color);
}

void WallLogText(void* pText, const char* format, va_list* args)
{
    char buffer[512];
    buffer[0] = '\0';
    if (format != nullptr) {
        std::vsnprintf(buffer, sizeof(buffer), format, *args);
    }
    WallAdd(std::string("text=") + std::to_string(WallSelfTag(pText)) + " s=" + buffer);
}

void __cdecl WallRecordUpdateTextOurs(void* pText, const char* format, ...)
{
    va_list args;
    va_start(args, format);
    WallLogText(pText, format, &args);
    va_end(args);
}

void __cdecl WallRecordUpdateTextOriginal(void* self, void* pText, const char* format, ...)
{
    (void)self;
    va_list args;
    va_start(args, format);
    WallLogText(pText, format, &args);
    va_end(args);
}

void __cdecl WallRecordUpdateTextForceColor(void* pText, uint32_t color, const char* format, ...)
{
    char buffer[512];
    buffer[0] = '\0';
    if (format != nullptr) {
        va_list args;
        va_start(args, format);
        std::vsnprintf(buffer, sizeof(buffer), format, args);
        va_end(args);
    }
    WallAdd(std::string("textColor=") + std::to_string(WallSelfTag(pText)) + " color=" + Num(color)
        + " s=" + buffer);
}

void __fastcall WallRecordUpdateHelp(void*, void*, DWORD panelId, DWORD textId, DWORD strId)
{
    WallAdd("help panel=" + Num(panelId) + " text=" + Num(textId) + " str=" + Num(strId));
}

void __fastcall WallRecordUpdatePopupPanel(void*, void*, DWORD panelId, void* sprite)
{
    WallAdd("popup panel=" + Num(panelId) + " sprite=" + (sprite == g_wallSprite ? "1" : "0"));
}

void __fastcall WallRecordSub5F8C90(void* self, void* edx, int arg)
{
    (void)edx;
    WallAdd(std::string("sub5F8C90 self=") + (self == g_wallControl ? "1" : "0") + " arg=" + Num(arg));
}

void __fastcall WallRecordSub5F91F0(void* self, void* edx, int arg)
{
    (void)edx;
    WallAdd(std::string("sub5F91F0 self=") + (self == g_wallControl ? "1" : "0") + " arg=" + Num(arg));
}

void __fastcall WallRecordUpdateMainPanel(void* self, void* edx, int changed)
{
    (void)edx;
    WallAdd(std::string("mainPanel self=") + (self == g_wallControl ? "1" : "0") + " changed=" + Num(changed));
}

void __fastcall WallRecordSetTopString(void* self, void* edx, void* position)
{
    (void)edx;
    WallAdd(std::string("setTop self=") + std::to_string(WallSelfTag(self)) + " head="
        + (position == g_wallListNode ? "1" : "0") + " null=" + (position == nullptr ? "1" : "0"));
}

void __fastcall WallRecordRemoveAll(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("removeAll self=") + std::to_string(WallSelfTag(self)));
}

uint8_t __fastcall WallRecordTlkFetch(void*, void*, DWORD id, void*)
{
    WallAdd("fetch " + Num(id));
    return 1;
}

int32_t __fastcall WallRecordBaseDown(void* self, void* edx, int32_t x, int32_t y)
{
    (void)edx;
    WallAdd(std::string("baseDown self=") + (self == g_wallControl ? "1" : "0") + " x=" + Num(x)
        + " y=" + Num(y));
    return 1;
}

void __fastcall WallRecord3StateClick(void* self, void* edx, int32_t x, int32_t y)
{
    (void)edx;
    (void)x;
    (void)y;
    WallAdd(std::string("click3State self=") + (self == g_wallControl ? "1" : "0"));
}

void* __fastcall WallRecordOriginalMapOperator(void*, void*, const char* key)
{
    void* slot = reinterpret_cast<OriginalNewFn>(kOriginalNew)(4);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(slot, nullptr, "");
    g_wallTokenSlots.push_back(key != nullptr ? key : "");
    g_wallTokenSlots.push_back(std::to_string(reinterpret_cast<uintptr_t>(slot)));
    return slot;
}

std::string WallReadOriginalSlot(const std::vector<std::string>& slots, const char* key)
{
    for (size_t i = 0; i + 1 < slots.size(); i += 2) {
        if (slots[i] == key) {
            const uint8_t* member = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(std::stoull(slots[i + 1])));
            const char* data = *reinterpret_cast<const char* const*>(member);
            if (data == nullptr) {
                return "";
            }
            int32_t length = 0;
            std::memcpy(&length, data - 8, 4);
            return length > 0 ? std::string(data, static_cast<size_t>(length)) : std::string();
        }
    }
    return "<missing>";
}

std::string WallReadOurToken(CTlkTable& table, const char* key)
{
    CString value;
    if (!table.m_mapTokens.Lookup(CString(key), value)) {
        return "<missing>";
    }
    return std::string(static_cast<const char*>(value));
}

__declspec(noinline) void ProbeWallUpdateLabel(CUIPanel* panel, DWORD id)
{
    CBaldurEngine::UpdateLabel(panel, id, "%s", "x");
    g_wallProbeSink = 1;
}

__declspec(noinline) void ProbeWallHighlightLabel(CUIPanel* panel, DWORD id, BOOL custom, COLORREF color)
{
    CBaldurEngine::HighlightLabel(panel, id, custom, color);
    g_wallProbeSink = 2;
}

__declspec(noinline) void ProbeWallUpdateText(CUIControlTextDisplay* pText, const char* format)
{
    CBaldurEngine::UpdateText(pText, format, "x");
    g_wallProbeSink = 3;
}

__declspec(noinline) void ProbeWallUpdateHelp(CScreenCharacter* self, DWORD panelId, DWORD textId, DWORD strId)
{
    self->UpdateHelp(panelId, textId, strId);
    g_wallProbeSink = 5;
}

__declspec(noinline) void ProbeWallUpdatePopupPanel(CScreenCharacter* self, DWORD panelId, CGameSprite* sprite)
{
    self->UpdatePopupPanel(panelId, sprite);
    g_wallProbeSink = 6;
}

__declspec(noinline) void ProbeWallSub5F8C90(CScreenCharacter* self, int arg)
{
    self->sub_5F8C90(arg);
    g_wallProbeSink = 7;
}

__declspec(noinline) void ProbeWallSub5F91F0(CScreenCharacter* self, int arg)
{
    self->sub_5F91F0(arg);
    g_wallProbeSink = 8;
}

__declspec(noinline) void ProbeWallUpdateMainPanel(CScreenCharacter* self, BOOL changed)
{
    self->UpdateMainPanel(changed);
    g_wallProbeSink = 9;
}

__declspec(noinline) void ProbeWallSetEnabled(CUIControlButton* self, BOOL enabled)
{
    self->SetEnabled(enabled);
    g_wallProbeSink = 10;
}

__declspec(noinline) void ProbeWallSetTopString(CUIControlTextDisplay* self, POSITION position)
{
    self->SetTopString(position);
    g_wallProbeSink = 11;
}

__declspec(noinline) void ProbeWallRemoveAll(CUIControlTextDisplay* self)
{
    self->RemoveAll();
    g_wallProbeSink = 12;
}

__declspec(noinline) void ProbeWallTlkFetch(CTlkTable* self, DWORD id, STR_RES* strRes)
{
    self->Fetch(id, *strRes);
    g_wallProbeSink = 13;
}

__declspec(noinline) int32_t ProbeWallBaseDown(CUIControlButtonPlusMinus* self, int32_t x, int32_t y)
{
    const int32_t result = self->CUIControlButtonPlusMinus::OnLButtonDown(CPoint(x, y));
    g_wallProbeSink = 15;
    return result;
}

__declspec(noinline) void ProbeWall3StateClick(CUIControlButton3State* self, int32_t x, int32_t y)
{
    self->CUIControlButton3State::OnLButtonClick(CPoint(x, y));
    g_wallProbeSink = 16;
}

uintptr_t WallOurAddress(const void* probe)
{
    return oracle_test::ResolveProbeCall(probe);
}

constexpr uintptr_t kOrigUpdateLabel = 0x427FE0;
constexpr uintptr_t kOrigHighlightLabel = 0x428130;
constexpr uintptr_t kOrigUpdateText = 0x427C20;
constexpr uintptr_t kOrigUpdateTextForceColor = 0x427EA0;
constexpr uintptr_t kOrigUpdateHelp = 0x5E6840;
constexpr uintptr_t kOrigUpdatePopupPanel = 0x5E0B20;
constexpr uintptr_t kOrigSetEnabled = 0x4D57C0;
constexpr uintptr_t kOrigRemoveAll = 0x4E2B50;
constexpr uintptr_t kOrigTlkFetch = 0x7941D0;
constexpr uintptr_t kOrigSetTopString = 0x4E3CA0;
constexpr uintptr_t kOrigMapOperator = 0x7FC1A5;
constexpr uintptr_t kOrigBaseDown = 0x4E6520;
constexpr uintptr_t kOrigClick3State = 0x4D5B00;
constexpr uintptr_t kOrigSub5F8C90 = 0x5F8C90;
constexpr uintptr_t kOrigSub5F91F0 = 0x5F91F0;
constexpr uintptr_t kOrigUpdateMainPanel = 0x5DBDE0;
constexpr uintptr_t kOrigResetAbilitiesPanel = 0x5D97B0;
constexpr uintptr_t kOrigResetFeatsPanel = 0x5DA200;
constexpr uintptr_t kOrigResetSkillsPanel = 0x5F7850;
constexpr uintptr_t kOrigSpecializationClick = 0x5ED6F0;
constexpr uintptr_t kOrigHatedRaceClick = 0x5EE930;
constexpr uintptr_t kOrigFeatsHotArea = 0x5F6830;
constexpr uintptr_t kOrigFeatsPlusMinusDown = 0x5F6EA0;
constexpr uintptr_t kOrigSkillsHotArea = 0x5F88D0;
constexpr uintptr_t kOrigSkillsPlusMinusDown = 0x5F84E0;
constexpr uintptr_t kOrigClassSelectionClick = 0x5EB5E0;
constexpr uintptr_t kOrigInfoFolderClick = 0x5F8B50;
constexpr uintptr_t kOrigInfoHotAreaClick = 0x5F8C10;
constexpr uintptr_t kOrigResetErrorPanel = 0x5E71A0;

// FEATS and SKILLS 2DA fixtures. FEATS has 40 rows (ids 10..49, names and
// descriptions as strref numbers); SKILLS has 40 rows (ids 0..39) and
// SKILLCOST an 11-class x 40-skill cost grid of 0/1/2 values.
struct WallFeatTable {
    std::vector<std::string> cols;
    std::vector<std::string> rows;
    std::vector<std::string> cells;
    std::string text;
};

struct WallSkillTables {
    std::vector<std::string> skillCols;
    std::vector<std::string> skillRows;
    std::vector<std::string> skillCells;
    std::string skillText;
    std::vector<std::string> costCols;
    std::vector<std::string> costRows;
    std::vector<std::string> costCells;
    std::string costText;
};

WallFeatTable BuildWallFeatTable()
{
    WallFeatTable t;
    t.cols = { "ID", "NAME", "DESC" };
    for (int r = 0; r < 40; r++) {
        t.rows.push_back("F" + std::to_string(r));
        t.cells.push_back(std::to_string(10 + r));
        t.cells.push_back(std::to_string(1000 + r));
        t.cells.push_back(std::to_string(2000 + r));
    }
    t.text = TableText(t.cols, t.rows, t.cells, "0");
    return t;
}

WallSkillTables BuildWallSkillTables()
{
    WallSkillTables t;
    t.skillCols = { "ID", "NAME", "DESC" };
    for (int r = 0; r < 40; r++) {
        t.skillRows.push_back("S" + std::to_string(r));
        t.skillCells.push_back(std::to_string(r));
        t.skillCells.push_back(std::to_string(3000 + r));
        t.skillCells.push_back(std::to_string(4000 + r));
    }
    t.skillText = TableText(t.skillCols, t.skillRows, t.skillCells, "0");

    for (int c = 0; c < 11; c++) {
        t.costCols.push_back("C" + std::to_string(c));
    }
    for (int r = 0; r < 40; r++) {
        t.costRows.push_back("S" + std::to_string(r));
        for (int c = 0; c < 11; c++) {
            t.costCells.push_back(std::to_string((r + c) % 3));
        }
    }
    t.costText = TableText(t.costCols, t.costRows, t.costCells, "0");
    return t;
}

void InstallWallFeatsOriginal(uint8_t* game, const WallFeatTable& t)
{
    FillOriginalC2DArray(game + kRuleFeatsOffset, t.cols, t.rows, t.cells, "0");
}

void InstallWallFeatsOurs(CInfGame* game, const WallFeatTable& t)
{
    new (&game->m_ruleTables.m_tFeats) C2DArray();
    game->m_ruleTables.m_tFeats.LoadText(CString(t.text.c_str()));
}

void InstallWallSkillsOriginal(uint8_t* game, const WallSkillTables& t)
{
    FillOriginalC2DArray(game + 0xD0, t.skillCols, t.skillRows, t.skillCells, "0");
    FillOriginalC2DArray(game + kRuleSkillCostsOffset, t.costCols, t.costRows, t.costCells, "0");
}

void InstallWallSkillsOurs(CInfGame* game, const WallSkillTables& t)
{
    new (&game->m_ruleTables.m_tSkills) C2DArray();
    game->m_ruleTables.m_tSkills.LoadText(CString(t.skillText.c_str()));
    new (&game->m_ruleTables.m_tSkillCosts) C2DArray();
    game->m_ruleTables.m_tSkillCosts.LoadText(CString(t.costText.c_str()));
}

uint8_t* WallMakeControl(uint32_t id, uint8_t* panel, int active, int mouse)
{
    auto* control = new uint8_t[0x180]();
    Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
    Put<uint32_t>(control + kControlIdOffset, id);
    Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
    Put<uint8_t>(control + kControlActiveOffset, active != 0 ? 1 : 0);
    Put<uint8_t>(control + kControlMouseButtonsOffset, static_cast<uint8_t>(mouse));
    return control;
}

uint8_t* WallMakePanel(uint32_t id, const std::vector<uint8_t*>& controls)
{
    uint8_t* panel = MakePanelBlock(id);
    std::vector<const uint8_t*> raw(controls.begin(), controls.end());
    PutListObject(panel + 4, raw.data(), raw.size());
    return panel;
}

void WallAttachOriginalPanels(uint8_t* screen, const std::vector<uint8_t*>& panels)
{
    std::vector<const uint8_t*> raw(panels.begin(), panels.end());
    PutListObject(screen + 0x30 + kManagerPanels, raw.data(), raw.size());
    Put<uint32_t>(screen + 0x30 + 4, 1);
}

void WallAttachOursPanels(CScreenCharacter* screen, const std::vector<uint8_t*>& panels)
{
    std::vector<const uint8_t*> raw(panels.begin(), panels.end());
    PutListObject(reinterpret_cast<uint8_t*>(&screen->m_cUIManager) + kManagerPanels, raw.data(), raw.size());
    screen->m_cUIManager.m_bInitialized = TRUE;
}

void WallSetOriginalPopup(uint8_t* screen, uint8_t* panel)
{
    uint8_t* node = OriginalBlock(kListNodeBlock);
    Put<uint32_t>(node + kNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
    Put<uint32_t>(screen + kPopupStackOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
}

void WallInitOursArray(CInfGame* game, CGameSprite* sprite, LONG id)
{
    InitOurObjectArray(game, sprite, id);
    game->m_nCharacters = 1;
    game->m_characterPortraits[0] = id;
}

void WallInitOriginalArray(uint8_t* game, uint8_t* entries, uint8_t* sprite, LONG id)
{
    InitOriginalObjectArray(game, entries, sprite, id);
    Put<int16_t>(game + kNumCharactersOffset, 1);
    Put<int32_t>(game + kCharacterPortraitsOffset, id);
}

void WallCompareLog(CaseContext& ctx, const std::vector<std::string>& original,
    const std::vector<std::string>& ours)
{
    oracle::Compare(ctx, static_cast<int32_t>(original.size()), static_cast<int32_t>(ours.size()));
    const size_t shared = original.size() < ours.size() ? original.size() : ours.size();
    for (size_t i = 0; i < shared; i++) {
        oracle::Compare(ctx, original[i], ours[i]);
    }
}

// ---------------------------------------------------------------------------
// 0x5ED6F0 CUIControlButtonCharacterSpecializationSelection::OnLButtonClick

void WallSpecializationClickCase(CaseContext& ctx)
{
    struct Arm {
        BYTE nClass;
        DWORD buttonId;
        DWORD panelId;
        DWORD oldSpecialization;
    };
    std::vector<Arm> arms;
    for (DWORD id = 2; id <= 10; id++) {
        arms.push_back({ CAIOBJECTTYPE_C_WIZARD, id, 6, 0 });
        arms.push_back({ CAIOBJECTTYPE_C_CLERIC, id, 6, 0 });
    }
    for (DWORD id = 2; id <= 4; id++) {
        arms.push_back({ CAIOBJECTTYPE_C_PALADIN, id, 6, 0 });
        arms.push_back({ CAIOBJECTTYPE_C_MONK, id, 6, 0 });
    }
    for (DWORD old : { 0x00000000u, 0xFFFF1234u, 0x00008000u }) {
        arms.push_back({ CAIOBJECTTYPE_C_WIZARD, 2, 6, old });
        arms.push_back({ CAIOBJECTTYPE_C_CLERIC, 9, 6, old });
    }
    for (const Arm& arm : arms) {
        ctx.SetInputs("class " + Num(arm.nClass) + ", button " + Num(arm.buttonId) + ", old spec " + Num(arm.oldSpecialization));
        uint32_t originalSpec = 0;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 1);
            Put<uint8_t>(engine.screen + kClassOffset, arm.nClass);
            Put<uint32_t>(engine.screen + 0x77C, arm.oldSpecialization);
            Put<uint32_t>(engine.screen + kSpecializationOffset, 0xDEADBEEFu);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            uint8_t* panel = MakePanelBlock(arm.panelId);
            uint8_t* control = new uint8_t[0x700]();
            Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
            Put<uint32_t>(control + kControlIdOffset, arm.buttonId);
            Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            g_wallSprite = sprite;
            g_wallControl = control;
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            oracle_test::EntryPatch popupPatch(kOrigUpdatePopupPanel, reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
            oracle_test::EntryPatch clickPatch(kOrigClick3State, reinterpret_cast<const void*>(&WallRecord3StateClick));
            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOrigSpecializationClick)(
                control, nullptr, 0, 0);
            std::memcpy(&originalSpec, engine.screen + kSpecializationOffset, 4);
            originalLog = g_wallLog;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        auto* oursSprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        WallInitOursArray(our.Game(), oursSprite, 1);
        our.Screen()->m_nClass = arm.nClass;
        our.Screen()->field_77C = arm.oldSpecialization;
        our.Screen()->m_nSpecialization = 0xDEADBEEFu;
        our.Screen()->m_nSelectedCharacter = 0;
        uint8_t* panel = MakePanelBlock(arm.panelId);
        uint8_t* control = new uint8_t[0x700]();
        Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
        Put<uint32_t>(control + kControlIdOffset, arm.buttonId);
        Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        g_wallSprite = oursSprite;
        g_wallControl = control;
        g_wallLog.clear();
        oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
            reinterpret_cast<const void*>(&WallRecordUpdateHelp));
        oracle_test::EntryPatch popupPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdatePopupPanel)),
            reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
        oracle_test::EntryPatch clickPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWall3StateClick)),
            reinterpret_cast<const void*>(&WallRecord3StateClick));
        reinterpret_cast<CUIControlButtonCharacterSpecializationSelection*>(control)
            ->CUIControlButtonCharacterSpecializationSelection::OnLButtonClick(CPoint(0, 0));
        const std::vector<std::string> oursLog = g_wallLog;
        const uint32_t oursSpec = our.Screen()->m_nSpecialization;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalSpec, oursSpec);
        WallCompareLog(ctx, originalLog, oursLog);
    }
}

// ---------------------------------------------------------------------------
// 0x5EE930 CUIControlButtonCharacterHatedRaceSelection::OnLButtonClick

void WallHatedRaceClickCase(CaseContext& ctx)
{
    const BYTE hatedRaceValues[16] = {
        CAIOBJECTTYPE_R_OGRE,
        CAIOBJECTTYPE_R_WYVERN,
        CAIOBJECTTYPE_R_GIANT,
        CAIOBJECTTYPE_R_GOBLIN,
        CAIOBJECTTYPE_R_LIZARDMAN,
        CAIOBJECTTYPE_R_ORC,
        CAIOBJECTTYPE_R_SALAMANDER,
        CAIOBJECTTYPE_R_TROLL,
        CAIOBJECTTYPE_R_UMBERHULK,
        CAIOBJECTTYPE_R_UNDEAD,
        CAIOBJECTTYPE_R_YUANTI,
        CAIOBJECTTYPE_R_HARPY,
        CAIOBJECTTYPE_R_BUGBEAR,
        CAIOBJECTTYPE_R_HOOK_HORROR,
        CAIOBJECTTYPE_R_DRIDER,
        CAIOBJECTTYPE_R_SHAPESHIFTER,
    };
    struct Arm {
        int topHatedRace;
        DWORD buttonId;
        int hatedRaceIndex;
        DWORD panelId;
    };
    const Arm arms[] = {
        { 0, 22, 0, 16 },
        { 0, 23, 1, 16 },
        { 0, 25, 2, 16 },
        { 0, 27, 3, 16 },
        { 8, 22, 4, 16 },
        { 8, 27, 5, 16 },
        { 10, 22, 0, 16 },
        { 10, 27, 1, 16 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("top " + Num(arm.topHatedRace) + ", button " + Num(arm.buttonId) + ", index "
            + Num(arm.hatedRaceIndex));
        uint8_t originalFavored = 0xAA;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 1);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            Put<int32_t>(engine.screen + 0x7F6, arm.topHatedRace);
            Put<int32_t>(engine.screen + 0x17A0, arm.hatedRaceIndex);
            std::memcpy(engine.screen + 0x7E6, hatedRaceValues, sizeof(hatedRaceValues));
            Put<uint8_t>(sprite + kSpriteBaseStats + 0x253 + arm.hatedRaceIndex, 0xAA);
            uint8_t* panel = MakePanelBlock(arm.panelId);
            uint8_t* control = new uint8_t[0x700]();
            Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
            Put<uint32_t>(control + kControlIdOffset, arm.buttonId);
            Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            g_wallSprite = sprite;
            g_wallControl = control;
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            oracle_test::EntryPatch popupPatch(kOrigUpdatePopupPanel, reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOrigHatedRaceClick)(
                control, nullptr, 0, 0);
            originalFavored = sprite[kSpriteBaseStats + 0x253 + arm.hatedRaceIndex];
            originalLog = g_wallLog;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        auto* oursSprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        WallInitOursArray(our.Game(), oursSprite, 1);
        our.Screen()->m_nSelectedCharacter = 0;
        our.Screen()->m_nTopHatedRace = arm.topHatedRace;
        our.Screen()->m_nHatedRaceIndex = arm.hatedRaceIndex;
        std::memcpy(our.Screen()->m_hatedRaces, hatedRaceValues, sizeof(hatedRaceValues));
        oursSprite->m_baseStats.m_favoredEnemies[arm.hatedRaceIndex] = static_cast<BYTE>(0xAA);
        uint8_t* panel = MakePanelBlock(arm.panelId);
        uint8_t* control = new uint8_t[0x700]();
        Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
        Put<uint32_t>(control + kControlIdOffset, arm.buttonId);
        Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        g_wallSprite = oursSprite;
        g_wallControl = control;
        g_wallLog.clear();
        oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
            reinterpret_cast<const void*>(&WallRecordUpdateHelp));
        oracle_test::EntryPatch popupPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdatePopupPanel)),
            reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
        reinterpret_cast<CUIControlButtonCharacterHatedRaceSelection*>(control)
            ->CUIControlButtonCharacterHatedRaceSelection::OnLButtonClick(CPoint(0, 0));
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int32_t>(originalFavored),
            static_cast<int32_t>(oursSprite->m_baseStats.m_favoredEnemies[arm.hatedRaceIndex]));
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// ---------------------------------------------------------------------------
// 0x5F8C10 CUIControlCharacterHotArea778ED0::OnHotAreaClick

void WallInformationHotAreaCase(CaseContext& ctx)
{
    struct Arm {
        DWORD id;
        int folder;
        int helpPos;
    };
    const DWORD ids[] = { 27, 28, 30, 37, 71, 72, 76, 81, 0, 26, 38, 70, 82 };
    for (DWORD id : ids) {
        for (int top : { 0, 3 }) {
            Arm arm = { id, (id >= 27 && id <= 37) ? static_cast<int>(id - 27) : 0, top };
            ctx.SetInputs("id " + Num(id) + ", top " + Num(top));
            std::vector<std::string> originalLog;
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                uint8_t* control = new uint8_t[0x180]();
                Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
                Put<uint32_t>(control + kControlIdOffset, arm.id);
                Put<int32_t>(engine.screen + 0x1852, arm.helpPos);
                Put<int32_t>(engine.screen + 0x1846, 0);
                g_wallControl = engine.screen;
                g_wallSprite = nullptr;
                g_wallLog.clear();
                oracle_test::EntryPatch sub1Patch(kOrigSub5F8C90, reinterpret_cast<const void*>(&WallRecordSub5F8C90));
                oracle_test::EntryPatch sub2Patch(kOrigSub5F91F0, reinterpret_cast<const void*>(&WallRecordSub5F91F0));
                oracle_test::EntryPatch popupPatch(kOrigUpdatePopupPanel, reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOrigInfoHotAreaClick)(control, nullptr, 0, 0);
                originalLog = g_wallLog;
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            uint8_t* control = new uint8_t[0x180]();
            Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
            Put<uint32_t>(control + kControlIdOffset, arm.id);
            our.Screen()->field_1852 = arm.helpPos;
            our.Screen()->field_1846 = 0;
            g_wallControl = our.Screen();
            g_wallSprite = nullptr;
            g_wallLog.clear();
            oracle_test::EntryPatch sub1Patch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSub5F8C90)),
                reinterpret_cast<const void*>(&WallRecordSub5F8C90));
            oracle_test::EntryPatch sub2Patch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSub5F91F0)),
                reinterpret_cast<const void*>(&WallRecordSub5F91F0));
            oracle_test::EntryPatch popupPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdatePopupPanel)),
                reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
            reinterpret_cast<CUIControlCharacterHotArea778ED0*>(control)->CUIControlCharacterHotArea778ED0::OnHotAreaClick(
                CPoint(0, 0));
            const std::vector<std::string> oursLog = g_wallLog;
            ctx.CountInputs(1);
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5F6830 CUIControlButtonCharacterFeatsHotArea::OnHotAreaClick
// 0x5F88D0 CUIControlButtonCharacterSkillsHotArea::OnHotAreaClick
// 0x5F6EA0 CUIControlButtonCharacterFeatsPlusMinus::OnLButtonDown
// 0x5F84E0 CUIControlButtonCharacterSkillsPlusMinus::OnLButtonDown

void WallFeatsHotAreaCase(CaseContext& ctx)
{
    const WallFeatTable feats = BuildWallFeatTable();
    for (DWORD id = 93; id <= 101; id++) {
        for (int topFeat : { 0, 1, 3, 7, 31 }) {
            ctx.SetInputs("feats hot area id " + Num(id) + ", top feat " + Num(topFeat));
            std::vector<std::string> originalLog;
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                InstallWallFeatsOriginal(engine.game, feats);
                Put<int16_t>(engine.screen + kCharTopFeatOffset, static_cast<int16_t>(topFeat));
                uint8_t* panel = MakePanelBlock(56);
                uint8_t* control = new uint8_t[0x180]();
                Put<uint32_t>(control + kControlIdOffset, id);
                Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
                g_wallLog.clear();
                oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOrigFeatsHotArea)(control, nullptr, 0, 0);
                originalLog = g_wallLog;
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            InstallWallFeatsOurs(our.Game(), feats);
            our.Screen()->m_nTopFeat = static_cast<SHORT>(topFeat);
            uint8_t* panel = MakePanelBlock(56);
            uint8_t* control = new uint8_t[0x180]();
            Put<uint32_t>(control + kControlIdOffset, id);
            Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
                reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            reinterpret_cast<CUIControlButtonCharacterFeatsHotArea*>(control)
                ->CUIControlButtonCharacterFeatsHotArea::OnHotAreaClick(CPoint(0, 0));
            const std::vector<std::string> oursLog = g_wallLog;
            ctx.CountInputs(1);
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

void WallSkillsHotAreaCase(CaseContext& ctx)
{
    const WallSkillTables skills = BuildWallSkillTables();
    for (DWORD id = 93; id <= 101; id++) {
        for (int topSkill : { 0, 1, 3, 7, 31 }) {
            ctx.SetInputs("skills hot area id " + Num(id) + ", top skill " + Num(topSkill));
            std::vector<std::string> originalLog;
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                InstallWallSkillsOriginal(engine.game, skills);
                Put<int16_t>(engine.screen + kCharTopSkillOffset, static_cast<int16_t>(topSkill));
                uint8_t* panel = MakePanelBlock(55);
                uint8_t* control = new uint8_t[0x180]();
                Put<uint32_t>(control + kControlIdOffset, id);
                Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
                g_wallLog.clear();
                oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOrigSkillsHotArea)(control, nullptr, 0, 0);
                originalLog = g_wallLog;
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            InstallWallSkillsOurs(our.Game(), skills);
            our.Screen()->m_nTopSkill = static_cast<SHORT>(topSkill);
            uint8_t* panel = MakePanelBlock(55);
            uint8_t* control = new uint8_t[0x180]();
            Put<uint32_t>(control + kControlIdOffset, id);
            Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
                reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            reinterpret_cast<CUIControlButtonCharacterSkillsHotArea*>(control)
                ->CUIControlButtonCharacterSkillsHotArea::OnHotAreaClick(CPoint(0, 0));
            const std::vector<std::string> oursLog = g_wallLog;
            ctx.CountInputs(1);
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

void WallFeatsPlusMinusDownCase(CaseContext& ctx)
{
    const WallFeatTable feats = BuildWallFeatTable();
    for (DWORD id = 14; id <= 31; id++) {
        for (int active : { 0, 1 }) {
            for (int mouse : { 0, 1, 2, 3 }) {
                for (int topFeat : { 0, 7, 31 }) {
                    ctx.SetInputs("feats +/- id " + Num(id) + ", active " + Num(active) + ", mouse " + Num(mouse)
                        + ", top " + Num(topFeat));
                    int32_t originalResult = 0;
                    std::vector<std::string> originalLog;
                    ctx.CallOriginal([&] {
                        const OriginalEngine engine = BuildOriginalEngine();
                        InstallWallFeatsOriginal(engine.game, feats);
                        Put<int16_t>(engine.screen + kCharTopFeatOffset, static_cast<int16_t>(topFeat));
                        uint8_t* panel = MakePanelBlock(56);
                        uint8_t* control = WallMakeControl(id, panel, active, mouse);
                        g_wallControl = control;
                        g_wallLog.clear();
                        oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
                        oracle_test::EntryPatch basePatch(kOrigBaseDown, reinterpret_cast<const void*>(&WallRecordBaseDown));
                        originalResult = reinterpret_cast<int32_t(__fastcall*)(void*, void*, int32_t, int32_t)>(
                            kOrigFeatsPlusMinusDown)(control, nullptr, 0, 0);
                        originalLog = g_wallLog;
                    });

                    const OurEngine our = BuildOurEngine();
                    g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
                    InstallWallFeatsOurs(our.Game(), feats);
                    our.Screen()->m_nTopFeat = static_cast<SHORT>(topFeat);
                    uint8_t* panel = MakePanelBlock(56);
                    uint8_t* control = WallMakeControl(id, panel, active, mouse);
                    g_wallControl = control;
                    g_wallLog.clear();
                    oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
                        reinterpret_cast<const void*>(&WallRecordUpdateHelp));
                    oracle_test::EntryPatch basePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallBaseDown)),
                        reinterpret_cast<const void*>(&WallRecordBaseDown));
                    const int32_t oursResult = reinterpret_cast<CUIControlButtonCharacterFeatsPlusMinus*>(control)
                                                   ->CUIControlButtonCharacterFeatsPlusMinus::OnLButtonDown(CPoint(0, 0))
                        ? 1
                        : 0;
                    const std::vector<std::string> oursLog = g_wallLog;
                    ctx.CountInputs(1);
                    oracle::Compare(ctx, originalResult, oursResult);
                    WallCompareLog(ctx, originalLog, oursLog);
                    g_pBaldurChitin = nullptr;
                    g_pChitin = nullptr;
                }
            }
        }
    }
}

void WallSkillsPlusMinusDownCase(CaseContext& ctx)
{
    const WallSkillTables skills = BuildWallSkillTables();
    for (DWORD id = 14; id <= 31; id++) {
        for (int active : { 0, 1 }) {
            for (int mouse : { 0, 1, 2, 3 }) {
                for (int topSkill : { 0, 7, 31 }) {
                    ctx.SetInputs("skills +/- id " + Num(id) + ", active " + Num(active) + ", mouse " + Num(mouse)
                        + ", top " + Num(topSkill));
                    int32_t originalResult = 0;
                    std::vector<std::string> originalLog;
                    ctx.CallOriginal([&] {
                        const OriginalEngine engine = BuildOriginalEngine();
                        InstallWallSkillsOriginal(engine.game, skills);
                        Put<int16_t>(engine.screen + kCharTopSkillOffset, static_cast<int16_t>(topSkill));
                        uint8_t* panel = MakePanelBlock(55);
                        uint8_t* control = WallMakeControl(id, panel, active, mouse);
                        g_wallControl = control;
                        g_wallLog.clear();
                        oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
                        oracle_test::EntryPatch basePatch(kOrigBaseDown, reinterpret_cast<const void*>(&WallRecordBaseDown));
                        originalResult = reinterpret_cast<int32_t(__fastcall*)(void*, void*, int32_t, int32_t)>(
                            kOrigSkillsPlusMinusDown)(control, nullptr, 0, 0);
                        originalLog = g_wallLog;
                    });

                    const OurEngine our = BuildOurEngine();
                    g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
                    InstallWallSkillsOurs(our.Game(), skills);
                    our.Screen()->m_nTopSkill = static_cast<SHORT>(topSkill);
                    uint8_t* panel = MakePanelBlock(55);
                    uint8_t* control = WallMakeControl(id, panel, active, mouse);
                    g_wallControl = control;
                    g_wallLog.clear();
                    oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
                        reinterpret_cast<const void*>(&WallRecordUpdateHelp));
                    oracle_test::EntryPatch basePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallBaseDown)),
                        reinterpret_cast<const void*>(&WallRecordBaseDown));
                    const int32_t oursResult = reinterpret_cast<CUIControlButtonCharacterSkillsPlusMinus*>(control)
                                                   ->CUIControlButtonCharacterSkillsPlusMinus::OnLButtonDown(CPoint(0, 0))
                        ? 1
                        : 0;
                    const std::vector<std::string> oursLog = g_wallLog;
                    ctx.CountInputs(1);
                    oracle::Compare(ctx, originalResult, oursResult);
                    WallCompareLog(ctx, originalLog, oursLog);
                    g_pBaldurChitin = nullptr;
                    g_pChitin = nullptr;
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5D97B0 CScreenCharacter::ResetAbilitiesPanel (a2 == 0 tail)

void WallResetAbilitiesPanelCase(CaseContext& ctx)
{
    for (int a2 : { 0 }) {
        ctx.SetInputs("a2 " + Num(a2));
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* panel = MakePanelBlock(7);
            std::vector<uint8_t*> panels = { panel };
            WallAttachOriginalPanels(engine.screen, panels);
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            reinterpret_cast<void(__fastcall*)(void*, void*, void*, int32_t)>(kOrigResetAbilitiesPanel)(
                engine.screen, nullptr, sprite, a2);
            originalLog = g_wallLog;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        uint8_t* panel = MakePanelBlock(7);
        std::vector<uint8_t*> panels = { panel };
        WallAttachOursPanels(our.Screen(), panels);
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        g_wallLog.clear();
        oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
            reinterpret_cast<const void*>(&WallRecordUpdateHelp));
        our.Screen()->ResetAbilitiesPanel(sprite, a2);
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// ---------------------------------------------------------------------------
// 0x5DA200 CScreenCharacter::ResetFeatsPanel (a3 == 0 arm)
// 0x5F7850 CScreenCharacter::ResetSkillsPanel (a3 == 0 arm)

void WallResetFeatsPanelCase(CaseContext& ctx)
{
    const WallFeatTable feats = BuildWallFeatTable();
    for (int extraFeats : { -2, 0, 5 }) {
        ctx.SetInputs("a3 0, extra feats " + Num(extraFeats));
        std::vector<std::string> originalLog;
        std::string originalToken;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            InstallWallFeatsOriginal(engine.game, feats);
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            Put<int32_t>(engine.screen + kCharExtraFeatsOffset, extraFeats);
            uint8_t* panel = MakePanelBlock(56);
            std::vector<uint8_t*> controls;
            for (DWORD id = 14; id <= 31; id++) {
                controls.push_back(WallMakeControl(id, panel, 0, 0));
            }
            std::vector<const uint8_t*> raw(controls.begin(), controls.end());
            PutListObject(panel + 4, raw.data(), raw.size());
            g_wallTokenSlots.clear();
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
            oracle_test::EntryPatch mapPatch(kOrigMapOperator, reinterpret_cast<const void*>(&WallRecordOriginalMapOperator));
            reinterpret_cast<void(__fastcall*)(void*, void*, void*, void*, int32_t)>(kOrigResetFeatsPanel)(
                engine.screen, nullptr, panel, sprite, 0);
            originalLog = g_wallLog;
            originalToken = WallReadOriginalSlot(g_wallTokenSlots, "number");
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        new (&our.Chitin()->m_cTlkTable) CTlkTable();
        InstallWallFeatsOurs(our.Game(), feats);
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        our.Screen()->m_nExtraFeats = extraFeats;
        uint8_t* panel = MakePanelBlock(56);
        std::vector<uint8_t*> controls;
        for (DWORD id = 14; id <= 31; id++) {
            controls.push_back(WallMakeControl(id, panel, 0, 0));
        }
        std::vector<const uint8_t*> raw(controls.begin(), controls.end());
        PutListObject(panel + 4, raw.data(), raw.size());
        g_wallLog.clear();
        oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
            reinterpret_cast<const void*>(&WallRecordUpdateHelp));
        oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
            reinterpret_cast<const void*>(&WallRecordSetEnabled));
        our.Screen()->ResetFeatsPanel(reinterpret_cast<CUIPanel*>(panel), sprite, 0);
        const std::vector<std::string> oursLog = g_wallLog;
        const std::string oursToken = WallReadOurToken(our.Chitin()->m_cTlkTable, "number");
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalToken, oursToken);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

void WallResetSkillsPanelCase(CaseContext& ctx)
{
    const WallSkillTables skills = BuildWallSkillTables();
    for (int points : { -1, 0, 3 }) {
        for (BYTE nClass : { static_cast<BYTE>(CAIOBJECTTYPE_C_BARBARIAN), static_cast<BYTE>(CAIOBJECTTYPE_C_WIZARD) }) {
            ctx.SetInputs("a3 0, points " + Num(points) + ", class " + Num(nClass));
            std::vector<std::string> originalLog;
            std::string originalToken;
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                InstallWallSkillsOriginal(engine.game, skills);
                uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
                Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + 0x47, 1);
                Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + 0x48, 2);
                Put<int32_t>(engine.screen + 0x798, points);
                Put<uint8_t>(engine.screen + 0x106, nClass);
                uint8_t* panel = MakePanelBlock(55);
                std::vector<uint8_t*> controls;
                for (DWORD id = 14; id <= 31; id++) {
                    controls.push_back(WallMakeControl(id, panel, 0, 0));
                }
                std::vector<const uint8_t*> raw(controls.begin(), controls.end());
                PutListObject(panel + 4, raw.data(), raw.size());
                g_wallTokenSlots.clear();
                g_wallLog.clear();
                oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
                oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
                oracle_test::EntryPatch mapPatch(kOrigMapOperator, reinterpret_cast<const void*>(&WallRecordOriginalMapOperator));
                reinterpret_cast<void(__fastcall*)(void*, void*, void*, void*, int32_t)>(kOrigResetSkillsPanel)(
                    engine.screen, nullptr, panel, sprite, 0);
                originalLog = g_wallLog;
                originalToken = WallReadOriginalSlot(g_wallTokenSlots, "number");
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            new (&our.Chitin()->m_cTlkTable) CTlkTable();
            InstallWallSkillsOurs(our.Game(), skills);
            auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
            sprite->m_derivedStats.m_nClassLevels[0] = 1;
            sprite->m_derivedStats.m_nClassLevels[1] = 2;
            our.Screen()->m_nExtraSkillPoints = points;
            our.Screen()->m_nClass = nClass;
            uint8_t* panel = MakePanelBlock(55);
            std::vector<uint8_t*> controls;
            for (DWORD id = 14; id <= 31; id++) {
                controls.push_back(WallMakeControl(id, panel, 0, 0));
            }
            std::vector<const uint8_t*> raw(controls.begin(), controls.end());
            PutListObject(panel + 4, raw.data(), raw.size());
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
                reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
                reinterpret_cast<const void*>(&WallRecordSetEnabled));
            our.Screen()->ResetSkillsPanel(reinterpret_cast<CUIPanel*>(panel), sprite, 0);
            const std::vector<std::string> oursLog = g_wallLog;
            const std::string oursToken = WallReadOurToken(our.Chitin()->m_cTlkTable, "number");
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalToken, oursToken);
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5DAA40 CScreenCharacter::UpdateAbilitiesPanel

void WallUpdateAbilitiesPanelCase(CaseContext& ctx)
{
    const BYTE patterns[][6] = {
        { 8, 10, 11, 12, 15, 9 },
        { 10, 11, 10, 10, 10, 11 },
        { 12, 8, 9, 15, 11, 14 },
    };
    for (int variant = 0; variant < 3; variant++) {
        for (int points : { -1, 0, 1, 4 }) {
            ctx.SetInputs("variant " + Num(variant) + ", extra points " + Num(points));
            const BYTE* abilities = patterns[variant];
            std::vector<std::string> originalLog;
            uint32_t originalBar = 0;
            ctx.SetInputs("variant " + Num(variant) + ", extra points " + Num(points));
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
                uint8_t* tempBase = OriginalBlock(0x300);
                uint8_t* panel = MakePanelBlock(7);
                std::vector<uint8_t*> controls;
                uint8_t* scroll = WallMakeControl(28, panel, 0, 0);
                controls.push_back(WallMakeControl(0, panel, 0, 0));
                controls.push_back(scroll);
                for (DWORD id = 16; id <= 27; id++) {
                    controls.push_back(WallMakeControl(id, panel, 0, 0));
                }
                std::vector<const uint8_t*> raw(controls.begin(), controls.end());
                PutListObject(panel + 4, raw.data(), raw.size());
                std::vector<uint8_t*> panels = { panel };
                WallAttachOriginalPanels(engine.screen, panels);
                WallSetOriginalPopup(engine.screen, panel);
                Put<int32_t>(engine.screen + kCharExtraAbilityPointsOffset, points);
                Put<uint32_t>(engine.screen + kCharTempBaseStatsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempBase)));
                static const int abilityOffsets[6] = { 0, 3, 4, 1, 2, 5 };
                for (int i = 0; i < 6; i++) {
                    Put<uint8_t>(sprite + kSpriteBaseStats + kCreatureAbilityBase + abilityOffsets[i], abilities[i]);
                    Put<uint8_t>(tempBase + kCreatureAbilityBase + abilityOffsets[i],
                        static_cast<uint8_t>(i % 2 == 0 ? abilities[i] - 1 : abilities[i]));
                }
                g_wallLog.clear();
                oracle_test::EntryPatch labelPatch(kOrigUpdateLabel, reinterpret_cast<const void*>(&WallRecordUpdateLabelOriginal));
                oracle_test::EntryPatch highlightPatch(kOrigHighlightLabel, reinterpret_cast<const void*>(&WallRecordHighlightLabelOriginal));
                oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
                reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(0x5DAA40)(engine.screen, nullptr, sprite);
                originalLog = g_wallLog;
                originalBar = *reinterpret_cast<uint32_t*>(engine.screen + 0xFA) == static_cast<uint32_t>(reinterpret_cast<uintptr_t>(scroll))
                    ? 1
                    : 0;
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
            auto* tempBase = reinterpret_cast<CCreatureFileHeader*>(new uint8_t[sizeof(CCreatureFileHeader)]());
            uint8_t* panel = MakePanelBlock(7);
            std::vector<uint8_t*> controls;
            uint8_t* scroll = WallMakeControl(28, panel, 0, 0);
            controls.push_back(WallMakeControl(0, panel, 0, 0));
            controls.push_back(scroll);
            for (DWORD id = 16; id <= 27; id++) {
                controls.push_back(WallMakeControl(id, panel, 0, 0));
            }
            std::vector<const uint8_t*> raw(controls.begin(), controls.end());
            PutListObject(panel + 4, raw.data(), raw.size());
            std::vector<uint8_t*> panels = { panel };
            WallAttachOursPanels(our.Screen(), panels);
            our.Screen()->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panel));
            our.Screen()->m_nExtraAbilityPoints = points;
            our.Screen()->m_pTempBaseStats = tempBase;
            BYTE* baseFields[6] = { &sprite->m_baseStats.m_STRBase, &sprite->m_baseStats.m_DEXBase,
                &sprite->m_baseStats.m_CONBase, &sprite->m_baseStats.m_INTBase, &sprite->m_baseStats.m_WISBase,
                &sprite->m_baseStats.m_CHRBase };
            BYTE* tempFields[6] = { &tempBase->m_STRBase, &tempBase->m_DEXBase, &tempBase->m_CONBase,
                &tempBase->m_INTBase, &tempBase->m_WISBase, &tempBase->m_CHRBase };
            for (int i = 0; i < 6; i++) {
                *baseFields[i] = abilities[i];
                *tempFields[i] = static_cast<BYTE>(i % 2 == 0 ? abilities[i] - 1 : abilities[i]);
            }
            g_wallLog.clear();
            oracle_test::EntryPatch labelPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateLabel)),
                reinterpret_cast<const void*>(&WallRecordUpdateLabelOurs));
            oracle_test::EntryPatch highlightPatch(
                WallOurAddress(reinterpret_cast<const void*>(&ProbeWallHighlightLabel)),
                reinterpret_cast<const void*>(&WallRecordHighlightLabelOurs));
            oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
                reinterpret_cast<const void*>(&WallRecordSetEnabled));
            our.Screen()->UpdateAbilitiesPanel(sprite);
            const std::vector<std::string> oursLog = g_wallLog;
            const uint32_t oursBar = reinterpret_cast<uint8_t*>(our.Screen()->m_pCurrentScrollBar) == scroll ? 1 : 0;
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalBar, oursBar);
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5F8B50 CUIControlButtonCharacterInformationFolder::OnLButtonClick

void WallInformationFolderClickCase(CaseContext& ctx)
{
    for (DWORD id : { 60u, 61u, 62u, 63u }) {
        for (int oldFolder : { 0, 1, 2, 3 }) {
            ctx.SetInputs("folder button " + Num(id) + ", previous folder " + Num(oldFolder));
            std::vector<std::string> originalLog;
            uint8_t originalFolder = 0xAA;
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
                g_wallScreen = engine.screen;
                g_wallManager = engine.screen + 0x30;
                uint8_t* text = new uint8_t[0xB00]();
                uint8_t* list = new uint8_t[0x20]();
                uint8_t* node = new uint8_t[0x10]();
                uint8_t* dummy = new uint8_t[0x20]();
                Put<uint32_t>(node + 8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(dummy)));
                Put<uint32_t>(list + 4, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
                Put<uint32_t>(list + 8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
                Put<uint32_t>(list + 0xC, 1);
                Put<uint32_t>(text + 0x52, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(list)));
                Put<uint32_t>(text + kControlIdOffset, 45);
                std::vector<uint8_t*> controls = { text };
                uint8_t* panel = WallMakePanel(2, controls);
                uint8_t* button = WallMakeControl(id, panel, 0, 0);
                std::vector<uint8_t*> panels = { panel };
                WallAttachOriginalPanels(engine.screen, panels);
                Put<uint8_t>(engine.screen + 0x1844, static_cast<uint8_t>(oldFolder));
                g_wallControl = engine.screen;
                g_wallTextDisplay = text;
                g_wallListNode = node;
                g_wallLog.clear();
                oracle_test::EntryPatch topPatch(kOrigSetTopString, reinterpret_cast<const void*>(&WallRecordSetTopString));
                oracle_test::EntryPatch mainPatch(kOrigUpdateMainPanel, reinterpret_cast<const void*>(&WallRecordUpdateMainPanel));
                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOrigInfoFolderClick)(button, nullptr, 0, 0);
                originalLog = g_wallLog;
                originalFolder = engine.screen[0x1844];
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = our.screen;
            g_wallManager = &our.Screen()->m_cUIManager;
            uint8_t* text = new uint8_t[0xB00]();
            uint8_t* list = new uint8_t[0x20]();
            uint8_t* node = new uint8_t[0x10]();
            uint8_t* dummy = new uint8_t[0x20]();
            Put<uint32_t>(node + 8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(dummy)));
            Put<uint32_t>(list + 4, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
            Put<uint32_t>(list + 8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
            Put<uint32_t>(list + 0xC, 1);
            reinterpret_cast<CUIControlTextDisplay*>(text)->m_plstStrings = reinterpret_cast<CTypedPtrList<CPtrList, CDisplayString*>*>(list);
            Put<uint32_t>(text + kControlIdOffset, 45);
            std::vector<uint8_t*> controls = { text };
            uint8_t* panel = WallMakePanel(2, controls);
            uint8_t* button = WallMakeControl(id, panel, 0, 0);
            std::vector<uint8_t*> panels = { panel };
            WallAttachOursPanels(our.Screen(), panels);
            our.Screen()->field_1844 = static_cast<unsigned char>(oldFolder);
            g_wallControl = our.Screen();
            g_wallTextDisplay = text;
            g_wallListNode = node;
            g_wallLog.clear();
            oracle_test::EntryPatch topPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetTopString)),
                reinterpret_cast<const void*>(&WallRecordSetTopString));
            oracle_test::EntryPatch mainPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateMainPanel)),
                reinterpret_cast<const void*>(&WallRecordUpdateMainPanel));
            reinterpret_cast<CUIControlButtonCharacterInformationFolder*>(button)
                ->CUIControlButtonCharacterInformationFolder::OnLButtonClick(CPoint(0, 0));
            const std::vector<std::string> oursLog = g_wallLog;
            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int32_t>(originalFolder), static_cast<int32_t>(our.Screen()->field_1844));
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5E71A0 CScreenCharacter::ResetErrorPanel

void WallResetErrorPanelCase(CaseContext& ctx)
{
    struct Arm {
        DWORD panelId;
        DWORD errorTextId;
        int32_t buttonText[3];
    };
    const Arm arms[] = {
        { 9, 5000, { 7001, 0, 0 } },
        { 10, 123, { 7002, 7003, 0 } },
        { 50, 0xFFFFFFFFu, { 7004, 7005, 7006 } },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("panel " + Num(arm.panelId) + ", error text " + Num(arm.errorTextId));
        std::vector<std::string> originalLog;
        int32_t originalButtons = 0;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* text = new uint8_t[0xB00]();
            Put<uint32_t>(text + kControlIdOffset, 3);
            uint8_t* button0 = WallMakeControl(0, nullptr, 0, 0);
            uint8_t* button1 = WallMakeControl(1, nullptr, 0, 0);
            uint8_t* button2 = WallMakeControl(2, nullptr, 0, 0);
            std::vector<uint8_t*> controls = { text, button0, button1, button2 };
            uint8_t* panel = WallMakePanel(arm.panelId, controls);
            Put<uint32_t>(button0 + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            Put<uint32_t>(button1 + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            Put<uint32_t>(button2 + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            Put<uint32_t>(engine.screen + 0x7CA, arm.errorTextId);
            for (int i = 0; i < 3; i++) {
                Put<int32_t>(engine.screen + 0x7D2 + i * 4, arm.buttonText[i]);
            }
            Put<int32_t>(engine.screen + 0x7CE, 0x55);
            g_wallTextDisplay = text;
            g_wallLog.clear();
            oracle_test::EntryPatch fetchPatch(kOrigTlkFetch, reinterpret_cast<const void*>(&WallRecordTlkFetch));
            oracle_test::EntryPatch removePatch(kOrigRemoveAll, reinterpret_cast<const void*>(&WallRecordRemoveAll));
            oracle_test::EntryPatch textPatch(kOrigUpdateText, reinterpret_cast<const void*>(&WallRecordUpdateTextOriginal));
            reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(kOrigResetErrorPanel)(engine.screen, nullptr, panel);
            originalLog = g_wallLog;
            std::memcpy(&originalButtons, engine.screen + 0x7CE, 4);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        uint8_t* text = new uint8_t[0xB00]();
        Put<uint32_t>(text + kControlIdOffset, 3);
        uint8_t* button0 = WallMakeControl(0, nullptr, 0, 0);
        uint8_t* button1 = WallMakeControl(1, nullptr, 0, 0);
        uint8_t* button2 = WallMakeControl(2, nullptr, 0, 0);
        std::vector<uint8_t*> controls = { text, button0, button1, button2 };
        uint8_t* panel = WallMakePanel(arm.panelId, controls);
        Put<uint32_t>(button0 + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<uint32_t>(button1 + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<uint32_t>(button2 + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        our.Screen()->m_dwErrorTextId = arm.errorTextId;
        for (int i = 0; i < 3; i++) {
            our.Screen()->m_strErrorButtonText[i] = arm.buttonText[i];
        }
        our.Screen()->m_nNumErrorButtons = 0x55;
        g_wallTextDisplay = text;
        g_wallLog.clear();
        oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallTlkFetch)),
            reinterpret_cast<const void*>(&WallRecordTlkFetch));
        oracle_test::EntryPatch removePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallRemoveAll)),
            reinterpret_cast<const void*>(&WallRecordRemoveAll));
        oracle_test::EntryPatch textPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateText)),
            reinterpret_cast<const void*>(&WallRecordUpdateTextOurs));
        our.Screen()->ResetErrorPanel(reinterpret_cast<CUIPanel*>(panel));
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalButtons, our.Screen()->m_nNumErrorButtons);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// ---------------------------------------------------------------------------
// 0x5EB5E0 CUIControlButtonCharacterClassSelection::OnLButtonClick

void __fastcall WallRecordSetAIType(void* self, void* edx, const void* typeAI, int updateLive, int updateStart)
{
    (void)edx;
    const uint8_t* type = static_cast<const uint8_t*>(typeAI);
    uint32_t race = 0;
    uint32_t subRace = 0;
    uint32_t nClass = 0;
    uint32_t gender = 0;
    uint32_t alignment = 0;
    int32_t classMask = 0;
    if (type != nullptr) {
        race = type[6];
        subRace = type[7];
        nClass = type[8];
        gender = type[0x14];
        alignment = type[0x15];
        std::memcpy(&classMask, type + 0x18, 4);
    }
    WallAdd(std::string("setAIType self=") + (self == g_wallSprite ? "1" : "0") + " race=" + Num(race)
        + " sub=" + Num(subRace) + " class=" + Num(nClass) + " gender=" + Num(gender) + " align="
        + Num(alignment) + " mask=" + Num(classMask) + " live=" + Num(updateLive) + " start="
        + Num(updateStart));
}

void** WallSpriteVtable()
{
    static void* slots[0x140 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&WallNeutralStub);
        }
        slots[0xBC / 4] = reinterpret_cast<void*>(&WallRecordSetAIType);
        initialized = true;
    }
    return slots;
}

struct WallAlignmentTables {
    std::vector<std::string> cols;
    std::vector<std::string> rows;
    std::vector<std::string> cells;
    std::string text;
    std::vector<std::string> xpCols;
    std::vector<std::string> xpRows;
    std::vector<std::string> xpCells;
    std::string xpText;
};

WallAlignmentTables BuildWallAlignmentTables()
{
    WallAlignmentTables t;
    t.cols = { "L_G", "L_N", "L_E", "N_G", "N_N", "N_E", "C_G", "C_N", "C_E" };
    t.rows = { "BARBARIAN", "BARD", "CLERIC", "DRUID", "FIGHTER", "MONK", "PALADIN", "RANGER", "ROGUE",
        "SORCERER", "WIZARD" };
    for (size_t r = 0; r < t.rows.size(); r++) {
        for (size_t c = 0; c < t.cols.size(); c++) {
            t.cells.push_back(((r + c) % 3) == 0 ? "0" : "1");
        }
    }
    t.text = TableText(t.cols, t.rows, t.cells, "1");

    t.xpRows = { "LEVEL" };
    for (int c = 0; c < 40; c++) {
        t.xpCols.push_back("L" + std::to_string(c));
        t.xpCells.push_back(std::to_string(1000000 + c * 1000));
    }
    t.xpText = TableText(t.xpCols, t.xpRows, t.xpCells, "1000000");
    return t;
}

void InstallWallAlignmentOriginal(uint8_t* game, const WallAlignmentTables& t)
{
    FillOriginalC2DArray(game + 0xB38, t.cols, t.rows, t.cells, "1");
    FillOriginalC2DArray(game + 0x604, t.xpCols, t.xpRows, t.xpCells, "1000000");
}

void InstallWallAlignmentOurs(CInfGame* game, const WallAlignmentTables& t)
{
    new (&game->m_ruleTables.m_tAlignment) C2DArray();
    game->m_ruleTables.m_tAlignment.LoadText(CString(t.text.c_str()));
    new (&game->m_ruleTables.m_tExperienceLevels) C2DArray();
    game->m_ruleTables.m_tExperienceLevels.LoadText(CString(t.xpText.c_str()));
}

void WallClassSelectionClickCase(CaseContext& ctx)
{
    const WallAlignmentTables tables = BuildWallAlignmentTables();
    struct Arm {
        DWORD buttonId;
        BYTE race;
        BYTE alignment;
        bool fallen;
    };
    const Arm arms[] = {
        { 2, CAIOBJECTTYPE_R_HUMAN, CAIOBJECTTYPE_LAWFUL_GOOD, false },
        { 7, CAIOBJECTTYPE_R_ELF, CAIOBJECTTYPE_NEUTRAL, false },
        { 8, CAIOBJECTTYPE_R_HALFLING, CAIOBJECTTYPE_CHAOTIC_GOOD, false },
        { 12, CAIOBJECTTYPE_R_HUMAN, CAIOBJECTTYPE_NEUTRAL_EVIL, true },
        { 6, CAIOBJECTTYPE_R_GOBLIN, CAIOBJECTTYPE_LAWFUL_NEUTRAL, false },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("class button " + Num(arm.buttonId) + ", race " + Num(arm.race) + ", alignment "
            + Num(arm.alignment) + (arm.fallen ? ", fallen" : ""));
        uint32_t originalClass = 0;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            InstallWallAlignmentOriginal(engine.game, tables);
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(sprite + kSpriteDerivedStatsOffset, nullptr);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(sprite + 0x3E36, nullptr, "");
            Put<uint8_t>(sprite + 0x3E36 + 6, arm.race);
            Put<uint8_t>(sprite + 0x3E36 + 0x15, arm.alignment);
            Put<uint8_t>(sprite + 0x3E36 + 0x18, 0); // class mask low byte
            Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + 0x46, 1);
            Put<int32_t>(sprite + kSpriteDerivedStatsOffset + 0x64, 0);
            Put<uint8_t>(sprite + kSpriteBaseStats + 0x2FB, arm.fallen ? 0x0C : 0);
            Put<uint32_t>(sprite, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallSpriteVtable())));
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 1);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            uint8_t* tempDerived = OriginalBlock(0x800);
            Put<int32_t>(tempDerived + 0x46, 1);
            Put<uint32_t>(engine.screen + kTempDerivedStatsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempDerived)));
            uint8_t* manager = OriginalBlock(0x100);
            Put<uint32_t>(manager + 0x36, static_cast<uint32_t>(0x848218u));
            InitializeOriginalCriticalSection(manager + 0x3E);
            uint8_t* panel = MakePanelBlock(54);
            Put<uint32_t>(panel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(manager)));
            uint8_t* control = OriginalBlock(0x700);
            Put<uint32_t>(control, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
            Put<uint32_t>(control + kControlIdOffset, arm.buttonId);
            Put<uint32_t>(control + kControlPanelOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            g_wallSprite = sprite;
            g_wallControl = control;
            g_wallLog.clear();
            oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            oracle_test::EntryPatch popupPatch(kOrigUpdatePopupPanel, reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOrigClassSelectionClick)(control, nullptr, 0, 0);
            originalLog = g_wallLog;
            originalClass = engine.screen[kClassOffset];
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        InstallWallAlignmentOurs(our.Game(), tables);
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        new (&sprite->m_derivedStats) CDerivedStats();
        new (&sprite->m_startTypeAI) CAIObjectType();
        sprite->m_startTypeAI.m_nRace = arm.race;
        sprite->m_startTypeAI.m_nAlignment = arm.alignment;
        sprite->m_startTypeAI.m_nClassMask = 0;
        sprite->m_derivedStats.m_nLevel = 1;
        sprite->m_derivedStats.m_nXP = 0;
        sprite->m_baseStats.field_2FB = arm.fallen ? 0x0C : 0;
        Put<uint32_t>(reinterpret_cast<uint8_t*>(sprite),
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallSpriteVtable())));
        WallInitOursArray(our.Game(), sprite, 1);
        our.Screen()->m_nSelectedCharacter = 0;
        auto* tempDerived = reinterpret_cast<CDerivedStats*>(new uint8_t[sizeof(CDerivedStats)]());
        tempDerived->m_nLevel = 1;
        our.Screen()->m_pTempDerivedStats = tempDerived;
        auto* manager = reinterpret_cast<CUIManager*>(new uint8_t[sizeof(CUIManager)]());
        new (&manager->field_36) CCriticalSection();
        uint8_t* panel = MakePanelBlock(54);
        reinterpret_cast<CUIPanel*>(panel)->m_pManager = manager;
        auto* control = reinterpret_cast<CUIControlButtonCharacterClassSelection*>(
            new uint8_t[sizeof(CUIControlButtonCharacterClassSelection)]());
        Put<uint32_t>(reinterpret_cast<uint8_t*>(control),
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallControlVtable())));
        control->m_nID = arm.buttonId;
        control->m_pPanel = reinterpret_cast<CUIPanel*>(panel);
        g_wallSprite = sprite;
        g_wallControl = control;
        g_wallLog.clear();
        oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
            reinterpret_cast<const void*>(&WallRecordUpdateHelp));
        oracle_test::EntryPatch popupPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdatePopupPanel)),
            reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
        control->CUIControlButtonCharacterClassSelection::OnLButtonClick(CPoint(0, 0));
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int32_t>(originalClass),
            static_cast<int32_t>(our.Screen()->m_nClass));
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// ---------------------------------------------------------------------------
// 0x5F8C90 CScreenCharacter::sub_5F8C90 and 0x5F91F0 sub_5F91F0 (information
// popup 57 refresh/help rows)

struct WallHelpTable {
    std::vector<std::string> cols;
    std::vector<std::string> rows;
    std::vector<std::string> cells;
    std::string text;
};

WallHelpTable BuildWallHelpTable(int folder)
{
    WallHelpTable t;
    t.cols = { "ID", "DESC" };
    for (int r = 0; r < 24; r++) {
        t.rows.push_back("H" + std::to_string(r));
        t.cells.push_back(std::to_string(5000 + folder * 100 + r));
        t.cells.push_back(std::to_string(6000 + folder * 100 + r));
    }
    t.text = TableText(t.cols, t.rows, t.cells, "0");
    return t;
}

void InstallWallHelpOriginal(uint8_t* game, const WallHelpTable (&help)[4])
{
    FillOriginalC2DArray(game + 0x1AC8, help[0].cols, help[0].rows, help[0].cells, "0");
    FillOriginalC2DArray(game + 0x1AEC, help[1].cols, help[1].rows, help[1].cells, "0");
    FillOriginalC2DArray(game + 0x1B10, help[2].cols, help[2].rows, help[2].cells, "0");
    FillOriginalC2DArray(game + 0x1B34, help[3].cols, help[3].rows, help[3].cells, "0");
}

void InstallWallHelpOurs(CInfGame* game, const WallHelpTable (&help)[4])
{
    new (&game->m_ruleTables.m_tHelp01) C2DArray();
    game->m_ruleTables.m_tHelp01.LoadText(CString(help[0].text.c_str()));
    new (&game->m_ruleTables.m_tHelp02) C2DArray();
    game->m_ruleTables.m_tHelp02.LoadText(CString(help[1].text.c_str()));
    new (&game->m_ruleTables.m_tHelp03) C2DArray();
    game->m_ruleTables.m_tHelp03.LoadText(CString(help[2].text.c_str()));
    new (&game->m_ruleTables.m_tHelp04) C2DArray();
    game->m_ruleTables.m_tHelp04.LoadText(CString(help[3].text.c_str()));
}

void __fastcall WallRecordAdjustScrollBar(void* self, void* edx, int a1, int a2, int a3)
{
    (void)edx;
    WallAdd(std::string("scroll self=") + (self == g_wallControl ? "1" : "0") + " a1=" + Num(a1) + " a2="
        + Num(a2) + " a3=" + Num(a3));
}

__declspec(noinline) void ProbeWallAdjustScrollBar(CUIControlScrollBar* self, int a1, int a2, int a3)
{
    self->AdjustScrollBar(static_cast<SHORT>(a1), static_cast<SHORT>(a2), static_cast<SHORT>(a3));
    g_wallProbeSink = 17;
}

constexpr uintptr_t kOrigAdjustScrollBar = 0x4E4C80;

void WallInfoListRefreshCase(CaseContext& ctx)
{
    const WallFeatTable feats = BuildWallFeatTable();
    const WallSkillTables skills = BuildWallSkillTables();
    WallHelpTable help[4];
    for (int i = 0; i < 4; i++) {
        help[i] = BuildWallHelpTable(i);
    }
    struct Arm {
        int folder;
        int field1846;
        int field1852;
    };
    for (int folder = 0; folder <= 5; folder++) {
        for (int previous : { 0, 1 }) {
            Arm arm = { folder, folder == 0 ? (previous != 0 ? 1 : 0) : (previous != 0 ? folder - 1 : folder), 0 };
            if (previous == 0) {
                arm.field1846 = arm.folder;
            } else {
                arm.field1846 = arm.folder == 0 ? 1 : 0;
            }
            ctx.SetInputs("folder " + Num(arm.folder) + ", previous folder " + Num(arm.field1846));
            std::vector<std::string> originalLog;
            int32_t originalFolder = 0;
            int32_t originalCount = 0;
            int32_t originalTop = 0;
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                InstallWallFeatsOriginal(engine.game, feats);
                InstallWallSkillsOriginal(engine.game, skills);
                InstallWallHelpOriginal(engine.game, help);
                Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
                uint8_t* panel = MakePanelBlock(57);
                uint8_t* scroll = WallMakeControl(4, panel, 0, 0);
                std::vector<uint8_t*> controls = { scroll };
                std::vector<const uint8_t*> raw(controls.begin(), controls.end());
                PutListObject(panel + 4, raw.data(), raw.size());
                std::vector<uint8_t*> panels = { panel };
                WallAttachOriginalPanels(engine.screen, panels);
                Put<int32_t>(engine.screen + 0x1846, arm.field1846);
                Put<int32_t>(engine.screen + 0x1852, arm.field1852);
                Put<int32_t>(engine.screen + 0x184E, 0);
                g_wallControl = scroll;
                g_wallLog.clear();
                oracle_test::EntryPatch labelPatch(kOrigUpdateLabel, reinterpret_cast<const void*>(&WallRecordUpdateLabelOriginal));
                oracle_test::EntryPatch highlightPatch(kOrigHighlightLabel, reinterpret_cast<const void*>(&WallRecordHighlightLabelOriginal));
                oracle_test::EntryPatch subPatch(kOrigSub5F91F0, reinterpret_cast<const void*>(&WallRecordSub5F91F0));
                oracle_test::EntryPatch scrollPatch(kOrigAdjustScrollBar, reinterpret_cast<const void*>(&WallRecordAdjustScrollBar));
                oracle_test::EntryPatch fetchPatch(kOrigTlkFetch, reinterpret_cast<const void*>(&WallRecordTlkFetch));
                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t)>(kOrigSub5F8C90)(engine.screen, nullptr, folder);
                originalLog = g_wallLog;
                std::memcpy(&originalFolder, engine.screen + 0x1846, 4);
                std::memcpy(&originalCount, engine.screen + 0x184E, 4);
                std::memcpy(&originalTop, engine.screen + 0x1852, 4);
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            InstallWallFeatsOurs(our.Game(), feats);
            InstallWallSkillsOurs(our.Game(), skills);
            InstallWallHelpOurs(our.Game(), help);
            Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            uint8_t* panel = MakePanelBlock(57);
            uint8_t* scroll = WallMakeControl(4, panel, 0, 0);
            std::vector<uint8_t*> controls = { scroll };
            uint8_t* panelPtr = WallMakePanel(57, controls);
            (void)panel;
            std::vector<uint8_t*> panels = { panelPtr };
            WallAttachOursPanels(our.Screen(), panels);
            our.Screen()->field_1846 = arm.field1846;
            our.Screen()->field_1852 = arm.field1852;
            our.Screen()->field_184E = 0;
            g_wallControl = scroll;
            g_wallLog.clear();
            oracle_test::EntryPatch labelPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateLabel)),
                reinterpret_cast<const void*>(&WallRecordUpdateLabelOurs));
            oracle_test::EntryPatch highlightPatch(
                WallOurAddress(reinterpret_cast<const void*>(&ProbeWallHighlightLabel)),
                reinterpret_cast<const void*>(&WallRecordHighlightLabelOurs));
            oracle_test::EntryPatch subPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSub5F91F0)),
                reinterpret_cast<const void*>(&WallRecordSub5F91F0));
            oracle_test::EntryPatch scrollPatch(
                WallOurAddress(reinterpret_cast<const void*>(&ProbeWallAdjustScrollBar)),
                reinterpret_cast<const void*>(&WallRecordAdjustScrollBar));
            oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallTlkFetch)),
                reinterpret_cast<const void*>(&WallRecordTlkFetch));
            our.Screen()->sub_5F8C90(folder);
            const std::vector<std::string> oursLog = g_wallLog;
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalFolder, our.Screen()->field_1846);
            oracle::Compare(ctx, originalCount, our.Screen()->field_184E);
            oracle::Compare(ctx, originalTop, our.Screen()->field_1852);
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

void WallInfoHelpRefreshCase(CaseContext& ctx)
{
    const WallFeatTable feats = BuildWallFeatTable();
    const WallSkillTables skills = BuildWallSkillTables();
    WallHelpTable help[4];
    for (int i = 0; i < 4; i++) {
        help[i] = BuildWallHelpTable(i);
    }
    struct Arm {
        int folder;
        int helpIndex;
        int top;
        int count;
    };
    const Arm arms[] = {
        { 0, 0, 0, 0 },
        { 0, 5, 0, 5 },
        { 1, 3, 4, 15 },
        { 2, 12, 0, 11 },
        { 2, 25, 0, 11 },
        { 3, 7, 2, 3 },
        { 4, 14, 0, 11 },
        { 5, 9, 0, 8 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("folder " + Num(arm.folder) + ", item " + Num(arm.helpIndex) + ", top " + Num(arm.top)
            + ", count " + Num(arm.count));
        std::vector<std::string> originalLog;
        int32_t originalA = 0;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            InstallWallFeatsOriginal(engine.game, feats);
            InstallWallSkillsOriginal(engine.game, skills);
            InstallWallHelpOriginal(engine.game, help);
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            uint8_t* panel = MakePanelBlock(57);
            std::vector<uint8_t*> controls;
            for (DWORD id = 71; id <= 81; id++) {
                controls.push_back(WallMakeControl(id, panel, 0, 0));
            }
            std::vector<const uint8_t*> raw(controls.begin(), controls.end());
            PutListObject(panel + 4, raw.data(), raw.size());
            std::vector<uint8_t*> panels = { panel };
            WallAttachOriginalPanels(engine.screen, panels);
            Put<int32_t>(engine.screen + 0x1846, arm.folder);
            Put<int32_t>(engine.screen + 0x1852, arm.top);
            Put<int32_t>(engine.screen + 0x184E, arm.count);
            Put<int32_t>(engine.screen + 0x184A, 0xAA);
            g_wallLog.clear();
            oracle_test::EntryPatch highlightPatch(kOrigHighlightLabel, reinterpret_cast<const void*>(&WallRecordHighlightLabelOriginal));
            oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
            oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            oracle_test::EntryPatch fetchPatch(kOrigTlkFetch, reinterpret_cast<const void*>(&WallRecordTlkFetch));
            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t)>(kOrigSub5F91F0)(engine.screen, nullptr, arm.helpIndex);
            originalLog = g_wallLog;
            std::memcpy(&originalA, engine.screen + 0x184A, 4);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        InstallWallFeatsOurs(our.Game(), feats);
        InstallWallSkillsOurs(our.Game(), skills);
        InstallWallHelpOurs(our.Game(), help);
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        uint8_t* panel = MakePanelBlock(57);
        std::vector<uint8_t*> controls;
        for (DWORD id = 71; id <= 81; id++) {
            controls.push_back(WallMakeControl(id, panel, 0, 0));
        }
        uint8_t* panelPtr = WallMakePanel(57, controls);
        std::vector<uint8_t*> panels = { panelPtr };
        WallAttachOursPanels(our.Screen(), panels);
        our.Screen()->field_1846 = arm.folder;
        our.Screen()->field_1852 = arm.top;
        our.Screen()->field_184E = arm.count;
        our.Screen()->field_184A = 0xAA;
        g_wallLog.clear();
        oracle_test::EntryPatch highlightPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallHighlightLabel)),
            reinterpret_cast<const void*>(&WallRecordHighlightLabelOurs));
        oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
            reinterpret_cast<const void*>(&WallRecordSetEnabled));
        oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
            reinterpret_cast<const void*>(&WallRecordUpdateHelp));
        oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallTlkFetch)),
            reinterpret_cast<const void*>(&WallRecordTlkFetch));
        our.Screen()->sub_5F91F0(arm.helpIndex);
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalA, our.Screen()->field_184A);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// ---------------------------------------------------------------------------
// 0x5E87E0 CScreenCharacter::UpdateFeatsPanel and
// 0x5F7B00 CScreenCharacter::UpdateSkillsPanel

int32_t __fastcall WallRecordProcessEffectList(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("processEffects self=") + (self == g_wallSprite ? "1" : "0"));
    return 1;
}

void __fastcall WallRecordPanelInvalidate(void* self, void* edx, const void* rect)
{
    (void)edx;
    WallAdd(std::string("invalidatePanel panel=") + Num(WallPanelId(self)) + " rect=" + (rect == nullptr ? "null" : "nonNull"));
}

__declspec(noinline) int32_t ProbeWallProcessEffectList(CGameSprite* self)
{
    const int32_t result = self->ProcessEffectList() ? 1 : 0;
    g_wallProbeSink = 18;
    return result;
}

__declspec(noinline) void ProbeWallPanelInvalidate(CUIPanel* self, const CRect* rect)
{
    self->InvalidateRect(rect);
    g_wallProbeSink = 19;
}

constexpr uintptr_t kOrigProcessEffectList = 0x72DE60;
constexpr uintptr_t kOrigPanelInvalidate = 0x4D3810;

void WallUpdateFeatsPanelCase(CaseContext& ctx)
{
    const WallFeatTable feats = BuildWallFeatTable();
    for (int topFeat : { 0, 7, 20 }) {
        for (int extraFeats : { -1, 0, 2 }) {
            ctx.SetInputs("feats panel top " + Num(topFeat) + ", extra " + Num(extraFeats));
            std::vector<std::string> originalLog;
            int32_t originalTop = 0;
            ctx.CallOriginal([&] {
                const OriginalEngine engine = BuildOriginalEngine();
                InstallWallFeatsOriginal(engine.game, feats);
                Put<int16_t>(engine.screen + kCharTopFeatOffset, static_cast<int16_t>(topFeat));
                Put<int32_t>(engine.screen + kCharExtraFeatsOffset, extraFeats);
                uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
                Put<uint32_t>(sprite + kSpriteFeats, 1u << 10);
                uint8_t* panel = MakePanelBlock(56);
                std::vector<uint8_t*> controls;
                controls.push_back(WallMakeControl(0, panel, 0, 0));
                controls.push_back(WallMakeControl(104, panel, 0, 0));
                for (DWORD id = 14; id <= 31; id++) {
                    controls.push_back(WallMakeControl(id, panel, 0, 0));
                }
                std::vector<const uint8_t*> raw(controls.begin(), controls.end());
                PutListObject(panel + 4, raw.data(), raw.size());
                std::vector<uint8_t*> panels = { panel };
                WallAttachOriginalPanels(engine.screen, panels);
                WallSetOriginalPopup(engine.screen, panel);
                g_wallSprite = sprite;
                g_wallLog.clear();
                oracle_test::EntryPatch labelPatch(kOrigUpdateLabel, reinterpret_cast<const void*>(&WallRecordUpdateLabelOriginal));
                oracle_test::EntryPatch highlightPatch(kOrigHighlightLabel, reinterpret_cast<const void*>(&WallRecordHighlightLabelOriginal));
                oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
                oracle_test::EntryPatch scrollPatch(kOrigAdjustScrollBar, reinterpret_cast<const void*>(&WallRecordAdjustScrollBar));
                oracle_test::EntryPatch fetchPatch(kOrigTlkFetch, reinterpret_cast<const void*>(&WallRecordTlkFetch));
                oracle_test::EntryPatch effectPatch(kOrigProcessEffectList, reinterpret_cast<const void*>(&WallRecordProcessEffectList));
                oracle_test::EntryPatch invalidatePatch(kOrigPanelInvalidate, reinterpret_cast<const void*>(&WallRecordPanelInvalidate));
                reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(0x5E87E0)(engine.screen, nullptr, sprite);
                originalLog = g_wallLog;
                int16_t top = 0;
                std::memcpy(&top, engine.screen + kCharTopFeatOffset, 2);
                originalTop = top;
            });

            const OurEngine our = BuildOurEngine();
            g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
            InstallWallFeatsOurs(our.Game(), feats);
            our.Screen()->m_nTopFeat = static_cast<SHORT>(topFeat);
            our.Screen()->m_nExtraFeats = extraFeats;
            auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
            sprite->m_baseStats.m_feats[10 >> 5] |= 1u << (10 & 0x1F);
            uint8_t* panel = MakePanelBlock(56);
            std::vector<uint8_t*> controls;
            controls.push_back(WallMakeControl(0, panel, 0, 0));
            controls.push_back(WallMakeControl(104, panel, 0, 0));
            for (DWORD id = 14; id <= 31; id++) {
                controls.push_back(WallMakeControl(id, panel, 0, 0));
            }
            uint8_t* panelPtr = WallMakePanel(56, controls);
            std::vector<uint8_t*> panels = { panelPtr };
            WallAttachOursPanels(our.Screen(), panels);
            our.Screen()->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panelPtr));
            g_wallSprite = sprite;
            g_wallLog.clear();
            oracle_test::EntryPatch labelPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateLabel)),
                reinterpret_cast<const void*>(&WallRecordUpdateLabelOurs));
            oracle_test::EntryPatch highlightPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallHighlightLabel)),
                reinterpret_cast<const void*>(&WallRecordHighlightLabelOurs));
            oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
                reinterpret_cast<const void*>(&WallRecordSetEnabled));
            oracle_test::EntryPatch scrollPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallAdjustScrollBar)),
                reinterpret_cast<const void*>(&WallRecordAdjustScrollBar));
            oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallTlkFetch)),
                reinterpret_cast<const void*>(&WallRecordTlkFetch));
            oracle_test::EntryPatch effectPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallProcessEffectList)),
                reinterpret_cast<const void*>(&WallRecordProcessEffectList));
            oracle_test::EntryPatch invalidatePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallPanelInvalidate)),
                reinterpret_cast<const void*>(&WallRecordPanelInvalidate));
            our.Screen()->UpdateFeatsPanel(sprite);
            const std::vector<std::string> oursLog = g_wallLog;
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalTop, static_cast<int32_t>(our.Screen()->m_nTopFeat));
            WallCompareLog(ctx, originalLog, oursLog);
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
        }
    }
}

void WallUpdateSkillsPanelCase(CaseContext& ctx)
{
    const WallSkillTables skills = BuildWallSkillTables();
    for (int topSkill : { 0, 4, 7 }) {
        for (int points : { -1, 0, 1, 3 }) {
            for (BYTE nClass : { static_cast<BYTE>(CAIOBJECTTYPE_C_BARBARIAN), static_cast<BYTE>(CAIOBJECTTYPE_C_WIZARD) }) {
                ctx.SetInputs("skills panel top " + Num(topSkill) + ", points " + Num(points) + ", class "
                    + Num(nClass));
                std::vector<std::string> originalLog;
                int32_t originalTop = 0;
                ctx.CallOriginal([&] {
                    const OriginalEngine engine = BuildOriginalEngine();
                    InstallWallSkillsOriginal(engine.game, skills);
                    Put<int16_t>(engine.screen + kCharTopSkillOffset, static_cast<int16_t>(topSkill));
                    Put<int32_t>(engine.screen + 0x798, points);
                    Put<uint8_t>(engine.screen + kClassOffset, nClass);
                    uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
                    Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + 0x47, 1);
                    Put<uint8_t>(sprite + kSpriteBaseStats + 0x210, 0);
                    uint8_t* panel = MakePanelBlock(55);
                    std::vector<uint8_t*> controls;
                    controls.push_back(WallMakeControl(0, panel, 0, 0));
                    controls.push_back(WallMakeControl(104, panel, 0, 0));
                    for (DWORD id = 14; id <= 31; id++) {
                        controls.push_back(WallMakeControl(id, panel, 0, 0));
                    }
                    std::vector<const uint8_t*> raw(controls.begin(), controls.end());
                    PutListObject(panel + 4, raw.data(), raw.size());
                    std::vector<uint8_t*> panels = { panel };
                    WallAttachOriginalPanels(engine.screen, panels);
                    WallSetOriginalPopup(engine.screen, panel);
                    g_wallSprite = sprite;
                    g_wallLog.clear();
                    oracle_test::EntryPatch labelPatch(kOrigUpdateLabel, reinterpret_cast<const void*>(&WallRecordUpdateLabelOriginal));
                    oracle_test::EntryPatch highlightPatch(kOrigHighlightLabel, reinterpret_cast<const void*>(&WallRecordHighlightLabelOriginal));
                    oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
                    oracle_test::EntryPatch scrollPatch(kOrigAdjustScrollBar, reinterpret_cast<const void*>(&WallRecordAdjustScrollBar));
                    oracle_test::EntryPatch fetchPatch(kOrigTlkFetch, reinterpret_cast<const void*>(&WallRecordTlkFetch));
                    oracle_test::EntryPatch effectPatch(kOrigProcessEffectList, reinterpret_cast<const void*>(&WallRecordProcessEffectList));
                    oracle_test::EntryPatch invalidatePatch(kOrigPanelInvalidate, reinterpret_cast<const void*>(&WallRecordPanelInvalidate));
                    reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(0x5F7B00)(engine.screen, nullptr, sprite);
                    originalLog = g_wallLog;
                    int16_t top = 0;
                    std::memcpy(&top, engine.screen + kCharTopSkillOffset, 2);
                    originalTop = top;
                });

                const OurEngine our = BuildOurEngine();
                g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
                InstallWallSkillsOurs(our.Game(), skills);
                our.Screen()->m_nTopSkill = static_cast<SHORT>(topSkill);
                our.Screen()->m_nExtraSkillPoints = points;
                our.Screen()->m_nClass = nClass;
                auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
                sprite->m_derivedStats.m_nClassLevels[0] = 1;
                uint8_t* panel = MakePanelBlock(55);
                std::vector<uint8_t*> controls;
                controls.push_back(WallMakeControl(0, panel, 0, 0));
                controls.push_back(WallMakeControl(104, panel, 0, 0));
                for (DWORD id = 14; id <= 31; id++) {
                    controls.push_back(WallMakeControl(id, panel, 0, 0));
                }
                uint8_t* panelPtr = WallMakePanel(55, controls);
                std::vector<uint8_t*> panels = { panelPtr };
                WallAttachOursPanels(our.Screen(), panels);
                our.Screen()->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panelPtr));
                g_wallSprite = sprite;
                g_wallLog.clear();
                oracle_test::EntryPatch labelPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateLabel)),
                    reinterpret_cast<const void*>(&WallRecordUpdateLabelOurs));
                oracle_test::EntryPatch highlightPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallHighlightLabel)),
                    reinterpret_cast<const void*>(&WallRecordHighlightLabelOurs));
                oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
                    reinterpret_cast<const void*>(&WallRecordSetEnabled));
                oracle_test::EntryPatch scrollPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallAdjustScrollBar)),
                    reinterpret_cast<const void*>(&WallRecordAdjustScrollBar));
                oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallTlkFetch)),
                    reinterpret_cast<const void*>(&WallRecordTlkFetch));
                oracle_test::EntryPatch effectPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallProcessEffectList)),
                    reinterpret_cast<const void*>(&WallRecordProcessEffectList));
                oracle_test::EntryPatch invalidatePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallPanelInvalidate)),
                    reinterpret_cast<const void*>(&WallRecordPanelInvalidate));
                our.Screen()->UpdateSkillsPanel(sprite);
                const std::vector<std::string> oursLog = g_wallLog;
                ctx.CountInputs(1);
                oracle::Compare(ctx, originalTop, static_cast<int32_t>(our.Screen()->m_nTopSkill));
                WallCompareLog(ctx, originalLog, oursLog);
                g_pBaldurChitin = nullptr;
                g_pChitin = nullptr;
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5E8B70 CScreenCharacter::UpdateClassSelectionPanel

void __fastcall WallRecordSetSelected(void* self, void* edx, int selected)
{
    (void)edx;
    WallAdd("setSelected id=" + Num(WallControlId(self)) + " selected=" + Num(selected));
}

__declspec(noinline) void ProbeWallSetSelected(CUIControlButton3State* self, int selected)
{
    self->CUIControlButton3State::SetSelected(selected);
    g_wallProbeSink = 20;
}

constexpr uintptr_t kOrigSetSelected = 0x4D5AE0;

void WallUpdateClassSelectionPanelCase(CaseContext& ctx)
{
    const WallAlignmentTables tables = BuildWallAlignmentTables();
    struct Arm {
        BYTE screenClass;
        BYTE race;
        BYTE alignment;
        int spriteLevel;
        int tempLevel;
        bool fallen;
        int buttonClass; // class level to place in sprite derived stats
    };
    const Arm arms[] = {
        { 3, CAIOBJECTTYPE_R_HUMAN, CAIOBJECTTYPE_LAWFUL_GOOD, 2, 1, false, 3 },
        { 3, CAIOBJECTTYPE_R_HUMAN, CAIOBJECTTYPE_LAWFUL_GOOD, 2, 3, false, 1 },
        { 0, CAIOBJECTTYPE_R_ELF, CAIOBJECTTYPE_NEUTRAL, 1, 1, false, 6 },
        { 7, CAIOBJECTTYPE_R_HALFLING, CAIOBJECTTYPE_CHAOTIC_GOOD, 3, 1, true, 7 },
        { 8, CAIOBJECTTYPE_R_HUMAN, CAIOBJECTTYPE_NEUTRAL_EVIL, 2, 2, true, 8 },
        { 11, CAIOBJECTTYPE_R_GOBLIN, CAIOBJECTTYPE_LAWFUL_NEUTRAL, 2, 1, false, 11 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("class panel screen class " + Num(arm.screenClass) + ", race " + Num(arm.race) + ", button class "
            + Num(arm.buttonClass) + ", temp level " + Num(arm.tempLevel));
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            InstallWallAlignmentOriginal(engine.game, tables);
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<uint8_t>(engine.screen + kClassOffset, arm.screenClass);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(sprite + kSpriteDerivedStatsOffset, nullptr);
            Put<uint8_t>(sprite + 0x3E36 + 6, arm.race);
            Put<uint8_t>(sprite + 0x3E36 + 8, 1);
            Put<uint8_t>(sprite + 0x3E36 + 0x15, arm.alignment);
            Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + 0x46, static_cast<uint8_t>(arm.spriteLevel));
            Put<uint32_t>(sprite + kSpriteDerivedStatsOffset + 0x64, 0);
            if (arm.buttonClass >= 1 && arm.buttonClass <= 11) {
                Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + 0x47 + arm.buttonClass - 1, 1);
            }
            Put<uint8_t>(sprite + kSpriteBaseStats + 0x2FB, arm.fallen ? 0x0C : 0);
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 1);
            uint8_t* tempDerived = OriginalBlock(0x800);
            Put<uint8_t>(tempDerived + 0x46, static_cast<uint8_t>(arm.tempLevel));
            Put<uint32_t>(engine.screen + kTempDerivedStatsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempDerived)));
            uint8_t* panel = MakePanelBlock(54);
            std::vector<uint8_t*> controls;
            controls.push_back(WallMakeControl(0, panel, 0, 0));
            controls.push_back(WallMakeControl(27, panel, 0, 0));
            controls.push_back(WallMakeControl(14, panel, 0, 0));
            for (DWORD id = 2; id <= 12; id++) {
                controls.push_back(WallMakeControl(id, panel, 0, 0));
            }
            std::vector<const uint8_t*> raw(controls.begin(), controls.end());
            PutListObject(panel + 4, raw.data(), raw.size());
            std::vector<uint8_t*> panels = { panel };
            WallAttachOriginalPanels(engine.screen, panels);
            WallSetOriginalPopup(engine.screen, panel);
            g_wallLog.clear();
            oracle_test::EntryPatch labelPatch(kOrigUpdateLabel, reinterpret_cast<const void*>(&WallRecordUpdateLabelOriginal));
            oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
            oracle_test::EntryPatch selectPatch(kOrigSetSelected, reinterpret_cast<const void*>(&WallRecordSetSelected));
            reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(0x5E8B70)(engine.screen, nullptr, sprite);
            originalLog = g_wallLog;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        InstallWallAlignmentOurs(our.Game(), tables);
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        our.Screen()->m_nClass = arm.screenClass;
        our.Screen()->m_nSelectedCharacter = 0;
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        new (&sprite->m_derivedStats) CDerivedStats();
        sprite->m_startTypeAI.m_nRace = arm.race;
        sprite->m_startTypeAI.m_nClass = 1;
        sprite->m_startTypeAI.m_nAlignment = arm.alignment;
        sprite->m_derivedStats.m_nLevel = static_cast<BYTE>(arm.spriteLevel);
        sprite->m_derivedStats.m_nXP = 0;
        if (arm.buttonClass >= 1 && arm.buttonClass <= 11) {
            sprite->m_derivedStats.m_nClassLevels[arm.buttonClass - 1] = 1;
        }
        sprite->m_baseStats.field_2FB = arm.fallen ? 0x0C : 0;
        WallInitOursArray(our.Game(), sprite, 1);
        auto* tempDerived = reinterpret_cast<CDerivedStats*>(new uint8_t[sizeof(CDerivedStats)]());
        tempDerived->m_nLevel = static_cast<BYTE>(arm.tempLevel);
        our.Screen()->m_pTempDerivedStats = tempDerived;
        uint8_t* panel = MakePanelBlock(54);
        std::vector<uint8_t*> controls;
        controls.push_back(WallMakeControl(0, panel, 0, 0));
        controls.push_back(WallMakeControl(27, panel, 0, 0));
        controls.push_back(WallMakeControl(14, panel, 0, 0));
        for (DWORD id = 2; id <= 12; id++) {
            controls.push_back(WallMakeControl(id, panel, 0, 0));
        }
        uint8_t* panelPtr = WallMakePanel(54, controls);
        std::vector<uint8_t*> panels = { panelPtr };
        WallAttachOursPanels(our.Screen(), panels);
        our.Screen()->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panelPtr));
        g_wallLog.clear();
        oracle_test::EntryPatch labelPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateLabel)),
            reinterpret_cast<const void*>(&WallRecordUpdateLabelOurs));
        oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
            reinterpret_cast<const void*>(&WallRecordSetEnabled));
        oracle_test::EntryPatch selectPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetSelected)),
            reinterpret_cast<const void*>(&WallRecordSetSelected));
        our.Screen()->UpdateClassSelectionPanel(sprite);
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// ---------------------------------------------------------------------------
// Wall attack 2A: the 14 remaining character-screen rows.

std::string WallReadCString(const void* cstr)
{
    if (cstr == nullptr) {
        return "<null>";
    }
    const char* chars = *reinterpret_cast<const char* const*>(cstr);
    if (chars == nullptr) {
        return "<empty>";
    }
    return std::string(chars);
}

std::string WallRefString(const void* ref)
{
    if (ref == nullptr) {
        return "<null>";
    }
    const uint8_t* bytes = static_cast<const uint8_t*>(ref);
    std::string text;
    for (int i = 0; i < 8 && bytes[i] != 0; i++) {
        text.push_back(static_cast<char>(bytes[i]));
    }
    return text;
}

void* __cdecl WallRecordFetchStringOriginal(void* sret, uint32_t id)
{
    std::string text = "S" + std::to_string(id);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(sret, nullptr, text.c_str());
    return sret;
}

void* __cdecl WallRecordFetchStringOurs(void* sret, uint32_t id)
{
    std::string text = "S" + std::to_string(id);
    new (sret) CString(text.c_str());
    return sret;
}

__declspec(noinline) CString B2ProbeFetchString(DWORD id)
{
    return CBaldurEngine::FetchString(id);
}

constexpr uintptr_t kOrigFetchString = 0x427B60;
constexpr uintptr_t kOrigDisplayString = 0x4E20F0;
constexpr uintptr_t kOrigUpdateTextNoTrim = 0x427D60;

uintptr_t __fastcall WallRecordDisplayString(void* self, void* edx, const void* label, const void* text,
    uint32_t labelColor, uint32_t textColor, int32_t marker, int a6, int bTrim)
{
    (void)edx;
    WallAdd("display self=" + Num(WallSelfTag(self)) + " label=" + WallReadCString(label) + " text="
        + WallReadCString(text) + " lc=" + Num(labelColor) + " tc=" + Num(textColor) + " marker=" + Num(marker)
        + " a6=" + Num(a6) + " trim=" + Num(bTrim));
    return 0;
}

__declspec(noinline) POSITION B2ProbeDisplayString(CUIControlTextDisplay* self, const CString& label,
    const CString& text, COLORREF labelColor, COLORREF textColor, LONG marker, BOOLEAN a6, BOOLEAN bTrim)
{
    return self->DisplayString(label, text, labelColor, textColor, marker, a6, bTrim);
}

void WallLogTextNoTrim(void* pText, const char* format, va_list* args)
{
    char buffer[512];
    buffer[0] = '\0';
    if (format != nullptr) {
        std::vsnprintf(buffer, sizeof(buffer), format, *args);
    }
    WallAdd(std::string("textNoTrim=") + Num(WallSelfTag(pText)) + " s=" + buffer);
}

void __cdecl WallRecordUpdateTextNoTrimOurs(void* pText, const char* format, ...)
{
    va_list args;
    va_start(args, format);
    WallLogTextNoTrim(pText, format, &args);
    va_end(args);
}

void __cdecl WallRecordUpdateTextNoTrimOriginal(void* self, void* pText, const char* format, ...)
{
    (void)self;
    va_list args;
    va_start(args, format);
    WallLogTextNoTrim(pText, format, &args);
    va_end(args);
}

__declspec(noinline) void B2ProbeUpdateTextNoTrim(CUIControlTextDisplay* pText)
{
    CBaldurEngine::UpdateTextNoTrim(pText, "%s", "x");
    g_wallProbeSink = 108;
}

void* __fastcall WallRecordGetAIType(void*, void*)
{
    return g_wallTypeAI;
}

void __fastcall WallRecordSetScript(void* self, void* edx, int level, void* script)
{
    (void)edx;
    WallAdd(std::string("setScript self=") + (self == g_wallSprite ? "1" : "0") + " level=" + Num(level)
        + " script=" + (script != nullptr ? "1" : "0"));
}

void __fastcall WallRecordClearActions(void* self, void* edx, int flag)
{
    (void)edx;
    WallAdd(std::string("clearActions self=") + (self == g_wallSprite ? "1" : "0") + " flag=" + Num(flag));
}

void __fastcall WallRecordSetCurrAction(void* self, void* edx, const void* action)
{
    (void)edx;
    WallAdd(std::string("setCurrAction self=") + (self == g_wallSprite ? "1" : "0") + " action="
        + (action != nullptr ? "1" : "0"));
}

void** WallFullSpriteVtable()
{
    static void* slots[0x180 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&WallNeutralStub);
        }
        slots[0x10 / 4] = reinterpret_cast<void*>(&WallRecordGetAIType);
        slots[0x6C / 4] = reinterpret_cast<void*>(&WallRecordClearActions);
        slots[0x90 / 4] = reinterpret_cast<void*>(&WallRecordSetCurrAction);
        slots[0x94 / 4] = reinterpret_cast<void*>(&WallRecordSetScript);
        slots[0xBC / 4] = reinterpret_cast<void*>(&WallRecordSetAIType);
        initialized = true;
    }
    return slots;
}

// --- 0x5E1910 CScreenCharacter::SummonNextPopup ----------------------------

uint32_t g_wallAllowPopup;

int32_t __fastcall WallRecordCheckSummonPopup(void* self, void* edx, uint32_t id, void* sprite)
{
    (void)edx;

    WallAdd(std::string("check self=") + (self == g_wallScreen ? "1" : "0") + " popup=" + Num(id) + " sprite="
        + (sprite == g_wallSprite ? "1" : "0"));
    return id == g_wallAllowPopup ? 1 : 0;
}

__declspec(noinline) int32_t B2ProbeCheckSummonPopup(CScreenCharacter* self, DWORD id, CGameSprite* sprite)
{
    const int32_t result = self->CheckSummonPopup(id, sprite) ? 1 : 0;
    g_wallProbeSink = 101;
    return result;
}

void __fastcall WallRecordSummonPopup(void* self, void* edx, uint32_t id, void* sprite, int a3)
{
    (void)edx;
    WallAdd(std::string("summon self=") + (self == g_wallScreen ? "1" : "0") + " popup=" + Num(id) + " sprite="
        + (sprite == g_wallSprite ? "1" : "0") + " a3=" + Num(a3));
}

__declspec(noinline) void B2ProbeSummonPopup(CScreenCharacter* self, DWORD id, CGameSprite* sprite, int a3)
{
    self->SummonPopup(id, sprite, a3);
    g_wallProbeSink = 102;
}

void __fastcall WallRecordLevelUp(void* self, void* edx, void* sprite)
{
    (void)edx;

    WallAdd(std::string("levelUp self=") + (self == g_wallScreen ? "1" : "0") + " sprite="
        + (sprite == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeLevelUp(CScreenCharacter* self, CGameSprite* sprite)
{
    self->LevelUp(sprite);
    g_wallProbeSink = 103;
}

void __fastcall WallRecordDismissPopupOriginal(void* self, void* edx, void* sprite)
{
    (void)edx;
    WallAdd(std::string("dismiss self=") + (self == g_wallScreen ? "1" : "0") + " sprite="
        + (sprite == g_wallSprite ? "1" : "0"));
    Put<uint32_t>(static_cast<uint8_t*>(self) + kPopupStackOffset, 0);
}

void __fastcall WallRecordDismissPopupOurs(void* self, void* edx, void* sprite)
{
    (void)edx;
    WallAdd(std::string("dismiss self=") + (self == g_wallScreen ? "1" : "0") + " sprite="
        + (sprite == g_wallSprite ? "1" : "0"));
    auto* screen = reinterpret_cast<CScreenCharacter*>(self);
    if (screen->m_lPopupStack.GetTailPosition() != NULL) {
        screen->m_lPopupStack.RemoveTail();
    }
}

__declspec(noinline) void B2ProbeDismissPopup(CScreenCharacter* self, CGameSprite* sprite)
{
    self->DismissPopup(sprite);
    g_wallProbeSink = 104;
}

constexpr uintptr_t kOrigCheckSummonPopup = 0x5E0FD0;
constexpr uintptr_t kOrigSummonPopup = 0x5E0E70;
constexpr uintptr_t kOrigLevelUp = 0x5E56F0;
constexpr uintptr_t kOrigDismissPopup = 0x5E1DF0;

void WallSummonNextPopupCase(CaseContext& ctx)
{
    const uint32_t popups[] = { 2, 6, 7, 8, 16, 54, 55, 56 };
    for (uint32_t start : popups) {
        for (uint32_t allowed : { 0u, 2u, 6u, 7u, 8u, 16u, 54u, 55u, 56u }) {
            for (int stack : { 0, 1 }) {
                if (stack == 1 && start != 2) {
                    continue;
                }
                ctx.SetInputs("start " + Num(start) + ", allow " + Num(allowed) + ", stack " + Num(stack));
                int32_t originalResult = 0;
                std::vector<std::string> originalLog;
                ctx.CallOriginal([&] {
                    const OriginalEngine engine = BuildOriginalEngine();
                    uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
                    if (stack != 0) {
                        uint8_t* panel = MakePanelBlock(54);
                        uint8_t* node = OriginalBlock(kListNodeBlock);
                        Put<uint32_t>(node + kNodeDataOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
                        Put<uint32_t>(engine.screen + kPopupStackOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
                    }
                    g_wallScreen = engine.screen;
                    g_wallSprite = sprite;
                    g_wallAllowPopup = allowed;
                    g_wallLog.clear();
                    oracle_test::EntryPatch checkPatch(kOrigCheckSummonPopup,
                        reinterpret_cast<const void*>(&WallRecordCheckSummonPopup));
                    oracle_test::EntryPatch summonPatch(kOrigSummonPopup,
                        reinterpret_cast<const void*>(&WallRecordSummonPopup));
                    oracle_test::EntryPatch levelPatch(kOrigLevelUp, reinterpret_cast<const void*>(&WallRecordLevelUp));
                    oracle_test::EntryPatch dismissPatch(kOrigDismissPopup,
                        reinterpret_cast<const void*>(&WallRecordDismissPopupOriginal));
                    originalResult = reinterpret_cast<int32_t(__fastcall*)(void*, void*, uint32_t, void*)>(0x5E1910)(
                        engine.screen, nullptr, start, sprite);
                    originalLog = g_wallLog;
                });

                const OurEngine our = BuildOurEngine();
                g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
                auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
                if (stack != 0) {
                    auto* panel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
                    Put<uint32_t>(reinterpret_cast<uint8_t*>(panel) + kPanelIdOffset, 54);
                    our.Screen()->m_lPopupStack.AddTail(panel);
                }
                g_wallScreen = our.screen;
                g_wallSprite = sprite;
                g_wallAllowPopup = allowed;
                g_wallLog.clear();
                oracle_test::EntryPatch checkPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCheckSummonPopup)), reinterpret_cast<const void*>(&WallRecordCheckSummonPopup));
                oracle_test::EntryPatch summonPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSummonPopup)), reinterpret_cast<const void*>(&WallRecordSummonPopup));
                oracle_test::EntryPatch levelPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeLevelUp)), reinterpret_cast<const void*>(&WallRecordLevelUp));
                oracle_test::EntryPatch dismissPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDismissPopup)), reinterpret_cast<const void*>(&WallRecordDismissPopupOurs));
                const int32_t oursResult = our.Screen()->SummonNextPopup(start, sprite) ? 1 : 0;
                const std::vector<std::string> oursLog = g_wallLog;
                ctx.CountInputs(1);
                oracle::Compare(ctx, originalResult, oursResult);
                WallCompareLog(ctx, originalLog, oursLog);
                g_pBaldurChitin = nullptr;
                g_pChitin = nullptr;
            }
        }
    }
}

// --- 0x5E4560 CScreenCharacter::sub_5E4560 ---------------------------------

uint8_t g_wallSheetSuccess;

void* __fastcall WallRecordSub5EFFD0Original(void* self, void* edx, void* sret, uint8_t* success)
{
    (void)edx;
    WallAdd(std::string("sub5EFFD0 self=") + (self == g_wallScreen ? "1" : "0") + " success="
        + Num(g_wallSheetSuccess));
    *success = g_wallSheetSuccess;
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(sret, nullptr, g_wallFileName.c_str());
    return sret;
}

void* __fastcall WallRecordSub5EFFD0Ours(void* self, void* edx, void* sret, uint8_t* success)
{
    (void)edx;
    WallAdd(std::string("sub5EFFD0 self=") + (self == g_wallScreen ? "1" : "0") + " success="
        + Num(g_wallSheetSuccess));
    *success = g_wallSheetSuccess;
    new (sret) CString(g_wallFileName.c_str());
    return sret;
}

__declspec(noinline) CString B2ProbeSub5EFFD0(CScreenCharacter* self, BYTE* success)
{
    const CString result = self->sub_5EFFD0(*success);
    g_wallProbeSink = 105;
    return result;
}

uintptr_t __fastcall WallRecordWorldDisplayText(void* self, void* edx, const void* name, const void* text,
    uint32_t nameColor, uint32_t textColor, int32_t marker, int moveToTop)
{
    (void)edx;
    WallAdd(std::string("worldText self=") + (self == g_wallWorld ? "1" : "0") + " name=" + WallReadCString(name)
        + " text=" + WallReadCString(text) + " nc=" + Num(nameColor) + " tc=" + Num(textColor) + " marker="
        + Num(marker) + " top=" + Num(moveToTop));
    return 0;
}

__declspec(noinline) POSITION B2ProbeWorldDisplayText(CScreenWorld* self, const CString& name, const CString& text,
    COLORREF nameColor, COLORREF textColor, LONG marker, BOOLEAN moveToTop)
{
    const POSITION result = self->DisplayText(name, text, nameColor, textColor, marker, moveToTop);
    g_wallProbeSink = 106;
    return result;
}

constexpr uintptr_t kOrigSub5EFFD0 = 0x5EFFD0;
constexpr uintptr_t kOrigWorldDisplayText = 0x692290;

void WallTextCharacterSheetCase(CaseContext& ctx)
{
    struct Arm {
        uint8_t success;
        const char* file;
    };
    const Arm arms[] = {
        { 1, "sheet.txt " },
        { 1, "...\\SAVE\\hero.txt " },
        { 0, "sheet.txt " },
        { 0, "C:\\long\\error.txt " },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs(std::string("success ") + Num(arm.success) + ", file " + arm.file);
        g_wallSheetSuccess = arm.success;
        g_wallFileName = arm.file;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* world = OriginalBlock(0x80);
            Put<uint32_t>(engine.chitin + 0x1C88, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(world)));
            g_wallScreen = engine.screen;
            g_wallWorld = world;
            g_wallLog.clear();
            oracle_test::EntryPatch sheetPatch(kOrigSub5EFFD0,
                reinterpret_cast<const void*>(&WallRecordSub5EFFD0Original));
            oracle_test::EntryPatch fetchPatch(kOrigTlkFetch, reinterpret_cast<const void*>(&WallRecordTlkFetch));
            oracle_test::EntryPatch textPatch(kOrigWorldDisplayText,
                reinterpret_cast<const void*>(&WallRecordWorldDisplayText));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x5E4560)(engine.screen, nullptr);
            originalLog = g_wallLog;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        uint8_t* world = new uint8_t[sizeof(CScreenWorld)]();
        our.Chitin()->m_pEngineWorld = reinterpret_cast<CScreenWorld*>(world);
        g_wallScreen = our.screen;
        g_wallWorld = world;
        g_wallLog.clear();
        oracle_test::EntryPatch sheetPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSub5EFFD0)), reinterpret_cast<const void*>(&WallRecordSub5EFFD0Ours));
        oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallTlkFetch)), reinterpret_cast<const void*>(&WallRecordTlkFetch));
        oracle_test::EntryPatch textPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeWorldDisplayText)), reinterpret_cast<const void*>(&WallRecordWorldDisplayText));
        our.Screen()->sub_5E4560();
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5EC420 CUIControlButtonCharacter5EBC60::Render ----------------------

int32_t g_wallBaseRenderResult;

int32_t __fastcall WallRecord3StateRender(void* self, void* edx, int bForce)
{
    (void)edx;
    WallAdd(std::string("baseRender self=") + (self == g_wallControl ? "1" : "0") + " force=" + Num(bForce));
    return g_wallBaseRenderResult;
}

__declspec(noinline) int32_t B2Probe3StateRender(CUIControlButton3State* self, BOOL bForce)
{
    return self->CUIControlButton3State::Render(bForce) ? 1 : 0;
}

void WallLogRenderIcon(int a1, const void* pos, const void* size, const void* rect,
    const void* resref, int doubleSize, uint32_t flags, int count, int forceCount, int secondCount,
    int forceSecond, uint32_t tint)
{
    (void)a1;
    const int32_t* p = static_cast<const int32_t*>(pos);
    const int32_t* z = static_cast<const int32_t*>(size);
    const int32_t* r = static_cast<const int32_t*>(rect);
    const uint8_t* rr = static_cast<const uint8_t*>(resref);
    std::string res;
    if (rr != nullptr) {
        for (int i = 0; i < 8 && rr[i] != 0; i++) {
            res.push_back(static_cast<char>(rr[i]));
        }
    }
    WallAdd("renderIcon a1=" + Num(a1) + " pos=" + Num(p != nullptr ? p[0] : 0) + ","
        + Num(p != nullptr ? p[1] : 0) + " size=" + Num(z != nullptr ? z[0] : 0) + ","
        + Num(z != nullptr ? z[1] : 0) + " rect=" + Num(r != nullptr ? r[0] : 0) + ","
        + Num(r != nullptr ? r[1] : 0) + "," + Num(r != nullptr ? r[2] : 0) + ","
        + Num(r != nullptr ? r[3] : 0) + " res=" + res + " dbl=" + Num(doubleSize) + " flags=" + Num(flags)
        + " count=" + Num(count) + " fc=" + Num(forceCount) + " c2=" + Num(secondCount) + " fs="
        + Num(forceSecond) + " tint=" + Num(tint));
}

void __stdcall WallRecordRenderIconOriginal(int a1, const void* pos, const void* size, const void* rect,
    const void* resref, int doubleSize, uint32_t flags, int count, int forceCount, int secondCount,
    int forceSecond, uint32_t tint)
{
    WallLogRenderIcon(a1, pos, size, rect, resref, doubleSize, flags, count, forceCount, secondCount,
        forceSecond, tint);
}

void __cdecl WallRecordRenderIconOurs(int a1, const void* pos, const void* size, const void* rect,
    const void* resref, int doubleSize, uint32_t flags, int count, int forceCount, int secondCount,
    int forceSecond, uint32_t tint)
{
    WallLogRenderIcon(a1, pos, size, rect, resref, doubleSize, flags, count, forceCount, secondCount,
        forceSecond, tint);
}

CPoint g_b2ProbePos(1, 2);
CSize g_b2ProbeSize(3, 4);
CRect g_b2ProbeRect(0, 0, 5, 5);
CResRef g_b2ProbeResRef("X");

__declspec(noinline) void B2ProbeRenderIcon()
{
    CIcon::RenderIcon(0, g_b2ProbePos, g_b2ProbeSize, g_b2ProbeRect, g_b2ProbeResRef, FALSE, 0, 0, FALSE, 0,
        FALSE, 0);
    g_wallProbeSink = 107;
}

constexpr uintptr_t kOrig3StateRender = 0x4D5B20;
constexpr uintptr_t kOrigRenderIcon = 0x4E66E0;

void WallCharacterSpellRenderCase(CaseContext& ctx)
{
    struct Arm {
        int active;
        int inactiveRender;
        int renderCount;
        int force;
        const char* spell;
        const char* icon;
        int pressed;
        int enabled;
        int doubleSize;
        int baseResult;
        int originX;
        int originY;
        int dirtyLeft;
        int dirtyTop;
    };
    const Arm arms[] = {
        { 0, 0, 1, 1, "SPWI101", "SPWI101B", 0, 1, 0, 1, 0, 0, 0, 0 },
        { 0, 1, 1, 1, "SPWI101", "SPWI101B", 0, 1, 0, 1, 0, 0, 0, 0 },
        { 1, 0, 0, 0, "SPWI101", "SPWI101B", 0, 1, 0, 1, 0, 0, 0, 0 },
        { 1, 0, 0, 1, "SPWI101", "SPWI101B", 0, 1, 0, 0, 0, 0, 0, 0 },
        { 1, 0, 1, 0, "SPWI101", "SPWI101B", 0, 1, 0, 1, 10, 20, 5, 6 },
        { 1, 0, 1, 1, "", "", 0, 1, 0, 1, 10, 20, 5, 6 },
        { 1, 0, 1, 1, "SPWI101", "", 0, 1, 0, 1, 10, 20, 5, 6 },
        { 1, 0, 1, 1, "", "SPWI101B", 0, 1, 0, 1, 10, 20, 5, 6 },
        { 1, 0, 1, 1, "SPWI101", "SPWI101B", 1, 0, 1, 1, 10, 20, 5, 6 },
        { 1, 0, 1, 1, "SPWI101", "SPWI101B", 0, 1, 1, 1, 0, 0, 10, 20 },
        { 1, 0, 1, 1, "SPWI101", "SPWI101B", 0, 1, 0, 1, 30, 40, 40, 40 },
        { 1, 0, 1, 1, "spwi101", "spwi101b", 1, 1, 0, 1, 10, 20, 5, 6 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs(std::string("active ") + Num(arm.active) + ", inactive " + Num(arm.inactiveRender)
            + ", renderCount " + Num(arm.renderCount) + ", force " + Num(arm.force) + ", spell " + arm.spell
            + ", icon " + arm.icon + ", pressed " + Num(arm.pressed) + ", enabled " + Num(arm.enabled)
            + ", double " + Num(arm.doubleSize) + ", base " + Num(arm.baseResult) + ", origin "
            + Num(arm.originX) + "," + Num(arm.originY) + ", dirty " + Num(arm.dirtyLeft) + ","
            + Num(arm.dirtyTop));
        int32_t originalResult = 0;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* manager = OriginalBlock(0x100);
            Put<int32_t>(manager + 0xAA, arm.doubleSize);
            uint8_t* panel = MakePanelBlock(1);
            Put<uint32_t>(panel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(manager)));
            Put<int32_t>(panel + 0x24, 100);
            Put<int32_t>(panel + 0x28, 200);
            uint8_t* control = OriginalBlock(0x700);
            Put<uint32_t>(control + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            Put<int32_t>(control + 0xE, arm.originX);
            Put<int32_t>(control + 0x12, arm.originY);
            Put<int32_t>(control + 0x16, 30);
            Put<int32_t>(control + 0x1A, 40);
            Put<uint8_t>(control + 0x1E, static_cast<uint8_t>(arm.active));
            Put<int32_t>(control + 0x22, arm.dirtyLeft);
            Put<int32_t>(control + 0x26, arm.dirtyTop);
            Put<int32_t>(control + 0x2A, 200);
            Put<int32_t>(control + 0x2E, 200);
            Put<int32_t>(control + 0x32, arm.inactiveRender);
            Put<int16_t>(control + 0x132, static_cast<int16_t>(arm.renderCount));
            Put<int32_t>(control + 0x134, arm.pressed);
            Put<int32_t>(control + 0x646, arm.enabled);
            std::memset(control + 0x66E, 0, 8);
            std::memset(control + 0x676, 0, 8);
            std::memcpy(control + 0x66E, arm.icon, std::strlen(arm.icon));
            std::memcpy(control + 0x676, arm.spell, std::strlen(arm.spell));
            g_wallControl = control;
            g_wallBaseRenderResult = arm.baseResult;
            g_wallLog.clear();
            oracle_test::EntryPatch basePatch(kOrig3StateRender, reinterpret_cast<const void*>(&WallRecord3StateRender));
            oracle_test::EntryPatch iconPatch(kOrigRenderIcon, reinterpret_cast<const void*>(&WallRecordRenderIconOriginal));
            originalResult = reinterpret_cast<int32_t(__fastcall*)(void*, void*, int)>(0x5EC420)(control, nullptr, arm.force)
                ? 1
                : 0;
            originalLog = g_wallLog;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        uint8_t* manager = new uint8_t[0x100]();
        Put<int32_t>(manager + 0xAA, arm.doubleSize);
        uint8_t* panel = MakePanelBlock(1);
        Put<uint32_t>(panel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(manager)));
        Put<int32_t>(panel + 0x24, 100);
        Put<int32_t>(panel + 0x28, 200);
        uint8_t* control = new uint8_t[0x700]();
        Put<uint32_t>(control + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<int32_t>(control + 0xE, arm.originX);
        Put<int32_t>(control + 0x12, arm.originY);
        Put<int32_t>(control + 0x16, 30);
        Put<int32_t>(control + 0x1A, 40);
        Put<uint8_t>(control + 0x1E, static_cast<uint8_t>(arm.active));
        Put<int32_t>(control + 0x22, arm.dirtyLeft);
        Put<int32_t>(control + 0x26, arm.dirtyTop);
        Put<int32_t>(control + 0x2A, 200);
        Put<int32_t>(control + 0x2E, 200);
        Put<int32_t>(control + 0x32, arm.inactiveRender);
        Put<int16_t>(control + 0x132, static_cast<int16_t>(arm.renderCount));
        Put<int32_t>(control + 0x134, arm.pressed);
        Put<int32_t>(control + 0x646, arm.enabled);
        std::memset(control + 0x66E, 0, 8);
        std::memset(control + 0x676, 0, 8);
        std::memcpy(control + 0x66E, arm.icon, std::strlen(arm.icon));
        std::memcpy(control + 0x676, arm.spell, std::strlen(arm.spell));
        g_wallControl = control;
        g_wallBaseRenderResult = arm.baseResult;
        g_wallLog.clear();
        oracle_test::EntryPatch basePatch(WallOurAddress(reinterpret_cast<const void*>(&B2Probe3StateRender)), reinterpret_cast<const void*>(&WallRecord3StateRender));
        oracle_test::EntryPatch iconPatch(reinterpret_cast<uintptr_t>(&CIcon::RenderIcon), reinterpret_cast<const void*>(&WallRecordRenderIconOurs));
        const int32_t oursResult = reinterpret_cast<CUIControlButtonCharacter5EBC60*>(control)
                                       ->CUIControlButtonCharacter5EBC60::Render(arm.force)
            ? 1
            : 0;
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5D8EA0 CScreenCharacter::LevelUpStartAbilities -----------------------

CString g_b2SaveName("FORTITUDE");

void __fastcall WallRecordGetNextLevel(void* self, void* edx, uint32_t classArg, void* dstats, void* sprite)
{
    (void)self;
    (void)edx;
    uint8_t* d = static_cast<uint8_t*>(dstats);
    const uint8_t nClass = static_cast<uint8_t>(classArg & 0xFF);
    d[0x46] = static_cast<uint8_t>(d[0x46] + 1);
    if (nClass >= 1 && nClass <= 11) {
        d[0x47 + nClass - 1] = static_cast<uint8_t>(d[0x47 + nClass - 1] + 1);
    }
    WallAdd(std::string("getNextLevel class=") + Num(nClass) + " level=" + Num(d[0x46]) + " sprite="
        + (sprite == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeGetNextLevel(CRuleTables* self, BYTE nClass, CDerivedStats& DStats, CGameSprite* sprite)
{
    self->GetNextLevel(nClass, DStats, sprite);
    g_wallProbeSink = 110;
}

int32_t __fastcall WallRecordGetSavingThrow(void* self, void* edx, const void* typeAI, void* dstats,
    uint32_t abilityArg, const void* saveName)
{
    (void)self;
    (void)edx;
    const uint8_t* t = static_cast<const uint8_t*>(typeAI);
    const uint8_t* d = static_cast<const uint8_t*>(dstats);
    std::string name = WallReadCString(saveName);
    int type = 0;
    if (!name.empty()) {
        char c = name[0];
        type = (c == 'F' || c == 'f') ? 0 : ((c == 'R' || c == 'r') ? 1 : 2);
    }
    const uint32_t ability = abilityArg & 0xFF;
    const uint32_t level = d[0x46];
    WallAdd("save type=" + Num(type) + " ability=" + Num(ability) + " level=" + Num(level) + " race="
        + Num(t[6]) + " sub=" + Num(t[7]) + " class=" + Num(t[8]) + " gender=" + Num(t[0x14]) + " align="
        + Num(t[0x15]));
    return static_cast<int32_t>(type * 10 + ability + level);
}

__declspec(noinline) int32_t B2ProbeGetSavingThrow(CRuleTables* self, const CAIObjectType& typeAI,
    CDerivedStats& DStats, BYTE nCON, const CString& sSavingThrow)
{
    const int32_t result = self->GetSavingThrow(typeAI, DStats, nCON, sSavingThrow);
    g_wallProbeSink = 111;
    return result;
}

int32_t __fastcall WallRecordGetStartingHitPoints(void* self, void* edx, const void* typeAI, void* oldDStats,
    void* newDStats, uint32_t conArg)
{
    (void)self;
    (void)edx;
    const uint8_t* t = static_cast<const uint8_t*>(typeAI);
    const uint8_t* oldD = static_cast<const uint8_t*>(oldDStats);
    const uint8_t* newD = static_cast<const uint8_t*>(newDStats);
    const uint32_t con = conArg & 0xFF;
    WallAdd("hitPoints race=" + Num(t[6]) + " sub=" + Num(t[7]) + " oldLevel=" + Num(oldD[0x46]) + " newLevel="
        + Num(newD[0x46]) + " con=" + Num(con));
    return static_cast<int32_t>(5 + (con & 0x0F) + newD[0x46]);
}

__declspec(noinline) int32_t B2ProbeGetStartingHitPoints(CRuleTables* self, const CAIObjectType& typeAI,
    CDerivedStats& oldDStats, CDerivedStats& newDStats, BYTE nCON)
{
    const int32_t result = self->GetStartingHitPoints(typeAI, oldDStats, newDStats, nCON);
    g_wallProbeSink = 112;
    return result;
}

void __fastcall WallRecordSub546B60(void* self, void* edx, void* sprite, int* a2, int* a3, int* a4, int a5)
{
    (void)self;
    (void)edx;
    WallAdd(std::string("attack sprite=") + (sprite == g_wallSprite ? "1" : "0") + " main=" + Num(a5));
    if (a2 != nullptr) {
        *a2 = 13;
    }
    if (a3 != nullptr) {
        *a3 = 3;
    }
    if (a4 != nullptr) {
        *a4 = 4;
    }
}

__declspec(noinline) void B2ProbeSub546B60(CRuleTables* self, CGameSprite* sprite, int& a2, int& a3, int& a4, BOOL a5)
{
    self->sub_546B60(sprite, a2, a3, a4, a5);
    g_wallProbeSink = 113;
}

int32_t __fastcall WallRecordGetLayOnHands(void* self, void* edx, const void* typeAI, void* dstats)
{
    (void)self;
    (void)edx;
    const uint8_t* t = static_cast<const uint8_t*>(typeAI);
    const uint8_t* d = static_cast<const uint8_t*>(dstats);
    WallAdd("layOnHands race=" + Num(t[6]) + " sub=" + Num(t[7]) + " level=" + Num(d[0x46]));
    return static_cast<int32_t>(9 + d[0x46]);
}

__declspec(noinline) int32_t B2ProbeGetLayOnHands(CRuleTables* self, const CAIObjectType& typeAI, CDerivedStats& DStats)
{
    const int32_t result = self->GetLayOnHandsAmount(typeAI, DStats);
    g_wallProbeSink = 114;
    return result;
}

constexpr uintptr_t kOrigGetNextLevel = 0x5437E0;
constexpr uintptr_t kOrigGetSavingThrow = 0x5429B0;
constexpr uintptr_t kOrigGetStartingHitPoints = 0x542FA0;
constexpr uintptr_t kOrigSub546B60 = 0x546B60;
constexpr uintptr_t kOrigGetLayOnHands = 0x544930;

void WallLevelUpStartAbilitiesCase(CaseContext& ctx)
{
    struct Arm {
        BYTE nClass;
        int level;
        int oldAbilities[6];
        int newAbilities[6];
        int hitPoints;
        int maxHitPointsBase;
        BYTE saves[3];
        BYTE attackBase;
        int maxHP;
    };
    const Arm arms[] = {
        { 5, 3, { 10, 11, 12, 13, 14, 15 }, { 14, 9, 16, 10, 10, 8 }, 20, 20, { 2, 3, 4 }, 1, 20 },
        { 11, 2, { 8, 8, 8, 8, 8, 8 }, { 18, 6, 10, 6, 17, 6 }, 12, 12, { 5, 1, 0 }, 0, 12 },
        { 2, 5, { 12, 12, 12, 12, 12, 12 }, { 12, 12, 12, 12, 12, 12 }, 30, 30, { 1, 1, 1 }, 3, 30 },
        { 8, 4, { 15, 13, 11, 9, 7, 5 }, { 5, 7, 9, 11, 13, 15 }, 9, 14, { 7, 6, 5 }, 4, 14 },
        { 1, 6, { 3, 16, 18, 2, 17, 14 }, { 16, 3, 2, 18, 14, 17 }, 25, 26, { 0, 9, 8 }, 2, 26 },
        { 9, 1, { 10, 10, 10, 10, 10, 10 }, { 11, 9, 13, 10, 12, 10 }, 4, 4, { 0, 0, 0 }, 0, 4 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("class " + Num(arm.nClass) + ", level " + Num(arm.level) + ", HP " + Num(arm.hitPoints)
            + ", CON old/new " + Num(arm.oldAbilities[2]) + "/" + Num(arm.newAbilities[2]));
        std::vector<std::string> originalLog;
        struct Result {
            BYTE saves[3];
            BYTE attackBase;
            BYTE characterLevel;
            BYTE classLevels[11];
            BYTE skills[64];
            BYTE featValues[64];
            BYTE featFlags[24];
            BYTE copyFlags[24];
            BYTE copyValues[64];
            BYTE copySkills[64];
            SHORT maxHitPointsBase;
            SHORT hitPoints;
            SHORT derivedMaxHP;
            SHORT layOnHands;
            BYTE derivedLevel;
            BYTE derivedClassLevels[11];
            int field86A;
            BYTE f7282, f7283, f7284;
            int f728E;
            int f562C;
            int hpConOld;
        };
        Result original = {};
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            uint8_t* base = sprite + kSpriteBaseStats;
            uint8_t* derived = sprite + kSpriteDerivedStatsOffset;
            uint8_t* tempBase = OriginalBlock(0x37C);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(derived, nullptr);
            const int abilityOffsets[6] = { 0x25E, 0x25F, 0x260, 0x261, 0x262, 0x263 };
            for (int i = 0; i < 6; i++) {
                base[abilityOffsets[i]] = static_cast<uint8_t>(arm.newAbilities[i]);
                tempBase[abilityOffsets[i]] = static_cast<uint8_t>(arm.oldAbilities[i]);
            }
            Put<uint8_t>(base + 0x48, arm.attackBase);
            Put<uint8_t>(base + 0x4A, arm.saves[0]);
            Put<uint8_t>(base + 0x4B, arm.saves[1]);
            Put<uint8_t>(base + 0x4C, arm.saves[2]);
            Put<SHORT>(base + 0x1C, static_cast<SHORT>(arm.hitPoints));
            Put<SHORT>(base + 0x1E, static_cast<SHORT>(arm.maxHitPointsBase));
            Put<uint8_t>(base + 0x82, static_cast<uint8_t>(arm.level - 1));
            Put<uint8_t>(base + 0x83 + arm.nClass - 1, static_cast<uint8_t>(arm.level - 1));
            for (int i = 0; i < 64; i++) {
                Put<uint8_t>(base + 0x210 + i, static_cast<uint8_t>(i * 3 + 1));
                Put<uint8_t>(base + 0x1D0 + i, static_cast<uint8_t>(i * 5 + 2));
            }
            for (int i = 0; i < 24; i++) {
                Put<uint8_t>(base + 0x1B8 + i, static_cast<uint8_t>(i + 7));
            }
            Put<uint8_t>(derived + 0x46, static_cast<uint8_t>(arm.level - 1));
            Put<uint8_t>(derived + 0x47 + arm.nClass - 1, static_cast<uint8_t>(arm.level - 1));
            Put<SHORT>(derived + 0x4, static_cast<SHORT>(arm.maxHP));
            Put<SHORT>(derived + 0x94, 0);
            Put<uint8_t>(sprite + 0x3E36 + 6, 2);
            Put<uint8_t>(sprite + 0x3E36 + 7, 1);
            Put<uint8_t>(sprite + 0x3E36 + 8, 3);
            Put<uint8_t>(sprite + 0x3E36 + 0x14, 2);
            Put<uint8_t>(sprite + 0x3E36 + 0x15, 0x13);
            Put<uint8_t>(sprite + 0x3E36 + 0x18, 0x44);
            Put<uint8_t>(sprite + 0x7282, 0x11);
            Put<uint8_t>(sprite + 0x7283, 0x22);
            Put<uint8_t>(sprite + 0x7284, 0x33);
            Put<int32_t>(sprite + 0x728E, 0x44);
            Put<int32_t>(sprite + 0x562C, 0);
            Put<int32_t>(sprite + 0x7234, 77);
            Put<uint8_t>(engine.screen + kClassOffset, arm.nClass);
            Put<uint8_t>(engine.screen + 0x12C + 6, 1);
            Put<uint8_t>(engine.screen + 0x12C + 7, 0);
            Put<uint8_t>(engine.screen + 0x12C + 8, 5);
            Put<uint8_t>(engine.screen + 0x12C + 0x14, 1);
            Put<uint8_t>(engine.screen + 0x12C + 0x15, 0x11);
            Put<uint32_t>(engine.screen + kCharTempBaseStatsOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempBase)));
            Put<uint8_t>(engine.screen + 0x86A, 0);
            g_wallSprite = sprite;
            g_wallLog.clear();
            oracle_test::EntryPatch nextPatch(kOrigGetNextLevel, reinterpret_cast<const void*>(&WallRecordGetNextLevel));
            oracle_test::EntryPatch savePatch(kOrigGetSavingThrow, reinterpret_cast<const void*>(&WallRecordGetSavingThrow));
            oracle_test::EntryPatch hpPatch(kOrigGetStartingHitPoints, reinterpret_cast<const void*>(&WallRecordGetStartingHitPoints));
            oracle_test::EntryPatch attackPatch(kOrigSub546B60, reinterpret_cast<const void*>(&WallRecordSub546B60));
            oracle_test::EntryPatch layPatch(kOrigGetLayOnHands, reinterpret_cast<const void*>(&WallRecordGetLayOnHands));
            oracle_test::EntryPatch effectPatch(kOrigProcessEffectList, reinterpret_cast<const void*>(&WallRecordProcessEffectList));
            reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(0x5D8EA0)(engine.screen, nullptr, sprite);
            originalLog = g_wallLog;
            std::memcpy(original.saves, base + 0x4A, 3);
            original.attackBase = base[0x48];
            original.characterLevel = base[0x82];
            std::memcpy(original.classLevels, base + 0x83, 11);
            std::memcpy(original.skills, base + 0x210, 64);
            std::memcpy(original.featValues, base + 0x1D0, 64);
            std::memcpy(original.featFlags, base + 0x1B8, 24);
            std::memcpy(original.copyFlags, engine.screen + 0x17A8, 24);
            std::memcpy(original.copyValues, engine.screen + 0x17C0, 64);
            std::memcpy(original.copySkills, engine.screen + 0x1800, 64);
            std::memcpy(&original.maxHitPointsBase, base + 0x1E, 2);
            std::memcpy(&original.hitPoints, base + 0x1C, 2);
            std::memcpy(&original.derivedMaxHP, derived + 0x4, 2);
            std::memcpy(&original.layOnHands, derived + 0x94, 2);
            original.derivedLevel = derived[0x46];
            std::memcpy(original.derivedClassLevels, derived + 0x47, 11);
            std::memcpy(&original.field86A, engine.screen + 0x86A, 4);
            original.f7282 = sprite[0x7282];
            original.f7283 = sprite[0x7283];
            original.f7284 = sprite[0x7284];
            std::memcpy(&original.f728E, sprite + 0x728E, 4);
            std::memcpy(&original.f562C, sprite + 0x562C, 4);
            std::memcpy(&original.hpConOld, sprite + 0x7234, 4);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        auto* tempBase = reinterpret_cast<CCreatureFileHeader*>(new uint8_t[sizeof(CCreatureFileHeader)]());
        new (&sprite->m_derivedStats) CDerivedStats();
        BYTE* baseAbilities[6] = { &sprite->m_baseStats.m_STRBase, &sprite->m_baseStats.m_INTBase,
            &sprite->m_baseStats.m_WISBase, &sprite->m_baseStats.m_DEXBase, &sprite->m_baseStats.m_CONBase,
            &sprite->m_baseStats.m_CHRBase };
        BYTE* tempAbilities[6] = { &tempBase->m_STRBase, &tempBase->m_INTBase, &tempBase->m_WISBase,
            &tempBase->m_DEXBase, &tempBase->m_CONBase, &tempBase->m_CHRBase };
        for (int i = 0; i < 6; i++) {
            *baseAbilities[i] = static_cast<BYTE>(arm.newAbilities[i]);
            *tempAbilities[i] = static_cast<BYTE>(arm.oldAbilities[i]);
        }
        sprite->m_baseStats.m_attackBase = arm.attackBase;
        sprite->m_baseStats.m_saveVSFortitudeBase = arm.saves[0];
        sprite->m_baseStats.m_saveVSReflexBase = arm.saves[1];
        sprite->m_baseStats.m_saveVSWillBase = arm.saves[2];
        sprite->m_baseStats.m_hitPoints = static_cast<SHORT>(arm.hitPoints);
        sprite->m_baseStats.m_maxHitPointsBase = static_cast<WORD>(arm.maxHitPointsBase);
        sprite->m_baseStats.m_characterLevel = static_cast<BYTE>(arm.level - 1);
        sprite->m_baseStats.m_classLevels[arm.nClass - 1] = static_cast<BYTE>(arm.level - 1);
        for (int i = 0; i < 64; i++) {
            sprite->m_baseStats.m_skills[i] = static_cast<BYTE>(i * 3 + 1);
            (&sprite->m_baseStats.m_featBow)[i] = static_cast<BYTE>(i * 5 + 2);
        }
        for (int i = 0; i < 24; i++) {
            reinterpret_cast<BYTE*>(sprite->m_baseStats.m_feats)[i] = static_cast<BYTE>(i + 7);
        }
        sprite->m_derivedStats.m_nLevel = static_cast<BYTE>(arm.level - 1);
        sprite->m_derivedStats.m_nClassLevels[arm.nClass - 1] = static_cast<BYTE>(arm.level - 1);
        sprite->m_derivedStats.m_nMaxHitPoints = static_cast<SHORT>(arm.maxHP);
        sprite->m_derivedStats.m_nLayOnHandsAmount = 0;
        sprite->m_startTypeAI.m_nRace = 2;
        sprite->m_startTypeAI.m_nSubRace = 1;
        sprite->m_startTypeAI.m_nClass = 3;
        sprite->m_startTypeAI.m_nGender = 2;
        sprite->m_startTypeAI.m_nAlignment = 0x13;
        sprite->m_startTypeAI.m_nClassMask = 0x44;
        sprite->field_7282[0] = 0x11;
        sprite->field_7282[1] = 0x22;
        sprite->field_7282[2] = 0x33;
        sprite->field_728E = 0x44;
        sprite->field_562C = 0;
        sprite->m_nHPCONBonusTotalOld = 77;
        our.Screen()->m_nClass = arm.nClass;
        our.Screen()->m_typeAI.m_nRace = 1;
        our.Screen()->m_typeAI.m_nSubRace = 0;
        our.Screen()->m_typeAI.m_nClass = 5;
        our.Screen()->m_typeAI.m_nGender = 1;
        our.Screen()->m_typeAI.m_nAlignment = 0x11;
        our.Screen()->m_pTempBaseStats = tempBase;
        our.Screen()->field_86A = 0;
        g_wallSprite = sprite;
        g_wallLog.clear();
        oracle_test::EntryPatch nextPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetNextLevel)),
            reinterpret_cast<const void*>(&WallRecordGetNextLevel));
        oracle_test::EntryPatch savePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetSavingThrow)),
            reinterpret_cast<const void*>(&WallRecordGetSavingThrow));
        oracle_test::EntryPatch hpPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetStartingHitPoints)),
            reinterpret_cast<const void*>(&WallRecordGetStartingHitPoints));
        oracle_test::EntryPatch attackPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSub546B60)),
            reinterpret_cast<const void*>(&WallRecordSub546B60));
        oracle_test::EntryPatch layPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetLayOnHands)),
            reinterpret_cast<const void*>(&WallRecordGetLayOnHands));
        oracle_test::EntryPatch effectPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallProcessEffectList)),
            reinterpret_cast<const void*>(&WallRecordProcessEffectList));
        our.Screen()->LevelUpStartAbilities(sprite);
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        for (int i = 0; i < 3; i++) {
            const BYTE oursSave = i == 0 ? sprite->m_baseStats.m_saveVSFortitudeBase
                                         : (i == 1 ? sprite->m_baseStats.m_saveVSReflexBase : sprite->m_baseStats.m_saveVSWillBase);
            oracle::Compare(ctx, static_cast<int32_t>(original.saves[i]), static_cast<int32_t>(oursSave));
        }
        oracle::Compare(ctx, static_cast<int32_t>(original.attackBase), static_cast<int32_t>(sprite->m_baseStats.m_attackBase));
        oracle::Compare(ctx, static_cast<int32_t>(original.characterLevel),
            static_cast<int32_t>(sprite->m_baseStats.m_characterLevel));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.classLevels), 11),
            std::string(reinterpret_cast<char*>(sprite->m_baseStats.m_classLevels), 11));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.skills), 64),
            std::string(reinterpret_cast<char*>(sprite->m_baseStats.m_skills), 64));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.featValues), 64),
            std::string(reinterpret_cast<char*>(&sprite->m_baseStats.m_featBow), 64));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.featFlags), 24),
            std::string(reinterpret_cast<char*>(sprite->m_baseStats.m_feats), 24));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.copyFlags), 24),
            std::string(reinterpret_cast<char*>(our.Screen()->m_levelUpFeatFlags), 24));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.copyValues), 64),
            std::string(reinterpret_cast<char*>(our.Screen()->m_levelUpFeatValues), 64));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.copySkills), 64),
            std::string(reinterpret_cast<char*>(our.Screen()->m_levelUpSkills), 64));
        oracle::Compare(ctx, static_cast<int32_t>(original.maxHitPointsBase),
            static_cast<int32_t>(sprite->m_baseStats.m_maxHitPointsBase));
        oracle::Compare(ctx, static_cast<int32_t>(original.hitPoints), static_cast<int32_t>(sprite->m_baseStats.m_hitPoints));
        oracle::Compare(ctx, static_cast<int32_t>(original.derivedMaxHP),
            static_cast<int32_t>(sprite->m_derivedStats.m_nMaxHitPoints));
        oracle::Compare(ctx, static_cast<int32_t>(original.layOnHands),
            static_cast<int32_t>(sprite->m_derivedStats.m_nLayOnHandsAmount));
        oracle::Compare(ctx, static_cast<int32_t>(original.derivedLevel),
            static_cast<int32_t>(sprite->m_derivedStats.m_nLevel));
        oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original.derivedClassLevels), 11),
            std::string(reinterpret_cast<char*>(sprite->m_derivedStats.m_nClassLevels), 11));
        oracle::Compare(ctx, original.field86A, our.Screen()->field_86A);
        oracle::Compare(ctx, static_cast<int32_t>(original.f7282), static_cast<int32_t>(sprite->field_7282[0]));
        oracle::Compare(ctx, static_cast<int32_t>(original.f7283), static_cast<int32_t>(sprite->field_7282[1]));
        oracle::Compare(ctx, static_cast<int32_t>(original.f7284), static_cast<int32_t>(sprite->field_7282[2]));
        oracle::Compare(ctx, original.f728E, sprite->field_728E);
        oracle::Compare(ctx, original.f562C, sprite->field_562C);
        oracle::Compare(ctx, original.hpConOld, static_cast<int32_t>(sprite->m_nHPCONBonusTotalOld));
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5D8B50 CScreenCharacter::sub_5D8B50 ---------------------------------

std::vector<std::string> g_b2SubCols = { "ID" };
std::vector<std::string> g_b2SubRows = { "R0", "R1", "R2", "R3", "R4", "R5" };
std::vector<std::string> g_b2SubCells = { "5", "6", "7", "8", "9", "99" };
const std::string g_b2SubDef = "4";

std::vector<std::string> WallSrTableCols() { return { "SRFILE" }; }
std::vector<std::string> WallSrTableRows()
{
    return { "HUMAN", "ELF", "HALF_ELF", "DWARF", "HALFLING", "GNOME", "HALF_ORC" };
}
std::vector<std::string> WallSrTableCells()
{
    return { "SRHUMAN", "SRELF", "SRHALF", "SRDWARF", "SRHALF2", "SRGNOME", "SRORC" };
}

std::vector<std::string> WallSrListCols() { return { "C0", "C1", "C2", "C3" }; }
std::vector<std::string> WallSrListRows()
{
    std::vector<std::string> rows;
    for (int i = 0; i < 16; i++) {
        rows.push_back("L" + std::to_string(i));
    }
    return rows;
}
std::vector<std::string> WallSrListCells()
{
    std::vector<std::string> cells;
    for (int i = 0; i < 16; i++) {
        cells.push_back("0");
        cells.push_back("0");
        cells.push_back("0");
        cells.push_back(std::to_string(6000 + i * 10));
    }
    return cells;
}

void __fastcall WallRecordC2DArrayLoadOriginal(void* self, void* edx, const void* resref)
{
    (void)edx;
    std::string ref = WallRefString(resref);
    WallAdd("load ref=" + ref);
    FillOriginalC2DArray(static_cast<uint8_t*>(self), g_b2SubCols, g_b2SubRows, g_b2SubCells, g_b2SubDef);
}

void __fastcall WallRecordC2DArrayLoadOurs(void* self, void* edx, const void* resref)
{
    (void)edx;
    std::string ref = WallRefString(resref);
    WallAdd("load ref=" + ref);
    std::string text = TableText(g_b2SubCols, g_b2SubRows, g_b2SubCells, g_b2SubDef);
    reinterpret_cast<C2DArray*>(self)->LoadText(CString(text.c_str()));
}

__declspec(noinline) void B2ProbeC2DArrayLoad(C2DArray* self, const CResRef& ref)
{
    self->Load(ref);
    g_wallProbeSink = 115;
}

constexpr uintptr_t kOrigC2DArrayLoad = 0x402B70;

void WallSub5D8B50Case(CaseContext& ctx)
{
    struct Arm {
        BYTE race;
        BYTE subrace;
    };
    std::vector<Arm> arms;
    for (BYTE sub = 0; sub <= 6; sub++) {
        arms.push_back({ CAIOBJECTTYPE_R_HUMAN, sub });
    }
    for (BYTE race : { static_cast<BYTE>(CAIOBJECTTYPE_R_ELF), static_cast<BYTE>(CAIOBJECTTYPE_R_DWARF),
             static_cast<BYTE>(CAIOBJECTTYPE_R_HALFLING), static_cast<BYTE>(CAIOBJECTTYPE_R_GNOME),
             static_cast<BYTE>(CAIOBJECTTYPE_R_HALF_ORC) }) {
        arms.push_back({ race, 0 });
    }
    for (const Arm& arm : arms) {
        ctx.SetInputs("race " + Num(arm.race) + ", subrace " + Num(arm.subrace));
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            FillOriginalC2DArray(engine.game + 0x1348, WallSrTableCols(), WallSrTableRows(), WallSrTableCells(), "");
            FillOriginalC2DArray(engine.game + 0x136C, WallSrListCols(), WallSrListRows(), WallSrListCells(), "7777");
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            Put<uint8_t>(sprite + 0x3E36 + 6, arm.race);
            Put<uint8_t>(sprite + 0x3E36 + 7, arm.subrace);
            uint8_t* text = new uint8_t[0xB00]();
            Put<uint32_t>(text + kControlIdOffset, 0);
            std::vector<uint8_t*> controls = { text };
            uint8_t* panel = WallMakePanel(53, controls);
            std::vector<uint8_t*> panels = { panel };
            WallAttachOriginalPanels(engine.screen, panels);
            g_wallTextDisplay = text;
            g_wallLog.clear();
            oracle_test::EntryPatch loadPatch(kOrigC2DArrayLoad, reinterpret_cast<const void*>(&WallRecordC2DArrayLoadOriginal));
            oracle_test::EntryPatch fetchPatch(kOrigFetchString, reinterpret_cast<const void*>(&WallRecordFetchStringOriginal));
            oracle_test::EntryPatch removePatch(kOrigRemoveAll, reinterpret_cast<const void*>(&WallRecordRemoveAll));
            oracle_test::EntryPatch displayPatch(kOrigDisplayString, reinterpret_cast<const void*>(&WallRecordDisplayString));
            reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(0x5D8B50)(engine.screen, nullptr, sprite);
            originalLog = g_wallLog;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        new (&our.Game()->m_ruleTables.m_tSrTable) C2DArray();
        our.Game()->m_ruleTables.m_tSrTable.LoadText(
            CString(TableText(WallSrTableCols(), WallSrTableRows(), WallSrTableCells(), "").c_str()));
        new (&our.Game()->m_ruleTables.m_tSrList) C2DArray();
        our.Game()->m_ruleTables.m_tSrList.LoadText(
            CString(TableText(WallSrListCols(), WallSrListRows(), WallSrListCells(), "7777").c_str()));
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        sprite->m_startTypeAI.m_nRace = arm.race;
        sprite->m_startTypeAI.m_nSubRace = arm.subrace;
        uint8_t* text = new uint8_t[0xB00]();
        Put<uint32_t>(text + kControlIdOffset, 0);
        std::vector<uint8_t*> controls = { text };
        uint8_t* panel = WallMakePanel(53, controls);
        std::vector<uint8_t*> panels = { panel };
        WallAttachOursPanels(our.Screen(), panels);
        g_wallTextDisplay = text;
        g_wallLog.clear();
        oracle_test::EntryPatch loadPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeC2DArrayLoad)),
            reinterpret_cast<const void*>(&WallRecordC2DArrayLoadOurs));
        oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeFetchString)),
            reinterpret_cast<const void*>(&WallRecordFetchStringOurs));
        oracle_test::EntryPatch removePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallRemoveAll)),
            reinterpret_cast<const void*>(&WallRecordRemoveAll));
        oracle_test::EntryPatch displayPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDisplayString)),
            reinterpret_cast<const void*>(&WallRecordDisplayString));
        our.Screen()->sub_5D8B50(sprite);
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5E5330 CScreenCharacter::OnLevelUpButtonClick -----------------------

int32_t g_wallCanLevelUp;
int32_t g_wallSummonNextResult;
void* g_wallScreenTypeAI;

int32_t __fastcall WallRecordCanLevelUp(void* self, void* edx, void* sprite)
{
    (void)edx;
    WallAdd(std::string("canLevelUp self=") + (self == g_wallScreen ? "1" : "0") + " sprite="
        + (sprite == g_wallSprite ? "1" : "0"));
    return g_wallCanLevelUp;
}

__declspec(noinline) int32_t B2ProbeCanLevelUp(CScreenCharacter* self, CGameSprite* sprite)
{
    const int32_t result = self->CanLevelUp(sprite) ? 1 : 0;
    g_wallProbeSink = 120;
    return result;
}

int16_t __fastcall WallRecordAddMessage(void* self, void* edx, void* msg, int force)
{
    (void)self;
    (void)edx;
    int32_t target = 0;
    int32_t source = 0;
    if (msg != nullptr) {
        std::memcpy(&target, static_cast<uint8_t*>(msg) + 4, 4);
        std::memcpy(&source, static_cast<uint8_t*>(msg) + 8, 4);
    }
    WallAdd("addMessage target=" + Num(target) + " source=" + Num(source) + " force=" + Num(force)
        + " nonnull=" + (msg != nullptr ? "1" : "0"));
    return 1;
}

__declspec(noinline) int16_t B2ProbeAddMessage(CMessageHandler* self, CMessage* msg, BOOL force)
{
    const int16_t result = self->AddMessage(msg, force);
    g_wallProbeSink = 121;
    return result;
}

void __fastcall WallRecordSub518660(void* self, void* edx, uint32_t id, int b)
{
    (void)edx;
    WallAdd(std::string("multiplayerReady self=") + (self != nullptr ? "1" : "0") + " id=" + Num(id) + " b="
        + Num(b));
}

__declspec(noinline) void B2ProbeSub518660(CMultiplayerSettings* self, PLAYER_ID id, BOOLEAN b)
{
    self->sub_518660(id, b);
    g_wallProbeSink = 122;
}

int32_t __fastcall WallRecordSummonNext(void* self, void* edx, uint32_t id, void* sprite)
{
    (void)edx;
    WallAdd(std::string("summonNext self=") + (self == g_wallScreen ? "1" : "0") + " popup=" + Num(id)
        + " sprite=" + (sprite == g_wallSprite ? "1" : "0"));
    return g_wallSummonNextResult;
}

__declspec(noinline) int32_t B2ProbeSummonNext(CScreenCharacter* self, DWORD id, CGameSprite* sprite)
{
    const int32_t result = self->SummonNextPopup(id, sprite) ? 1 : 0;
    g_wallProbeSink = 123;
    return result;
}

void __fastcall WallRecordDropPath(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("dropPath self=") + (self == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeDropPath(CGameSprite* self)
{
    self->DropPath();
    g_wallProbeSink = 124;
}

void __fastcall WallRecordDropSearch(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("dropSearch self=") + (self == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeDropSearch(CGameSprite* self)
{
    self->DropSearchRequest();
    g_wallProbeSink = 125;
}

void __fastcall WallRecordSetIdle(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("setIdle self=") + (self == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeSetIdle(CGameSprite* self)
{
    self->SetIdleSequence();
    g_wallProbeSink = 126;
}

void __fastcall WallRecordAITypeSet(void* self, void* edx, const void* src)
{
    (void)edx;
    const uint8_t* s = static_cast<const uint8_t*>(src);
    uint8_t* d = static_cast<uint8_t*>(self);
    WallAdd(std::string("aiSet self=") + (self == g_wallScreenTypeAI ? "1" : "0") + " race=" + Num(s[6])
        + " sub=" + Num(s[7]) + " class=" + Num(s[8]) + " gender=" + Num(s[0x14]) + " align=" + Num(s[0x15]));
    for (int off : { 4, 5, 6, 7, 8, 0x13, 0x14, 0x15, 0x16 }) {
        d[off] = s[off];
    }
    std::memcpy(d + 0x18, s + 0x18, 4);
}

__declspec(noinline) void B2ProbeAITypeSet(CAIObjectType* self, const CAIObjectType& src)
{
    self->Set(src);
    g_wallProbeSink = 127;
}

constexpr uintptr_t kOrigCanLevelUp = 0x5E4E80;
constexpr uintptr_t kOrigAddMessage = 0x4F7500;
constexpr uintptr_t kOrigSub518660 = 0x518660;
constexpr uintptr_t kOrigSummonNext = 0x5E1910;
constexpr uintptr_t kOrigDropPath = 0x6FF2F0;
constexpr uintptr_t kOrigDropSearch = 0x6FF320;
constexpr uintptr_t kOrigSetIdle = 0x707170;
constexpr uintptr_t kOrigAITypeSet = 0x40B6E0;

void WallOnLevelUpButtonClickCase(CaseContext& ctx)
{
    struct Arm {
        int canLevelUp;
        BYTE selected;
        LONG characterId;
        BYTE nClass;
        DWORD specialization;
        int host;
        uint32_t provider;
        uint32_t localPlayer;
    };
    const Arm arms[] = {
        { 0, 0, 1, 5, 0, 0, 0, 0 },
        { 1, 0, 1, 5, 0, 0, 0, 0 },
        { 1, 3, 77, 11, 0x1234, 0, 0, 0 },
        { 1, 1, 12, 2, 0x4000, 1, 1, 0x1111 },
        { 1, 2, 33, 10, 0, 0, 1, 0x2222 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs(std::string("canLevelUp ") + Num(arm.canLevelUp) + ", selected " + Num(arm.selected)
            + ", class " + Num(arm.nClass) + ", spec " + Num(arm.specialization) + ", host " + Num(arm.host)
            + ", provider " + Num(arm.provider));
        std::vector<std::string> originalLog;
        struct Snapshot {
            bool pointersSet = false;
            bool tempBaseEqual = false;
            bool tempDerivedEqual = false;
            bool beforeDerivedEqual = false;
            int32_t field77C = 0;
            uint32_t spec = 0;
            int32_t field866 = 0;
            int32_t aiRace = 0;
            int32_t aiMask = 0;
            int32_t spriteField562C = 0;
            int32_t levelUpSkillPoints = 0;
            int32_t levelUpFeats = 0;
            BYTE derivedLevel = 0;
            BYTE classLevel = 0;
        };
        Snapshot original;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            Put<uint32_t>(sprite, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
            Put<int32_t>(sprite + 0x5C, 42);
            uint8_t* base = sprite + kSpriteBaseStats;
            for (int i = 0; i < 0x37C; i++) {
                base[i] = static_cast<uint8_t>((i * 7 + 3) & 0xFF);
            }
            Put<uint32_t>(base + 0x268, arm.specialization);
            Put<uint8_t>(sprite + 0x3E36 + 4, 1);
            Put<uint8_t>(sprite + 0x3E36 + 5, 2);
            Put<uint8_t>(sprite + 0x3E36 + 6, 3);
            Put<uint8_t>(sprite + 0x3E36 + 7, 4);
            Put<uint8_t>(sprite + 0x3E36 + 8, arm.nClass);
            Put<uint8_t>(sprite + 0x3E36 + 0x14, arm.selected + 1);
            Put<uint8_t>(sprite + 0x3E36 + 0x15, 0x11 + arm.selected);
            Put<int32_t>(sprite + 0x3E36 + 0x18, 0x44);
            uint8_t* derived = sprite + kSpriteDerivedStatsOffset;
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(derived, nullptr);
            Put<uint8_t>(derived + 0x46, 5);
            Put<uint8_t>(derived + 0x47 + arm.nClass - 1, 5);
            Put<SHORT>(derived + 0x4, 30);
            Put<SHORT>(derived + 0x94, 8);
            Put<uint32_t>(sprite + 0x562C, 0);
            Put<int32_t>(sprite + 0x7234, 0x1234567);
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<uint32_t>(engine.screen + 0x66, 0x848218u);
            InitializeOriginalCriticalSection(engine.screen + 0x6E);
            Put<uint8_t>(engine.screen + kClassOffset, arm.nClass);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, arm.selected);
            Put<uint8_t>(engine.screen + 0x12C + 6, 9);
            Put<uint32_t>(engine.screen + 0x846, 0xDEADBEEFu);
            Put<uint32_t>(engine.screen + 0x77C, 0xCAFEBABEu);
            Put<int32_t>(engine.screen + 0x866, 0);
            g_wallScreenTypeAI = engine.screen + 0x12C;
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, arm.characterId);
            if (arm.selected != 0) {
                Put<int32_t>(engine.game + kCharacterPortraitsOffset + arm.selected * 4, arm.characterId);
            }
            Put<int32_t>(engine.chitin + kNetworkHostingOffset, arm.host);
            Put<int32_t>(engine.chitin + kNetworkProviderOffset, static_cast<int32_t>(arm.provider));
            Put<uint32_t>(engine.chitin + kNetworkLocalPlayerOffset, arm.localPlayer);
            g_wallSprite = sprite;
            g_wallCanLevelUp = arm.canLevelUp;
            g_wallSummonNextResult = 1;
            g_wallLog.clear();
            oracle_test::EntryPatch canPatch(kOrigCanLevelUp, reinterpret_cast<const void*>(&WallRecordCanLevelUp));
            oracle_test::EntryPatch msgPatch(kOrigAddMessage, reinterpret_cast<const void*>(&WallRecordAddMessage));
            oracle_test::EntryPatch readyPatch(kOrigSub518660, reinterpret_cast<const void*>(&WallRecordSub518660));
            oracle_test::EntryPatch summonPatch(kOrigSummonNext, reinterpret_cast<const void*>(&WallRecordSummonNext));
            oracle_test::EntryPatch effectPatch(kOrigProcessEffectList, reinterpret_cast<const void*>(&WallRecordProcessEffectList));
            oracle_test::EntryPatch skillPatch(kOrigDropPath, reinterpret_cast<const void*>(&WallRecordDropPath));
            oracle_test::EntryPatch searchPatch(kOrigDropSearch, reinterpret_cast<const void*>(&WallRecordDropSearch));
            oracle_test::EntryPatch idlePatch(kOrigSetIdle, reinterpret_cast<const void*>(&WallRecordSetIdle));
            oracle_test::EntryPatch aiPatch(kOrigAITypeSet, reinterpret_cast<const void*>(&WallRecordAITypeSet));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x5E5330)(engine.screen, nullptr);
            originalLog = g_wallLog;
            uint32_t tempBase = 0, tempDerived = 0, beforeDerived = 0;
            std::memcpy(&tempBase, engine.screen + kCharTempBaseStatsOffset, 4);
            std::memcpy(&tempDerived, engine.screen + kTempDerivedStatsOffset, 4);
            std::memcpy(&beforeDerived, engine.screen + kBeforeLevelUpDerivedStatsOffset, 4);
            original.pointersSet = tempBase != 0 && tempDerived != 0 && beforeDerived != 0;
            if (original.pointersSet) {
                original.tempBaseEqual = std::memcmp(reinterpret_cast<const void*>(static_cast<uintptr_t>(tempBase)),
                                             base, 0x37C)
                    == 0;
                const uint8_t* td = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(tempDerived));
                const uint8_t* bd = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(beforeDerived));
                original.tempDerivedEqual = std::memcmp(td, derived, 0x2A) == 0;
                original.beforeDerivedEqual = std::memcmp(bd, derived, 0x2A) == 0;
            }
            std::memcpy(&original.field77C, engine.screen + 0x77C, 4);
            std::memcpy(&original.spec, engine.screen + 0x846, 4);
            std::memcpy(&original.field866, engine.screen + 0x866, 4);
            original.aiRace = engine.screen[0x12C + 6];
            std::memcpy(&original.aiMask, engine.screen + 0x12C + 0x18, 4);
            std::memcpy(&original.spriteField562C, sprite + 0x562C, 4);
            std::memcpy(&original.levelUpSkillPoints, engine.screen + 0x2BC, 4);
            std::memcpy(&original.levelUpFeats, engine.screen + 0x64C, 4);
            original.derivedLevel = derived[0x46];
            original.classLevel = derived[0x47 + arm.nClass - 1];
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        Put<uint32_t>(reinterpret_cast<uint8_t*>(sprite),
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
        sprite->m_id = 42;
        uint8_t* base = reinterpret_cast<uint8_t*>(&sprite->m_baseStats);
        for (int i = 0; i < 0x37C; i++) {
            base[i] = static_cast<uint8_t>((i * 7 + 3) & 0xFF);
        }
        sprite->m_baseStats.m_specialization = arm.specialization;
        sprite->m_startTypeAI.m_nEnemyAlly = 1;
        sprite->m_startTypeAI.m_nGeneral = 2;
        sprite->m_startTypeAI.m_nRace = 3;
        sprite->m_startTypeAI.m_nSubRace = 4;
        sprite->m_startTypeAI.m_nClass = arm.nClass;
        sprite->m_startTypeAI.m_nGender = static_cast<BYTE>(arm.selected + 1);
        sprite->m_startTypeAI.m_nAlignment = static_cast<BYTE>(0x11 + arm.selected);
        sprite->m_startTypeAI.m_nClassMask = 0x44;
        new (&sprite->m_derivedStats) CDerivedStats();
        sprite->m_derivedStats.m_nLevel = 5;
        sprite->m_derivedStats.m_nClassLevels[arm.nClass - 1] = 5;
        sprite->m_derivedStats.m_nMaxHitPoints = 30;
        sprite->m_derivedStats.m_nLayOnHandsAmount = 8;
        sprite->field_562C = 0;
        sprite->m_nHPCONBonusTotalOld = 0x1234567;
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        new (&our.Screen()->m_cUIManager.field_36) CCriticalSection();
        our.Screen()->m_nClass = arm.nClass;
        our.Screen()->m_nSelectedCharacter = arm.selected;
        our.Screen()->m_typeAI.m_nRace = 9;
        our.Screen()->m_nSpecialization = 0xDEADBEEFu;
        our.Screen()->field_77C = 0xCAFEBABEu;
        our.Screen()->field_866 = 0;
        g_wallScreenTypeAI = &our.Screen()->m_typeAI;
        WallInitOursArray(our.Game(), sprite, arm.characterId);
        if (arm.selected != 0) {
            our.Game()->m_characterPortraits[arm.selected] = arm.characterId;
        }
        our.Chitin()->cNetwork.m_bIsHost = arm.host ? TRUE : FALSE;
        our.Chitin()->cNetwork.m_nServiceProvider = arm.provider;
        our.Chitin()->cNetwork.m_idLocalPlayer = static_cast<PLAYER_ID>(arm.localPlayer);
        g_wallSprite = sprite;
        g_wallCanLevelUp = arm.canLevelUp;
        g_wallSummonNextResult = 1;
        g_wallLog.clear();
        oracle_test::EntryPatch canPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCanLevelUp)),
            reinterpret_cast<const void*>(&WallRecordCanLevelUp));
        oracle_test::EntryPatch msgPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeAddMessage)),
            reinterpret_cast<const void*>(&WallRecordAddMessage));
        oracle_test::EntryPatch readyPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSub518660)),
            reinterpret_cast<const void*>(&WallRecordSub518660));
        oracle_test::EntryPatch summonPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSummonNext)),
            reinterpret_cast<const void*>(&WallRecordSummonNext));
        oracle_test::EntryPatch effectPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallProcessEffectList)),
            reinterpret_cast<const void*>(&WallRecordProcessEffectList));
        oracle_test::EntryPatch skillPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDropPath)),
            reinterpret_cast<const void*>(&WallRecordDropPath));
        oracle_test::EntryPatch searchPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDropSearch)),
            reinterpret_cast<const void*>(&WallRecordDropSearch));
        oracle_test::EntryPatch idlePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSetIdle)),
            reinterpret_cast<const void*>(&WallRecordSetIdle));
        oracle_test::EntryPatch aiPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeAITypeSet)),
            reinterpret_cast<const void*>(&WallRecordAITypeSet));
        our.Screen()->OnLevelUpButtonClick();
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        Snapshot ours;
        ours.pointersSet = our.Screen()->m_pTempBaseStats != nullptr && our.Screen()->m_pTempDerivedStats != nullptr
            && our.Screen()->m_pBeforeLevelUpDerivedStats != nullptr;
        if (ours.pointersSet) {
            ours.tempBaseEqual = std::memcmp(our.Screen()->m_pTempBaseStats, base, 0x37C) == 0;
            ours.tempDerivedEqual = std::memcmp(our.Screen()->m_pTempDerivedStats, &sprite->m_derivedStats, 0x2A) == 0;
            ours.beforeDerivedEqual = std::memcmp(our.Screen()->m_pBeforeLevelUpDerivedStats, &sprite->m_derivedStats, 0x2A) == 0;
        }
        ours.field77C = static_cast<int32_t>(our.Screen()->field_77C);
        ours.spec = our.Screen()->m_nSpecialization;
        ours.field866 = our.Screen()->field_866;
        ours.aiRace = our.Screen()->m_typeAI.m_nRace;
        ours.aiMask = our.Screen()->m_typeAI.m_nClassMask;
        ours.spriteField562C = sprite->field_562C;
        ours.levelUpSkillPoints = our.Screen()->m_nLevelUpSkillPoints;
        ours.levelUpFeats = our.Screen()->m_nLevelUpFeats;
        ours.derivedLevel = sprite->m_derivedStats.m_nLevel;
        ours.classLevel = sprite->m_derivedStats.m_nClassLevels[arm.nClass - 1];
        oracle::Compare(ctx, original.pointersSet, ours.pointersSet);
        oracle::Compare(ctx, original.tempBaseEqual, ours.tempBaseEqual);
        oracle::Compare(ctx, original.tempDerivedEqual, ours.tempDerivedEqual);
        oracle::Compare(ctx, original.beforeDerivedEqual, ours.beforeDerivedEqual);
        oracle::Compare(ctx, original.field77C, ours.field77C);
        oracle::Compare(ctx, original.spec, ours.spec);
        oracle::Compare(ctx, original.field866, ours.field866);
        oracle::Compare(ctx, original.aiRace, ours.aiRace);
        oracle::Compare(ctx, original.aiMask, ours.aiMask);
        oracle::Compare(ctx, original.spriteField562C, ours.spriteField562C);
        oracle::Compare(ctx, original.levelUpSkillPoints, ours.levelUpSkillPoints);
        oracle::Compare(ctx, original.levelUpFeats, ours.levelUpFeats);
        oracle::Compare(ctx, static_cast<int32_t>(original.derivedLevel), static_cast<int32_t>(ours.derivedLevel));
        oracle::Compare(ctx, static_cast<int32_t>(original.classLevel), static_cast<int32_t>(ours.classLevel));
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- Script-list rows: 0x5E7790 RefreshScripts and 0x5E7C50 OnScriptItemSelect

uint8_t* WallMakeOriginalStringList(const std::vector<std::string>& items)
{
    uint8_t* list = OriginalBlock(0x1C);
    reinterpret_cast<void(__fastcall*)(void*, void*, int)>(0x7FB43D)(list, nullptr, 10);
    uint8_t* first = nullptr;
    uint8_t* previous = nullptr;
    for (const std::string& item : items) {
        uint8_t* node = OriginalBlock(0xC);
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(node + 8, nullptr, item.c_str());
        if (previous != nullptr) {
            Put<uint32_t>(previous, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(node)));
            Put<uint32_t>(node + 4, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(previous)));
        } else {
            first = node;
        }
        previous = node;
    }
    Put<uint32_t>(list + 4, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(first)));
    Put<uint32_t>(list + 8, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(previous)));
    Put<uint32_t>(list + 0xC, static_cast<uint32_t>(items.size()));
    return list;
}

std::vector<std::string> WallReadOriginalStringList(const uint8_t* list)
{
    std::vector<std::string> items;
    const uint8_t* node = *reinterpret_cast<const uint8_t* const*>(list + 4);
    while (node != nullptr) {
        const char* chars = *reinterpret_cast<const char* const*>(node + 8);
        items.push_back(chars != nullptr ? chars : "");
        node = *reinterpret_cast<const uint8_t* const*>(node);
    }
    return items;
}

std::vector<std::string> WallReadOursStringList(const CStringList* list)
{
    std::vector<std::string> items;
    for (POSITION pos = list->GetHeadPosition(); pos != NULL;) {
        const char* chars = list->GetNext(pos);
        items.push_back(chars != nullptr ? chars : "");
    }
    return items;
}

std::string WallScriptTitle(const std::string& script)
{
    return "T_" + script;
}

std::string WallScriptDescription(const std::string& script)
{
    if (script.compare(0, 3, "CUS") == 0 || script == "NONE") {
        return "";
    }
    return "D_" + script;
}

void WallFillOriginalString(void* cstr, const std::string& text)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(cstr, nullptr, text.c_str());
}

void WallFillOursString(void* cstr, const std::string& text)
{
    *reinterpret_cast<CString*>(cstr) = CString(text.c_str());
}

void __fastcall WallRecordScriptDescOriginal(void* self, void* edx, const void* script, void* title, void* desc)
{
    (void)self;
    (void)edx;
    std::string name = WallReadCString(script);
    std::string t = WallScriptTitle(name);
    std::string d = WallScriptDescription(name);
    WallAdd("scriptDesc " + name + " -> " + t + "/" + d);
    WallFillOriginalString(title, t);
    WallFillOriginalString(desc, d);
}

void __fastcall WallRecordScriptDescOurs(void* self, void* edx, const void* script, void* title, void* desc)
{
    (void)self;
    (void)edx;
    std::string name = WallReadCString(script);
    std::string t = WallScriptTitle(name);
    std::string d = WallScriptDescription(name);
    WallAdd("scriptDesc " + name + " -> " + t + "/" + d);
    WallFillOursString(title, t);
    WallFillOursString(desc, d);
}

__declspec(noinline) void B2ProbeScriptDesc(CRuleTables* self, const CString& script, CString& title, CString& desc)
{
    self->GetScriptDescription(script, title, desc);
    g_wallProbeSink = 130;
}

void* __fastcall WallRecordGetScriptsOriginal(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("getScripts n=" + Num(g_wallScriptNames.size()));
    return WallMakeOriginalStringList(g_wallScriptNames);
}

void* __fastcall WallRecordGetScriptsOurs(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("getScripts n=" + Num(g_wallScriptNames.size()));
    auto* list = new CStringList();
    for (const std::string& item : g_wallScriptNames) {
        list->AddTail(item.c_str());
    }
    return list;
}

__declspec(noinline) CStringList* B2ProbeGetScripts(CInfGame* self)
{
    CStringList* list = self->GetScripts();
    g_wallProbeSink = 131;
    return list;
}

uintptr_t __fastcall WallRecordGetItemBoss(void* self, void* edx, int32_t index)
{
    (void)edx;
    WallAdd("itemBoss self=" + Num(WallSelfTag(self)) + " index=" + Num(index));
    return static_cast<uintptr_t>(0x1000 + index * 4);
}

__declspec(noinline) POSITION B2ProbeGetItemBoss(CUIControlTextDisplay* self, INT index)
{
    const POSITION result = self->GetItemBossPosition(index);
    g_wallProbeSink = 132;
    return result;
}

void __fastcall WallRecordSetItemTextColor(void* self, void* edx, void* pos, uint32_t color)
{
    (void)edx;
    WallAdd("itemColor self=" + Num(WallSelfTag(self)) + " pos=" + Num(reinterpret_cast<uintptr_t>(pos)) + " color="
        + Num(color));
}

__declspec(noinline) void B2ProbeSetItemTextColor(CUIControlTextDisplay* self, POSITION pos, COLORREF color)
{
    self->SetItemTextColor(pos, color);
    g_wallProbeSink = 133;
}

constexpr uintptr_t kOrigGetScripts = 0x5C2280;
constexpr uintptr_t kOrigGetScriptDesc = 0x544500;
constexpr uintptr_t kOrigGetItemBoss = 0x4E3FD0;
constexpr uintptr_t kOrigSetItemTextColor = 0x4E3770;

void WallRefreshScriptsCase(CaseContext& ctx)
{
    struct Arm {
        std::vector<std::string> scripts;
    };
    std::vector<Arm> arms;
    arms.push_back({ {} });
    arms.push_back({ { "STD_B", "STD_A", "STD_C" } });
    arms.push_back({ { "CUS_Z", "CUS_A" } });
    arms.push_back({ { "NONE", "CUS_B", "STD_B", "STD_A", "CUS_A" } });
    arms.push_back({ { "none", "std_b", "STD_A", "STD_B" } });
    arms.push_back({ { "STD_DUP", "STD_DUP", "CUS_DUP", "CUS_DUP" } });
    for (const Arm& arm : arms) {
        std::string inputs;
        for (const std::string& s : arm.scripts) {
            inputs += (inputs.empty() ? "" : ",") + s;
        }
        ctx.SetInputs("scripts [" + inputs + "]");
        g_wallScriptNames = arm.scripts;
        std::vector<std::string> originalLog;
        std::vector<std::string> originalList;
        int32_t originalIndex = 0;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* text = new uint8_t[0xB00]();
            Put<uint32_t>(text + kControlIdOffset, 2);
            Put<uint32_t>(text + 0x52, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(OriginalBlock(0x20))));
            std::vector<uint8_t*> controls = { text };
            uint8_t* panel = WallMakePanel(11, controls);
            std::vector<uint8_t*> panels = { panel };
            WallAttachOriginalPanels(engine.screen, panels);
            Put<int32_t>(engine.screen + kScriptIndexOffset, 99);
            g_wallTextDisplay = text;
            g_wallLog.clear();
            oracle_test::EntryPatch scriptsPatch(kOrigGetScripts,
                reinterpret_cast<const void*>(&WallRecordGetScriptsOriginal));
            oracle_test::EntryPatch descPatch(kOrigGetScriptDesc,
                reinterpret_cast<const void*>(&WallRecordScriptDescOriginal));
            oracle_test::EntryPatch removePatch(kOrigRemoveAll, reinterpret_cast<const void*>(&WallRecordRemoveAll));
            oracle_test::EntryPatch displayPatch(kOrigDisplayString,
                reinterpret_cast<const void*>(&WallRecordDisplayString));
            oracle_test::EntryPatch topPatch(kOrigSetTopString,
                reinterpret_cast<const void*>(&WallRecordSetTopString));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x5E7790)(engine.screen, nullptr);
            originalLog = g_wallLog;
            uint8_t* scripts = nullptr;
            std::memcpy(&scripts, engine.screen + 0x7BE, 4);
            if (scripts != nullptr) {
                originalList = WallReadOriginalStringList(scripts);
            }
            std::memcpy(&originalIndex, engine.screen + kScriptIndexOffset, 4);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        uint8_t* text = new uint8_t[0xB00]();
        Put<uint32_t>(text + kControlIdOffset, 2);
        reinterpret_cast<CUIControlTextDisplay*>(text)->m_plstStrings = reinterpret_cast<CTypedPtrList<CPtrList, CDisplayString*>*>(new uint8_t[0x20]());
        std::vector<uint8_t*> controls = { text };
        uint8_t* panel = WallMakePanel(11, controls);
        std::vector<uint8_t*> panels = { panel };
        WallAttachOursPanels(our.Screen(), panels);
        our.Screen()->m_nScriptIndex = 99;
        g_wallTextDisplay = text;
        g_wallLog.clear();
        oracle_test::EntryPatch scriptsPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetScripts)),
            reinterpret_cast<const void*>(&WallRecordGetScriptsOurs));
        oracle_test::EntryPatch descPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeScriptDesc)),
            reinterpret_cast<const void*>(&WallRecordScriptDescOurs));
        oracle_test::EntryPatch removePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallRemoveAll)),
            reinterpret_cast<const void*>(&WallRecordRemoveAll));
        oracle_test::EntryPatch displayPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDisplayString)),
            reinterpret_cast<const void*>(&WallRecordDisplayString));
        oracle_test::EntryPatch topPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetTopString)),
            reinterpret_cast<const void*>(&WallRecordSetTopString));
        our.Screen()->RefreshScripts();
        const std::vector<std::string> oursLog = g_wallLog;
        const std::vector<std::string> oursList = WallReadOursStringList(our.Screen()->m_pScripts);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalIndex, our.Screen()->m_nScriptIndex);
        oracle::Compare(ctx, static_cast<int32_t>(originalList.size()), static_cast<int32_t>(oursList.size()));
        const size_t common = originalList.size() < oursList.size() ? originalList.size() : oursList.size();
        for (size_t i = 0; i < common; i++) {
            oracle::Compare(ctx, originalList[i], oursList[i]);
        }
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

void WallOnScriptItemSelectCase(CaseContext& ctx)
{
    struct Arm {
        int32_t oldIndex;
        int32_t newItem;
    };
    const Arm arms[] = {
        { -1, -1 },
        { -1, 0 },
        { 0, 1 },
        { 2, 0 },
        { 2, 2 },
        { 3, 3 },
        { 1, 3 },
    };
    const std::vector<std::string> scripts = { "STD_A", "STD_B", "CUS_A", "NONE" };
    g_wallScriptNames = scripts;
    for (const Arm& arm : arms) {
        ctx.SetInputs("old index " + Num(arm.oldIndex) + ", item " + Num(arm.newItem));
        std::vector<std::string> originalLog;
        int32_t originalIndex = 0;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<uint32_t>(engine.screen + 0x66, 0x848218u);
            InitializeOriginalCriticalSection(engine.screen + 0x6E);
            uint8_t* scriptList = WallMakeOriginalStringList(scripts);
            Put<uint32_t>(engine.screen + 0x7BE, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(scriptList)));
            Put<int32_t>(engine.screen + kScriptIndexOffset, arm.oldIndex);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 1);
            uint8_t* text = new uint8_t[0xB00]();
            uint8_t* descText = new uint8_t[0xB00]();
            Put<uint32_t>(text + kControlIdOffset, 2);
            Put<uint32_t>(descText + kControlIdOffset, 4);
            Put<uint32_t>(text + 0x52, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(OriginalBlock(0x20))));
            Put<uint32_t>(descText + 0x52, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(OriginalBlock(0x20))));
            Put<uint32_t>(text + 0xA7A, 0x112233);
            Put<uint32_t>(descText + 0xA7A, 0x445566);
            std::vector<uint8_t*> controls = { text, descText };
            uint8_t* panel = WallMakePanel(11, controls);
            std::vector<uint8_t*> panels = { panel };
            WallAttachOriginalPanels(engine.screen, panels);
            g_wallTextDisplay = text;
            g_wallDescText = descText;
            g_wallSprite = sprite;
            g_wallLog.clear();
            oracle_test::EntryPatch descPatch(kOrigGetScriptDesc,
                reinterpret_cast<const void*>(&WallRecordScriptDescOriginal));
            oracle_test::EntryPatch bossPatch(kOrigGetItemBoss,
                reinterpret_cast<const void*>(&WallRecordGetItemBoss));
            oracle_test::EntryPatch colorPatch(kOrigSetItemTextColor,
                reinterpret_cast<const void*>(&WallRecordSetItemTextColor));
            oracle_test::EntryPatch removePatch(kOrigRemoveAll, reinterpret_cast<const void*>(&WallRecordRemoveAll));
            oracle_test::EntryPatch displayPatch(kOrigDisplayString,
                reinterpret_cast<const void*>(&WallRecordDisplayString));
            oracle_test::EntryPatch topPatch(kOrigSetTopString,
                reinterpret_cast<const void*>(&WallRecordSetTopString));
            oracle_test::EntryPatch popupPatch(kOrigUpdatePopupPanel,
                reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t)>(0x5E7C50)(engine.screen, nullptr, arm.newItem);
            originalLog = g_wallLog;
            std::memcpy(&originalIndex, engine.screen + kScriptIndexOffset, 4);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        new (&our.Screen()->m_cUIManager.field_36) CCriticalSection();
        auto* list = new CStringList();
        for (const std::string& s : scripts) {
            list->AddTail(s.c_str());
        }
        our.Screen()->m_pScripts = list;
        our.Screen()->m_nScriptIndex = arm.oldIndex;
        our.Screen()->m_nSelectedCharacter = 0;
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        WallInitOursArray(our.Game(), sprite, 1);
        uint8_t* text = new uint8_t[0xB00]();
        uint8_t* descText = new uint8_t[0xB00]();
        Put<uint32_t>(text + kControlIdOffset, 2);
        Put<uint32_t>(descText + kControlIdOffset, 4);
        reinterpret_cast<CUIControlTextDisplay*>(text)->m_plstStrings = reinterpret_cast<CTypedPtrList<CPtrList, CDisplayString*>*>(new uint8_t[0x20]());
        reinterpret_cast<CUIControlTextDisplay*>(descText)->m_plstStrings = reinterpret_cast<CTypedPtrList<CPtrList, CDisplayString*>*>(new uint8_t[0x20]());
        reinterpret_cast<CUIControlTextDisplay*>(text)->m_rgbTextColor = 0x112233;
        reinterpret_cast<CUIControlTextDisplay*>(descText)->m_rgbTextColor = 0x445566;
        std::vector<uint8_t*> controls = { text, descText };
        uint8_t* panel = WallMakePanel(11, controls);
        std::vector<uint8_t*> panels = { panel };
        WallAttachOursPanels(our.Screen(), panels);
        g_wallTextDisplay = text;
        g_wallDescText = descText;
        g_wallSprite = sprite;
        g_wallLog.clear();
        oracle_test::EntryPatch descPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeScriptDesc)),
            reinterpret_cast<const void*>(&WallRecordScriptDescOurs));
        oracle_test::EntryPatch bossPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetItemBoss)),
            reinterpret_cast<const void*>(&WallRecordGetItemBoss));
        oracle_test::EntryPatch colorPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSetItemTextColor)),
            reinterpret_cast<const void*>(&WallRecordSetItemTextColor));
        oracle_test::EntryPatch removePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallRemoveAll)),
            reinterpret_cast<const void*>(&WallRecordRemoveAll));
        oracle_test::EntryPatch displayPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDisplayString)),
            reinterpret_cast<const void*>(&WallRecordDisplayString));
        oracle_test::EntryPatch topPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetTopString)),
            reinterpret_cast<const void*>(&WallRecordSetTopString));
        oracle_test::EntryPatch popupPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdatePopupPanel)),
            reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
        our.Screen()->OnScriptItemSelect(arm.newItem);
        const std::vector<std::string> oursLog = g_wallLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalIndex, our.Screen()->m_nScriptIndex);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5F7340 CUIControlButtonCharacterFeatsCircle::Render -----------------

int32_t g_wallFeatValue;
int32_t g_wallFeatMax;
int32_t g_wallCanSelectFeat;

uintptr_t __fastcall WallRecordDimmGetResObject(void* self, void* edx, const void* ref, uint32_t type, int warn)
{
    (void)self;
    (void)edx;
    (void)warn;
    WallAdd("getResObject ref=" + WallRefString(ref) + " type=" + Num(type));
    return 0;
}

__declspec(noinline) CRes* B2ProbeDimmGetResObject(CDimm* self, const CResRef& ref, USHORT type, BOOL warn)
{
    CRes* result = self->GetResObject(ref, type, warn);
    g_wallProbeSink = 140;
    return result;
}

int32_t __fastcall WallRecordCellFrameSet(void* self, void* edx, int frame)
{
    (void)self;
    (void)edx;
    WallAdd("frameSet frame=" + Num(frame));
    return 1;
}

__declspec(noinline) int32_t B2ProbeCellFrameSet(CVidCell* self, SHORT frame)
{
    const int32_t result = self->FrameSet(frame) ? 1 : 0;
    g_wallProbeSink = 141;
    return result;
}

int32_t __fastcall WallRecordCellRender(void* self, void* edx, int surface, int x, int y, const void* rect,
    void* poly, int nPolys, uint32_t flags, int trans)
{
    (void)self;
    (void)edx;
    (void)poly;
    const int32_t* r = static_cast<const int32_t*>(rect);
    WallAdd("cellRender surface=" + Num(surface) + " x=" + Num(x) + " y=" + Num(y) + " rect="
        + Num(r != nullptr ? r[0] : 0) + "," + Num(r != nullptr ? r[1] : 0) + ","
        + Num(r != nullptr ? r[2] : 0) + "," + Num(r != nullptr ? r[3] : 0) + " nPolys=" + Num(nPolys)
        + " flags=" + Num(flags) + " trans=" + Num(trans));
    return 1;
}

__declspec(noinline) int32_t B2ProbeCellRender(CVidCell* self, int x, int y, const CRect& clip)
{
    const int32_t result = self->CVidCell::Render(0, x, y, clip, nullptr, 0, 0, -1) ? 1 : 0;
    g_wallProbeSink = 142;
    return result;
}

int32_t __fastcall WallRecordGetFeatValue(void* self, void* edx, uint32_t feat)
{
    (void)self;
    (void)edx;
    WallAdd("featValue feat=" + Num(feat));
    return g_wallFeatValue;
}

__declspec(noinline) int32_t B2ProbeGetFeatValue(CGameSprite* self, UINT feat)
{
    const int32_t result = self->GetFeatValue(feat);
    g_wallProbeSink = 143;
    return result;
}

int32_t __fastcall WallRecordGetMaxFeatValue(void* self, void* edx, uint32_t feat)
{
    (void)self;
    (void)edx;
    WallAdd("maxFeatValue feat=" + Num(feat));
    return g_wallFeatMax;
}

__declspec(noinline) int32_t B2ProbeGetMaxFeatValue(CGameSprite* self, UINT feat)
{
    const int32_t result = self->GetMaxFeatValue(feat);
    g_wallProbeSink = 144;
    return result;
}

int32_t __fastcall WallRecordSub763A40(void* self, void* edx, uint32_t feat, int a2)
{
    (void)self;
    (void)edx;
    WallAdd("canSelectFeat feat=" + Num(feat) + " a2=" + Num(a2));
    return g_wallCanSelectFeat;
}

__declspec(noinline) int32_t B2ProbeSub763A40(CGameSprite* self, UINT feat, INT a2)
{
    const int32_t result = self->sub_763A40(feat, a2) ? 1 : 0;
    g_wallProbeSink = 145;
    return result;
}

constexpr uintptr_t kOrigDimmGetResObject = 0x786DF0;
constexpr uintptr_t kOrigCellFrameSet = 0x7ADFF0;
constexpr uintptr_t kOrigCellRender = 0x7AEAD0;
constexpr uintptr_t kOrigGetFeatValue = 0x762E20;
constexpr uintptr_t kOrigGetMaxFeatValue = 0x7630A0;
constexpr uintptr_t kOrigSub763A40 = 0x763A40;

void WallFeatsCircleRenderCase(CaseContext& ctx)
{
    const WallFeatTable feats = BuildWallFeatTable();
    struct Arm {
        DWORD id;
        int topFeat;
        int active;
        int inactive;
        int renderCount;
        int force;
        int value;
        int maxValue;
        int canSelect;
        int originX;
        int originY;
        int panelX;
        int panelY;
        int dirtyLeft;
        int dirtyTop;
    };
    const Arm arms[] = {
        { 36, 0, 0, 0, 1, 1, 1, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 36, 7, 0, 1, 1, 1, 1, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 36, 7, 1, 0, 0, 0, 1, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 36, 7, 1, 0, 0, 1, 1, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 40, 7, 1, 0, 1, 1, 1, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 45, 31, 1, 0, 1, 1, 4, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 46, 0, 1, 0, 1, 1, 5, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 51, 0, 1, 0, 1, 1, 0, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 56, 0, 1, 0, 1, 1, 0, 5, 1, 10, 20, 100, 200, 5, 6 },
        { 61, 0, 1, 0, 1, 1, 1, 4, 0, 10, 20, 100, 200, 5, 6 },
        { 66, 0, 1, 0, 1, 1, 1, 5, 0, 10, 20, 100, 200, 5, 6 },
        { 71, 0, 1, 0, 1, 1, 0, 0, 0, 10, 20, 100, 200, 5, 6 },
        { 76, 0, 1, 0, 1, 1, 0, 5, 1, 0, 0, 0, 0, 0, 0 },
        { 80, 0, 1, 0, 1, 1, 1, 5, 0, 30, 40, 0, 0, 10, 20 },
        { 36, 39, 1, 0, 1, 1, 1, 5, 0, 10, 20, 100, 200, 5, 6 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("id " + Num(arm.id) + ", top " + Num(arm.topFeat) + ", active " + Num(arm.active)
            + ", inactive " + Num(arm.inactive) + ", renderCount " + Num(arm.renderCount) + ", force "
            + Num(arm.force) + ", value " + Num(arm.value) + ", max " + Num(arm.maxValue) + ", canSelect "
            + Num(arm.canSelect));
        int32_t originalResult = 0;
        std::vector<std::string> originalLog;
        int32_t originalRenderCount = 0;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            InstallWallFeatsOriginal(engine.game, feats);
            g_pChitin = nullptr;
            uint8_t* manager = OriginalBlock(0x200);
            Put<uint32_t>(manager + 0x56, 0x848218u);
            InitializeOriginalCriticalSection(manager + 0x5E);
            Put<int32_t>(manager + 0xAA, 0);
            uint8_t* panel = MakePanelBlock(1);
            Put<uint32_t>(panel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(manager)));
            Put<int32_t>(panel + 0x24, arm.panelX);
            Put<int32_t>(panel + 0x28, arm.panelY);
            uint8_t* control = OriginalBlock(0x700);
            Put<uint32_t>(control + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            Put<uint32_t>(control + kControlIdOffset, arm.id);
            Put<int32_t>(control + 0xE, arm.originX);
            Put<int32_t>(control + 0x12, arm.originY);
            Put<int32_t>(control + 0x16, 30);
            Put<int32_t>(control + 0x1A, 40);
            Put<uint8_t>(control + 0x1E, static_cast<uint8_t>(arm.active));
            Put<int32_t>(control + 0x22, arm.dirtyLeft);
            Put<int32_t>(control + 0x26, arm.dirtyTop);
            Put<int32_t>(control + 0x2A, 200);
            Put<int32_t>(control + 0x2E, 200);
            Put<int32_t>(control + 0x32, arm.inactive);
            Put<int16_t>(control + 0x132, static_cast<int16_t>(arm.renderCount));
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            Put<int32_t>(engine.screen + 0x1840, 5);
            Put<int16_t>(engine.screen + kCharTopFeatOffset, static_cast<int16_t>(arm.topFeat));
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<uint32_t>(engine.chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine.screen)));
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 5);
            Put<uint32_t>(engine.chitin + kObjectGameOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine.game)));
            Put<uint32_t>(engine.chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine.screen)));
            // The engine character pointer is in chitin, not the game.
            Put<uint32_t>(engine.chitin + kEngineCharacterOffset, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine.screen)));
            g_wallControl = control;
            g_wallSprite = sprite;
            g_wallFeatValue = arm.value;
            g_wallFeatMax = arm.maxValue;
            g_wallCanSelectFeat = arm.canSelect;
            g_wallLog.clear();
            oracle_test::EntryPatch dimmPatch(kOrigDimmGetResObject, reinterpret_cast<const void*>(&WallRecordDimmGetResObject));
            oracle_test::EntryPatch framePatch(kOrigCellFrameSet, reinterpret_cast<const void*>(&WallRecordCellFrameSet));
            oracle_test::EntryPatch renderPatch(kOrigCellRender, reinterpret_cast<const void*>(&WallRecordCellRender));
            oracle_test::EntryPatch valuePatch(kOrigGetFeatValue, reinterpret_cast<const void*>(&WallRecordGetFeatValue));
            oracle_test::EntryPatch maxPatch(kOrigGetMaxFeatValue, reinterpret_cast<const void*>(&WallRecordGetMaxFeatValue));
            oracle_test::EntryPatch canPatch(kOrigSub763A40, reinterpret_cast<const void*>(&WallRecordSub763A40));
            originalResult = reinterpret_cast<int32_t(__fastcall*)(void*, void*, int)>(0x5F7340)(control, nullptr, arm.force)
                ? 1
                : 0;
            originalLog = g_wallLog;
            std::memcpy(&originalRenderCount, control + 0x132, 2);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        InstallWallFeatsOurs(our.Game(), feats);
        uint8_t* manager = new uint8_t[0x200]();
        new (&reinterpret_cast<CUIManager*>(manager)->field_56) CCriticalSection();
        Put<int32_t>(manager + 0xAA, 0);
        uint8_t* panel = MakePanelBlock(1);
        Put<uint32_t>(panel, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(manager)));
        Put<int32_t>(panel + 0x24, arm.panelX);
        Put<int32_t>(panel + 0x28, arm.panelY);
        uint8_t* control = new uint8_t[0x700]();
        Put<uint32_t>(control + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<uint32_t>(control + kControlIdOffset, arm.id);
        Put<int32_t>(control + 0xE, arm.originX);
        Put<int32_t>(control + 0x12, arm.originY);
        Put<int32_t>(control + 0x16, 30);
        Put<int32_t>(control + 0x1A, 40);
        Put<uint8_t>(control + 0x1E, static_cast<uint8_t>(arm.active));
        Put<int32_t>(control + 0x22, arm.dirtyLeft);
        Put<int32_t>(control + 0x26, arm.dirtyTop);
        Put<int32_t>(control + 0x2A, 200);
        Put<int32_t>(control + 0x2E, 200);
        Put<int32_t>(control + 0x32, arm.inactive);
        Put<int16_t>(control + 0x132, static_cast<int16_t>(arm.renderCount));
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        our.Screen()->field_1840 = 5;
        our.Screen()->m_nTopFeat = static_cast<SHORT>(arm.topFeat);
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        WallInitOursArray(our.Game(), sprite, 5);
        g_wallControl = control;
        g_wallSprite = sprite;
        g_wallFeatValue = arm.value;
        g_wallFeatMax = arm.maxValue;
        g_wallCanSelectFeat = arm.canSelect;
        g_wallLog.clear();
        oracle_test::EntryPatch dimmPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDimmGetResObject)),
            reinterpret_cast<const void*>(&WallRecordDimmGetResObject));
        oracle_test::EntryPatch framePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCellFrameSet)),
            reinterpret_cast<const void*>(&WallRecordCellFrameSet));
        oracle_test::EntryPatch renderPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCellRender)),
            reinterpret_cast<const void*>(&WallRecordCellRender));
        oracle_test::EntryPatch valuePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetFeatValue)),
            reinterpret_cast<const void*>(&WallRecordGetFeatValue));
        oracle_test::EntryPatch maxPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetMaxFeatValue)),
            reinterpret_cast<const void*>(&WallRecordGetMaxFeatValue));
        oracle_test::EntryPatch canPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSub763A40)),
            reinterpret_cast<const void*>(&WallRecordSub763A40));
        const int32_t oursResult = reinterpret_cast<CUIControlButtonCharacterFeatsCircle*>(control)
                                       ->CUIControlButtonCharacterFeatsCircle::Render(arm.force)
            ? 1
            : 0;
        const std::vector<std::string> oursLog = g_wallLog;
        int16_t oursRenderCount = 0;
        std::memcpy(&oursRenderCount, control + 0x132, 2);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
        oracle::Compare(ctx, originalRenderCount, static_cast<int32_t>(oursRenderCount));
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5EBFA0 CUIControlButtonCharacter5EBC60::OnLButtonClick ---------------

int32_t g_wallDimmNull;
void* g_wallFakeResBlock;
void* g_wallCreateChar;
void* g_wallExpectedSpellList;
int32_t g_wallSpellUsable;
int32_t g_wallIsSpellSchool;
int32_t g_wallSpellSchool;
int32_t g_wallSpellDesc;
int32_t g_wallMaxKnownReturn;
int32_t g_wallMaxKnownBonus;
uint32_t g_wallSpellId;

uintptr_t __fastcall WallRecordDimmGetResObjectSpell(void* self, void* edx, const void* ref, uint32_t type, int warn)
{
    (void)self;
    (void)edx;
    (void)warn;
    WallAdd("getResObject ref=" + WallRefString(ref) + " type=" + Num(type));
    return g_wallDimmNull ? 0 : reinterpret_cast<uintptr_t>(g_wallFakeResBlock);
}

int32_t __fastcall WallRecordResRequest(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("resRequest self=") + (self == g_wallFakeResBlock ? "1" : "0"));
    return 1;
}

__declspec(noinline) int32_t B2ProbeResRequest(CRes* self)
{
    const int32_t result = self->Request();
    g_wallProbeSink = 150;
    return result;
}

int32_t __fastcall WallRecordResCancel(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("resCancel self=") + (self == g_wallFakeResBlock ? "1" : "0"));
    return 1;
}

__declspec(noinline) int32_t B2ProbeResCancel(CRes* self)
{
    const int32_t result = self->CancelRequest();
    g_wallProbeSink = 151;
    return result;
}

void __fastcall WallRecordReleaseResObject(void* self, void* edx, void* res)
{
    (void)self;
    (void)edx;
    WallAdd(std::string("releaseResObject res=") + (res == g_wallFakeResBlock ? "1" : "0"));
}

__declspec(noinline) void B2ProbeReleaseResObject(CDimm* self, CRes* res)
{
    self->ReleaseResObject(res);
    g_wallProbeSink = 152;
}

int32_t __fastcall WallRecordSpellDemand(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("spellDemand");
    return 1;
}

__declspec(noinline) int32_t B2ProbeSpellDemand(CSpell* self)
{
    const int32_t result = self->Demand() ? 1 : 0;
    g_wallProbeSink = 153;
    return result;
}

int32_t __fastcall WallRecordSpellRelease(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("spellRelease");
    return 1;
}

__declspec(noinline) int32_t B2ProbeSpellRelease(CSpell* self)
{
    const int32_t result = self->Release() ? 1 : 0;
    g_wallProbeSink = 154;
    return result;
}

int32_t __fastcall WallRecordSpellDescription(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("spellDescription " + Num(g_wallSpellDesc));
    return g_wallSpellDesc;
}

__declspec(noinline) int32_t B2ProbeSpellDescription(CSpell* self)
{
    const int32_t result = self->GetDescription();
    g_wallProbeSink = 155;
    return result;
}

int32_t __fastcall WallRecordSpellGetSchool(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("spellSchool " + Num(g_wallSpellSchool));
    return g_wallSpellSchool;
}

__declspec(noinline) int32_t B2ProbeSpellGetSchool(CSpell* self)
{
    const int32_t result = self->GetSchool();
    g_wallProbeSink = 156;
    return result;
}

int32_t __fastcall WallRecordSpellUsable(void* self, void* edx, void* sprite)
{
    (void)self;
    (void)edx;
    WallAdd(std::string("spellUsable sprite=") + (sprite == g_wallSprite ? "1" : "0"));
    return g_wallSpellUsable;
}

__declspec(noinline) int32_t B2ProbeSpellUsable(CSpell* self, CGameSprite* sprite)
{
    const int32_t result = self->CheckUsableBy(sprite) ? 1 : 0;
    g_wallProbeSink = 157;
    return result;
}

int32_t __fastcall WallRecordMaxKnownSpells(void* self, void* edx, const uint8_t* nClass, const void* typeAI,
    void* dstats, uint32_t spec, uint32_t level, int32_t* bonus)
{
    (void)self;
    (void)edx;
    const uint8_t* t = static_cast<const uint8_t*>(typeAI);
    const uint8_t* d = static_cast<const uint8_t*>(dstats);
    const uint32_t cls = nClass != nullptr ? *nClass : 0;
    WallAdd("maxKnown class=" + Num(cls) + " race=" + Num(t != nullptr ? t[6] : 0) + " gender="
        + Num(t != nullptr ? t[0x14] : 0) + " level=" + Num(d != nullptr ? d[0x46] : 0) + " spec=" + Num(spec)
        + " spellLevel=" + Num(level));
    if (bonus != nullptr) {
        *bonus = g_wallMaxKnownBonus;
    }
    return g_wallMaxKnownReturn;
}

__declspec(noinline) int32_t B2ProbeMaxKnownSpells(CRuleTables* self, const BYTE& nClass, const CAIObjectType& typeAI,
    CDerivedStats& DStats, DWORD spec, UINT level, INT& bonus)
{
    const int32_t result = self->GetMaxKnownSpells(nClass, typeAI, DStats, spec, level, bonus);
    g_wallProbeSink = 158;
    return result;
}

uint32_t __fastcall WallRecordSpellcasterIndex(void* self, void* edx, const uint8_t* nClass)
{
    (void)self;
    (void)edx;
    WallAdd("spellcasterIndex class=" + Num(nClass != nullptr ? *nClass : 0));
    return 0;
}

__declspec(noinline) uint32_t B2ProbeSpellcasterIndex(CInfGame* self, const BYTE& nClass)
{
    const uint32_t result = self->GetSpellcasterIndex(nClass);
    g_wallProbeSink = 159;
    return result;
}

int32_t __fastcall WallRecordSpellFind(void* self, void* edx, const void* ref, uint32_t* id)
{
    (void)self;
    (void)edx;
    WallAdd("spellFind ref=" + WallRefString(ref));
    if (id != nullptr) {
        *id = g_wallSpellId;
    }
    return 1;
}

__declspec(noinline) int32_t B2ProbeSpellFind(CSpellResRefList* self, const CResRef& ref, UINT& id)
{
    const bool result = self->Find(ref, id);
    g_wallProbeSink = 160;
    return result ? 1 : 0;
}

int32_t __fastcall WallRecordGroupedAdd(void* self, void* edx, const uint32_t* id, const uint32_t* level,
    const uint32_t* a3, const uint32_t* a4, const uint32_t* a5)
{
    (void)edx;
    WallAdd(std::string("spellListAdd self=") + (self == g_wallExpectedSpellList ? "1" : "0") + " id="
        + Num(id != nullptr ? *id : 0) + " level=" + Num(level != nullptr ? *level : 0) + " uses="
        + Num(a3 != nullptr ? *a3 : 0) + " a4=" + Num(a4 != nullptr ? *a4 : 0) + " a5="
        + Num(a5 != nullptr ? *a5 : 0));
    return 1;
}

__declspec(noinline) int32_t B2ProbeGroupedAdd(CGameSpriteGroupedSpellList* self, const UINT& id, const UINT& level,
    const unsigned int& a3, const unsigned int& a4, const unsigned int& a5)
{
    const int32_t result = self->Add(id, level, a3, a4, a5) ? 1 : 0;
    g_wallProbeSink = 161;
    return result;
}

int32_t __fastcall WallRecordGroupedRemoveOriginal(void* self, void* edx, const uint32_t* id,
    const uint32_t* level, uint32_t a3, const uint32_t* a4, const uint32_t* a5)
{
    (void)edx;
    WallAdd(std::string("spellListRemove self=") + (self == g_wallExpectedSpellList ? "1" : "0") + " id="
        + Num(id != nullptr ? *id : 0) + " level=" + Num(level != nullptr ? *level : 0) + " uses=" + Num(a3)
        + " a4=" + Num(a4 != nullptr ? *a4 : 0) + " a5=" + Num(a5 != nullptr ? *a5 : 0));
    return 1;
}

int32_t __fastcall WallRecordGroupedRemoveOurs(void* self, void* edx, const uint32_t* id,
    const uint32_t* level, const uint32_t* a3, const uint32_t* a4, const uint32_t* a5)
{
    (void)edx;
    WallAdd(std::string("spellListRemove self=") + (self == g_wallExpectedSpellList ? "1" : "0") + " id="
        + Num(id != nullptr ? *id : 0) + " level=" + Num(level != nullptr ? *level : 0) + " uses="
        + Num(a3 != nullptr ? *a3 : 0) + " a4=" + Num(a4 != nullptr ? *a4 : 0) + " a5="
        + Num(a5 != nullptr ? *a5 : 0));
    return 1;
}

__declspec(noinline) int32_t B2ProbeGroupedRemove(CGameSpriteGroupedSpellList* self, const UINT& id,
    const UINT& level, const unsigned int& a3, const unsigned int& a4, const unsigned int& a5)
{
    const int32_t result = self->Remove(id, level, a3, a4, a5) ? 1 : 0;
    g_wallProbeSink = 162;
    return result;
}

void __fastcall WallRecordSetSelectedSpell(void* self, void* edx, int selected)
{
    (void)edx;
    WallAdd("setSelected id=" + Num(WallControlId(self)) + " selected=" + Num(selected));
    Put<int32_t>(static_cast<uint8_t*>(self) + 0x66A, selected);
}

int32_t __fastcall WallRecordIsSpellSchool(void* self, void* edx, int school)
{
    (void)edx;
    WallAdd(std::string("isSpellSchool self=") + (self == g_wallSprite ? "1" : "0") + " school=" + Num(school));
    return g_wallIsSpellSchool;
}

__declspec(noinline) int32_t B2ProbeIsSpellSchool(CGameSprite* self, BYTE school)
{
    const int32_t result = self->IsSpellSchool(school) ? 1 : 0;
    g_wallProbeSink = 163;
    return result;
}

void __fastcall WallRecordSub618D10(void* self, void* edx, int level, void* sprite)
{
    (void)edx;
    WallAdd(std::string("specialistSpell self=") + (self == g_wallCreateChar ? "1" : "0") + " level=" + Num(level)
        + " sprite=" + (sprite == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) int32_t B2ProbeSub618D10(CScreenCreateChar* self, BYTE level, CGameSprite* sprite)
{
    const int32_t result = self->sub_618D10(level, sprite) ? 1 : 0;
    g_wallProbeSink = 164;
    return result;
}

constexpr uintptr_t kOrigResRequest = 0x77E610;
constexpr uintptr_t kOrigResCancel = 0x77E370;
constexpr uintptr_t kOrigReleaseResObject = 0x787CE0;
constexpr uintptr_t kOrigSpellDemand = 0x54A380;
constexpr uintptr_t kOrigSpellRelease = 0x54A3C0;
constexpr uintptr_t kOrigSpellDescription = 0x54AD30;
constexpr uintptr_t kOrigSpellSchool = 0x54B000;
constexpr uintptr_t kOrigSpellUsable = 0x54AA40;
constexpr uintptr_t kOrigMaxKnownSpells = 0x5431E0;
constexpr uintptr_t kOrigSpellcasterIndex = 0x5CA5D0;
constexpr uintptr_t kOrigSpellFind = 0x5CA160;
constexpr uintptr_t kOrigGroupedAdd = 0x725F20;
constexpr uintptr_t kOrigGroupedRemove = 0x725F90;
constexpr uintptr_t kOrigIsSpellSchool = 0x703170;
constexpr uintptr_t kOrigSub618D10 = 0x618D10;

void WallKnownSpellClickCase(CaseContext& ctx)
{
    struct Arm {
        int selected;
        int extra;
        int resNull;
        BYTE nClass;
        BYTE spellLevel;
        DWORD specialization;
        int spellUsable;
        int isSpellSchool;
        int spellSchool;
        int maxReturn;
        int maxBonus;
        uint32_t spellId;
        const char* resref;
    };
    const Arm arms[] = {
        { 1, 2, 0, CAIOBJECTTYPE_C_WIZARD, 1, 0x4000, 1, 0, 3, 10, 0, 42, "SPWI101" },
        { 0, 1, 0, CAIOBJECTTYPE_C_WIZARD, 1, 0x4000, 1, 0, 3, 2, 1, 42, "SPWI101" },
        { 0, 1, 0, CAIOBJECTTYPE_C_WIZARD, 1, 0, 0, 0, 3, 2, 1, 42, "SPWI101" },
        { 0, 0, 0, CAIOBJECTTYPE_C_WIZARD, 2, 0x4000, 1, 0, 3, 2, 1, 42, "SPWI202" },
        { 0, 1, 1, CAIOBJECTTYPE_C_WIZARD, 1, 0x4000, 1, 0, 3, 2, 1, 42, "SPWI101" },
        { 0, 2, 0, CAIOBJECTTYPE_C_BARD, 2, 0, 1, 0, 3, 3, 2, 7, "SPWI202" },
        { 0, 2, 0, CAIOBJECTTYPE_C_SORCERER, 3, 0, 1, 1, 4, 4, 1, 8, "SPWI303" },
        { 0, 2, 0, CAIOBJECTTYPE_C_WIZARD, 4, 0, 1, 0, 5, 5, 0, 9, "SPWI404" },
        { 1, 0, 0, CAIOBJECTTYPE_C_BARD, 1, 0, 1, 0, 3, 3, 2, 11, "SPWI101" },
        { 0, 1, 0, CAIOBJECTTYPE_C_BARD, 1, 0, 1, 1, 2, 1, 1, 12, "SPWI101" },
        { 0, 2, 0, CAIOBJECTTYPE_C_CLERIC, 1, 0, 1, 0, 6, 2, 1, 13, "SPPR101" },
        { 1, 0, 0, CAIOBJECTTYPE_C_WIZARD, 1, 0x4000, 0, 0, 3, 2, 1, 42, "SPWI101" },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs(std::string("clicked ") + Num(arm.selected) + ", extra " + Num(arm.extra) + ", resNull "
            + Num(arm.resNull) + ", class " + Num(arm.nClass) + ", spellLevel " + Num(arm.spellLevel)
            + ", spec " + Num(arm.specialization) + ", usable " + Num(arm.spellUsable) + ", isSchool "
            + Num(arm.isSpellSchool));
        std::vector<std::string> originalLog;
        int32_t originalSelected = 0;
        int32_t originalExtra = 0;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* createChar = OriginalBlock(0x100);
            Put<uint32_t>(engine.chitin + 0x1C64, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(createChar)));
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 1);
            Put<uint32_t>(sprite + kSpriteBaseStats + 0x268, arm.specialization);
            Put<uint8_t>(sprite + 0x3E36 + 6, 1);
            Put<uint8_t>(sprite + 0x3E36 + 0x14, 1);
            Put<uint8_t>(sprite + kSpriteDerivedStatsOffset + 0x46, 5);
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            Put<int32_t>(engine.screen + kExtraMageSpellsOffset, arm.extra);
            Put<uint8_t>(engine.screen + kClassOffset, arm.nClass);
            Put<uint8_t>(engine.screen + kSpellLevelOffset, arm.spellLevel);
            uint8_t* panel = MakePanelBlock(30);
            uint8_t* control = OriginalBlock(0x700);
            Put<uint32_t>(control + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            Put<uint32_t>(control + kControlIdOffset, 7);
            Put<int32_t>(control + 0x66A, arm.selected);
            std::memset(control + 0x66E, 0, 8);
            std::memset(control + 0x676, 0, 8);
            std::memcpy(control + 0x676, arm.resref, std::strlen(arm.resref));
            uint8_t* fakeRes = OriginalBlock(0x100);
            g_wallFakeResBlock = fakeRes;
            g_wallDimmNull = arm.resNull;
            g_wallExpectedSpellList = sprite + 0x4284;
            g_wallSprite = sprite;
            g_wallCreateChar = createChar;
            g_wallSpellUsable = arm.spellUsable;
            g_wallIsSpellSchool = arm.isSpellSchool;
            g_wallSpellSchool = arm.spellSchool;
            g_wallSpellDesc = 7001;
            g_wallMaxKnownReturn = arm.maxReturn;
            g_wallMaxKnownBonus = arm.maxBonus;
            g_wallSpellId = arm.spellId;
            g_wallControl = control;
            g_wallLog.clear();
            oracle_test::EntryPatch dimmPatch(kOrigDimmGetResObject,
                reinterpret_cast<const void*>(&WallRecordDimmGetResObjectSpell));
            oracle_test::EntryPatch reqPatch(kOrigResRequest, reinterpret_cast<const void*>(&WallRecordResRequest));
            oracle_test::EntryPatch cancelPatch(kOrigResCancel, reinterpret_cast<const void*>(&WallRecordResCancel));
            oracle_test::EntryPatch releasePatch(kOrigReleaseResObject,
                reinterpret_cast<const void*>(&WallRecordReleaseResObject));
            oracle_test::EntryPatch demandPatch(kOrigSpellDemand, reinterpret_cast<const void*>(&WallRecordSpellDemand));
            oracle_test::EntryPatch spellRelPatch(kOrigSpellRelease, reinterpret_cast<const void*>(&WallRecordSpellRelease));
            oracle_test::EntryPatch descPatch(kOrigSpellDescription,
                reinterpret_cast<const void*>(&WallRecordSpellDescription));
            oracle_test::EntryPatch schoolPatch(kOrigSpellSchool, reinterpret_cast<const void*>(&WallRecordSpellGetSchool));
            oracle_test::EntryPatch usablePatch(kOrigSpellUsable, reinterpret_cast<const void*>(&WallRecordSpellUsable));
            oracle_test::EntryPatch maxPatch(kOrigMaxKnownSpells, reinterpret_cast<const void*>(&WallRecordMaxKnownSpells));
            oracle_test::EntryPatch indexPatch(kOrigSpellcasterIndex,
                reinterpret_cast<const void*>(&WallRecordSpellcasterIndex));
            oracle_test::EntryPatch findPatch(kOrigSpellFind, reinterpret_cast<const void*>(&WallRecordSpellFind));
            oracle_test::EntryPatch addPatch(kOrigGroupedAdd, reinterpret_cast<const void*>(&WallRecordGroupedAdd));
            oracle_test::EntryPatch removePatch(kOrigGroupedRemove, reinterpret_cast<const void*>(&WallRecordGroupedRemoveOriginal));
            oracle_test::EntryPatch selectedPatch(kOrigSetSelected, reinterpret_cast<const void*>(&WallRecordSetSelectedSpell));
            oracle_test::EntryPatch isSchoolPatch(kOrigIsSpellSchool,
                reinterpret_cast<const void*>(&WallRecordIsSpellSchool));
            oracle_test::EntryPatch specialistPatch(kOrigSub618D10, reinterpret_cast<const void*>(&WallRecordSub618D10));
            oracle_test::EntryPatch helpPatch(kOrigUpdateHelp, reinterpret_cast<const void*>(&WallRecordUpdateHelp));
            oracle_test::EntryPatch popupPatch(kOrigUpdatePopupPanel,
                reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
            reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(0x5EBFA0)(control, nullptr, 0, 0);
            originalLog = g_wallLog;
            std::memcpy(&originalSelected, control + 0x66A, 4);
            std::memcpy(&originalExtra, engine.screen + kExtraMageSpellsOffset, 4);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        auto* createChar = new uint8_t[0x100]();
        our.Chitin()->m_pEngineCreateChar = reinterpret_cast<CScreenCreateChar*>(createChar);
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        WallInitOursArray(our.Game(), sprite, 1);
        sprite->m_baseStats.m_specialization = arm.specialization;
        sprite->m_startTypeAI.m_nRace = 1;
        sprite->m_startTypeAI.m_nGender = 1;
        sprite->m_derivedStats.m_nLevel = 5;
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        our.Screen()->m_nSelectedCharacter = 0;
        our.Screen()->m_nExtraMageSpells = arm.extra;
        our.Screen()->m_nClass = arm.nClass;
        our.Screen()->m_nSpellLevel = arm.spellLevel;
        uint8_t* panel = MakePanelBlock(30);
        uint8_t* control = new uint8_t[0x700]();
        Put<uint32_t>(control + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        Put<uint32_t>(control + kControlIdOffset, 7);
        Put<int32_t>(control + 0x66A, arm.selected);
        std::memset(control + 0x66E, 0, 8);
        std::memset(control + 0x676, 0, 8);
        std::memcpy(control + 0x676, arm.resref, std::strlen(arm.resref));
        uint8_t* fakeRes = new uint8_t[0x100]();
        g_wallFakeResBlock = fakeRes;
        g_wallDimmNull = arm.resNull;
        g_wallExpectedSpellList = &sprite->m_spells.m_spellsByClass[0];
        g_wallSprite = sprite;
        g_wallCreateChar = createChar;
        g_wallSpellUsable = arm.spellUsable;
        g_wallIsSpellSchool = arm.isSpellSchool;
        g_wallSpellSchool = arm.spellSchool;
        g_wallSpellDesc = 7001;
        g_wallMaxKnownReturn = arm.maxReturn;
        g_wallMaxKnownBonus = arm.maxBonus;
        g_wallSpellId = arm.spellId;
        g_wallControl = control;
        g_wallLog.clear();
        oracle_test::EntryPatch dimmPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDimmGetResObject)),
            reinterpret_cast<const void*>(&WallRecordDimmGetResObjectSpell));
        oracle_test::EntryPatch reqPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeResRequest)),
            reinterpret_cast<const void*>(&WallRecordResRequest));
        oracle_test::EntryPatch cancelPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeResCancel)),
            reinterpret_cast<const void*>(&WallRecordResCancel));
        oracle_test::EntryPatch releasePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeReleaseResObject)),
            reinterpret_cast<const void*>(&WallRecordReleaseResObject));
        oracle_test::EntryPatch demandPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellDemand)),
            reinterpret_cast<const void*>(&WallRecordSpellDemand));
        oracle_test::EntryPatch spellRelPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellRelease)),
            reinterpret_cast<const void*>(&WallRecordSpellRelease));
        oracle_test::EntryPatch descPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellDescription)),
            reinterpret_cast<const void*>(&WallRecordSpellDescription));
        oracle_test::EntryPatch schoolPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellGetSchool)),
            reinterpret_cast<const void*>(&WallRecordSpellGetSchool));
        oracle_test::EntryPatch usablePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellUsable)),
            reinterpret_cast<const void*>(&WallRecordSpellUsable));
        oracle_test::EntryPatch maxPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeMaxKnownSpells)),
            reinterpret_cast<const void*>(&WallRecordMaxKnownSpells));
        oracle_test::EntryPatch indexPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellcasterIndex)),
            reinterpret_cast<const void*>(&WallRecordSpellcasterIndex));
        oracle_test::EntryPatch findPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellFind)),
            reinterpret_cast<const void*>(&WallRecordSpellFind));
        oracle_test::EntryPatch addPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGroupedAdd)),
            reinterpret_cast<const void*>(&WallRecordGroupedAdd));
        oracle_test::EntryPatch removePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGroupedRemove)),
            reinterpret_cast<const void*>(&WallRecordGroupedRemoveOurs));
        oracle_test::EntryPatch selectedPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetSelected)),
            reinterpret_cast<const void*>(&WallRecordSetSelectedSpell));
        oracle_test::EntryPatch isSchoolPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeIsSpellSchool)),
            reinterpret_cast<const void*>(&WallRecordIsSpellSchool));
        oracle_test::EntryPatch specialistPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSub618D10)),
            reinterpret_cast<const void*>(&WallRecordSub618D10));
        oracle_test::EntryPatch helpPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateHelp)),
            reinterpret_cast<const void*>(&WallRecordUpdateHelp));
        oracle_test::EntryPatch popupPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdatePopupPanel)),
            reinterpret_cast<const void*>(&WallRecordUpdatePopupPanel));
        reinterpret_cast<CUIControlButtonCharacter5EBC60*>(control)
            ->CUIControlButtonCharacter5EBC60::OnLButtonClick(CPoint(0, 0));
        const std::vector<std::string> oursLog = g_wallLog;
        int32_t oursSelected = 0;
        std::memcpy(&oursSelected, control + 0x66A, 4);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalSelected, oursSelected);
        oracle::Compare(ctx, originalExtra, our.Screen()->m_nExtraMageSpells);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5DBDE0 CScreenCharacter::UpdateMainPanel -----------------------------

CString g_b2StringOut;
int32_t g_wallAC;
void* g_wallPortraitControl;

void WallLogTextForceColor(void* pText, uint32_t color, const char* format, va_list* args)
{
    char buffer[512];
    buffer[0] = '\0';
    if (format != nullptr) {
        std::vsnprintf(buffer, sizeof(buffer), format, *args);
    }
    WallAdd(std::string("textColor=") + Num(WallSelfTag(pText)) + " color=" + Num(color) + " s=" + buffer);
}

void __cdecl WallRecordUpdateTextForceColorOurs(void* pText, uint32_t color, const char* format, ...)
{
    va_list args;
    va_start(args, format);
    WallLogTextForceColor(pText, color, format, &args);
    va_end(args);
}

void __cdecl WallRecordUpdateTextForceColorOriginal(void* self, void* pText, uint32_t color, const char* format, ...)
{
    (void)self;
    va_list args;
    va_start(args, format);
    WallLogTextForceColor(pText, color, format, &args);
    va_end(args);
}

__declspec(noinline) void B2ProbeUpdateTextForceColor(CUIControlTextDisplay* pText)
{
    CBaldurEngine::UpdateTextForceColor(pText, 0, "%s", "x");
    g_wallProbeSink = 170;
}

void __fastcall WallRecordUpdateGeneralInfo(void* self, void* edx, void* text, void* sprite)
{
    (void)edx;
    WallAdd(std::string("updateGeneral self=") + (self == g_wallScreen ? "1" : "0") + " text="
        + Num(WallSelfTag(text)) + " sprite=" + (sprite == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeUpdateGeneralInfo(CScreenCharacter* self, CUIControlTextDisplay* text, CGameSprite* sprite)
{
    self->UpdateGeneralInformation(text, sprite);
    g_wallProbeSink = 171;
}

void __fastcall WallRecordUpdateEquipmentInfo(void* self, void* edx, void* text, void* sprite)
{
    (void)edx;
    WallAdd(std::string("updateEquipment self=") + (self == g_wallScreen ? "1" : "0") + " text="
        + Num(WallSelfTag(text)) + " sprite=" + (sprite == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeUpdateEquipmentInfo(CScreenCharacter* self, CUIControlTextDisplay* text,
    CGameSprite* sprite)
{
    self->UpdateEquipmentInformation(text, sprite);
    g_wallProbeSink = 172;
}

void __fastcall WallRecordUpdateMiscInfo(void* self, void* edx, void* text, void* sprite)
{
    (void)edx;
    WallAdd(std::string("updateMisc self=") + (self == g_wallScreen ? "1" : "0") + " text="
        + Num(WallSelfTag(text)) + " sprite=" + (sprite == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeUpdateMiscInfo(CScreenCharacter* self, CUIControlTextDisplay* text, CGameSprite* sprite)
{
    self->UpdateMiscInformation(text, sprite);
    g_wallProbeSink = 173;
}

void __fastcall WallRecordDisplaySkills(void* self, void* edx, void* text)
{
    (void)edx;
    WallAdd(std::string("displaySkills self=") + (self == g_wallSprite ? "1" : "0") + " text="
        + Num(WallSelfTag(text)));
}

__declspec(noinline) void B2ProbeDisplaySkills(CGameSprite* self, CUIControlTextDisplay* text)
{
    self->DisplaySkills(text);
    g_wallProbeSink = 174;
}

void __fastcall WallRecordDisplayFeats(void* self, void* edx, void* text)
{
    (void)edx;
    WallAdd(std::string("displayFeats self=") + (self == g_wallSprite ? "1" : "0") + " text="
        + Num(WallSelfTag(text)));
}

__declspec(noinline) void B2ProbeDisplayFeats(CGameSprite* self, CUIControlTextDisplay* text)
{
    self->DisplayFeats(text);
    g_wallProbeSink = 175;
}

void __fastcall WallRecordSetPortrait(void* self, void* edx, const void* res)
{
    (void)edx;
    WallAdd(std::string("setPortrait self=") + (self == g_wallPortraitControl ? "1" : "0") + " res="
        + WallRefString(res));
}

__declspec(noinline) void B2ProbeSetPortrait(CUIControlButtonCharacterPortrait* self, const CResRef& res)
{
    self->SetPortrait(res);
    g_wallProbeSink = 176;
}

int32_t __fastcall WallRecordCheckViewableModifyable(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("checkViewableModifyable self=") + (self == g_wallScreen ? "1" : "0"));
    return 0;
}

__declspec(noinline) void B2ProbeCheckViewableModifyable(CScreenCharacter* self)
{
    self->CheckMultiPlayerViewableModifyable();
    g_wallProbeSink = 177;
}

int32_t __fastcall WallRecordGetAC(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("getAC self=") + (self == g_wallSprite ? "1" : "0"));
    return g_wallAC;
}

__declspec(noinline) int32_t B2ProbeGetAC(CGameSprite* self)
{
    const int32_t result = self->GetAC();
    g_wallProbeSink = 178;
    return result;
}

void __fastcall WallRecordRaceMixedOriginal(void* self, void* edx, uint32_t raceArg, void* out, uint32_t subArg)
{
    (void)self;
    (void)edx;
    const uint32_t race = raceArg & 0xFF;
    const uint32_t sub = subArg & 0xFF;
    std::string text = "race" + Num(race) + ":" + Num(sub);
    WallAdd("raceMixed race=" + Num(race) + " sub=" + Num(sub));
    WallFillOriginalString(out, text);
}

void __fastcall WallRecordRaceMixedOurs(void* self, void* edx, uint32_t raceArg, void* out, uint32_t subArg)
{
    (void)self;
    (void)edx;
    const uint32_t race = raceArg & 0xFF;
    const uint32_t sub = subArg & 0xFF;
    std::string text = "race" + Num(race) + ":" + Num(sub);
    WallAdd("raceMixed race=" + Num(race) + " sub=" + Num(sub));
    WallFillOursString(out, text);
}

__declspec(noinline) void B2ProbeRaceMixed(CRuleTables* self, BYTE race, CString& out, BYTE sub)
{
    self->GetRaceStringMixed(race, out, sub);
    g_wallProbeSink = 179;
}

constexpr uintptr_t kOrigUpdateGeneralInfo = 0x5DC9D0;
constexpr uintptr_t kOrigUpdateEquipmentInfo = 0x5DE2C0;
constexpr uintptr_t kOrigUpdateMiscInfo = 0x5E0200;
constexpr uintptr_t kOrigDisplaySkills = 0x765E40;
constexpr uintptr_t kOrigDisplayFeats = 0x765C50;
constexpr uintptr_t kOrigSetPortrait = 0x61D0E0;
constexpr uintptr_t kOrigCheckViewableModifyable = 0x5E94C0;
constexpr uintptr_t kOrigGetAC = 0x723CC0;
constexpr uintptr_t kOrigRaceMixed = 0x544DB0;

void WallUpdateMainPanelCase(CaseContext& ctx)
{
    struct Arm {
        int viewable;
        int modifyable;
        int folder;
        int changed;
        int oldTop;
        int canLevelUp;
        int dead;
        int polymorphed;
        int flags800;
        int suppressHP;
        int ac;
        int name;
        BYTE race;
        BYTE sub;
        BYTE alignment;
        const char* portrait;
        BYTE abilities[6];
        BYTE bases[6];
        int hitPoints;
        int maxHP;
        int str, dex, con, intel, wis, chr;
    };
    const Arm arms[] = {
        { 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 12, 1111, 1, 0, 0x11, "PORTLG01", { 12, 10, 14, 8, 16, 9 }, { 10, 10, 10, 11, 11, 10 }, 20, 25,
            12, 10, 14, 8, 16, 9 },
        { 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 18, 2222, 4, 2, 0x21, "ALE00002", { 9, 15, 8, 13, 10, 11 }, { 9, 15, 8, 13, 10, 11 }, 31, 31,
            9, 15, 8, 13, 10, 11 },
        { 1, 1, 2, 1, 0, 1, 0, 0, 1, 0, 15, 3333, 2, 1, 0x13, "MONK0003", { 14, 12, 10, 10, 11, 15 }, { 12, 12, 10, 10, 11, 15 }, 40, 40,
            14, 12, 10, 10, 11, 15 },
        { 1, 1, 3, 0, 2, 0, 1, 0, 0, 0, 8, 4444, 6, 0, 0x22, "GNOME004", { 8, 9, 16, 17, 14, 12 }, { 8, 9, 16, 17, 14, 12 }, 7, 7,
            8, 9, 16, 17, 14, 12 },
        { 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 10, 5555, 3, 0, 0x12, "PORTRAIT", { 10, 10, 10, 10, 10, 10 }, { 10, 10, 10, 10, 10, 10 }, 5, 5,
            10, 10, 10, 10, 10, 10 },
        { 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 11, 6666, 5, 0, 0x31, "PORTRAIT", { 8, 8, 16, 17, 16, 6 }, { 8, 8, 18, 17, 18, 6 }, 6, 6,
            8, 8, 16, 17, 16, 6 },
        { 1, 1, 0, 1, 0, 1, 0, 1, 1, 0, 13, 7777, 7, 0, 0x32, "PORTRAIT", { 15, 15, 15, 15, 15, 15 }, { 15, 15, 15, 15, 15, 15 }, 50, 50,
            15, 15, 15, 15, 15, 15 },
        { 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 14, 8888, 1, 0, 0x33, "PORTRAIT", { 16, 16, 16, 16, 16, 16 }, { 16, 16, 16, 16, 16, 16 }, 60, 60,
            16, 16, 16, 16, 16, 16 },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs(std::string("viewable ") + Num(arm.viewable) + ", modifyable " + Num(arm.modifyable) + ", folder "
            + Num(arm.folder) + ", changed " + Num(arm.changed) + ", top " + Num(arm.oldTop) + ", canLevelUp "
            + Num(arm.canLevelUp) + ", dead " + Num(arm.dead) + ", polymorphed " + Num(arm.polymorphed) + ", flags "
            + Num(arm.flags800) + ", suppressHP " + Num(arm.suppressHP));
        std::vector<std::string> originalLog;
        int32_t originalBar = 0;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            uint8_t* derived = sprite + kSpriteDerivedStatsOffset;
            uint8_t* base = sprite + kSpriteBaseStats;
            Put<uint32_t>(sprite, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
            Put<uint8_t*>(base + 0x00, nullptr);
            Put<uint32_t>(base + 0x00, static_cast<uint32_t>(arm.name));
            Put<uint32_t>(base + 0x08, arm.flags800 ? 0x800 : 0);
            Put<SHORT>(base + 0x1C, static_cast<SHORT>(arm.hitPoints));
            std::memcpy(base + 0x34, arm.portrait, 8);
            const int abilityOffsets[6] = { 0x25E, 0x25F, 0x260, 0x261, 0x262, 0x263 };
            const int baseAbilityOffsets[6] = { 0x25E, 0x25F, 0x260, 0x261, 0x262, 0x263 };
            for (int i = 0; i < 6; i++) {
                base[baseAbilityOffsets[i]] = arm.bases[i];
            }
            Put<uint32_t>(derived, arm.dead ? 0x800 : 0);
            Put<SHORT>(derived + 0x04, static_cast<SHORT>(arm.maxHP));
            Put<SHORT>(derived + 0x54, static_cast<SHORT>(arm.str));
            Put<SHORT>(derived + 0x56, static_cast<SHORT>(arm.intel));
            Put<SHORT>(derived + 0x58, static_cast<SHORT>(arm.wis));
            Put<SHORT>(derived + 0x5A, static_cast<SHORT>(arm.dex));
            Put<SHORT>(derived + 0x5C, static_cast<SHORT>(arm.con));
            Put<SHORT>(derived + 0x5E, static_cast<SHORT>(arm.chr));
            Put<uint8_t>(derived + 0x9A, static_cast<uint8_t>(arm.polymorphed));
            if (arm.suppressHP) {
                derived[0xEC + (SPLSTATE_SUPPRESS_HP_INFO / 8)] |= static_cast<uint8_t>(1 << (SPLSTATE_SUPPRESS_HP_INFO % 8));
            }
            uint8_t* typeAI = OriginalBlock(0x3C);
            typeAI[6] = arm.race;
            typeAI[7] = arm.sub;
            typeAI[0x15] = arm.alignment;
            g_wallTypeAI = typeAI;
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            Put<int32_t>(engine.screen + 0x7FA, arm.viewable);
            Put<int32_t>(engine.screen + 0x7FE, arm.modifyable);
            Put<uint8_t>(engine.screen + 0x1844, static_cast<uint8_t>(arm.folder));
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 1);
            uint8_t* text = new uint8_t[0xB00]();
            Put<uint32_t>(text + kControlIdOffset, 45);
            Put<uint32_t>(text + 0x52, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(new uint8_t[0x20]())));
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(text + 0xAB0, nullptr, "");
            Put<int16_t>(text + 0x5A, static_cast<int16_t>(arm.oldTop));
            std::vector<uint8_t*> controls;
            controls.push_back(WallMakeControl(46, nullptr, 0, 0));
            controls.push_back(WallMakeControl(45, nullptr, 0, 0));
            controls[1] = text;
            Put<uint32_t>(text + kControlIdOffset, 45);
            for (DWORD id : { 1u, 50u, 36u, 37u, 60u, 61u, 62u, 63u }) {
                controls.push_back(WallMakeControl(id, nullptr, 0, 0));
            }
            Put<uint32_t>(controls[2] + kControlIdOffset, 1);
            uint8_t* panel = WallMakePanel(2, controls);
            Put<uint32_t>(text + 0x6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            for (size_t i = 0; i < controls.size(); i++) {
                Put<uint32_t>(controls[i] + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            }
            g_wallPortraitControl = controls[2];
            std::vector<uint8_t*> panels = { panel };
            WallAttachOriginalPanels(engine.screen, panels);
            g_wallSprite = sprite;
            g_wallTextDisplay = text;
            g_wallAC = arm.ac;
            g_wallCanLevelUp = arm.canLevelUp;
            g_wallLog.clear();
            oracle_test::EntryPatch genPatch(kOrigUpdateGeneralInfo, reinterpret_cast<const void*>(&WallRecordUpdateGeneralInfo));
            oracle_test::EntryPatch eqPatch(kOrigUpdateEquipmentInfo, reinterpret_cast<const void*>(&WallRecordUpdateEquipmentInfo));
            oracle_test::EntryPatch miscPatch(kOrigUpdateMiscInfo, reinterpret_cast<const void*>(&WallRecordUpdateMiscInfo));
            oracle_test::EntryPatch skillsPatch(kOrigDisplaySkills, reinterpret_cast<const void*>(&WallRecordDisplaySkills));
            oracle_test::EntryPatch featsPatch(kOrigDisplayFeats, reinterpret_cast<const void*>(&WallRecordDisplayFeats));
            oracle_test::EntryPatch portraitPatch(kOrigSetPortrait, reinterpret_cast<const void*>(&WallRecordSetPortrait));
            oracle_test::EntryPatch viewPatch(kOrigCheckViewableModifyable, reinterpret_cast<const void*>(&WallRecordCheckViewableModifyable));
            oracle_test::EntryPatch acPatch(kOrigGetAC, reinterpret_cast<const void*>(&WallRecordGetAC));
            oracle_test::EntryPatch racePatch(kOrigRaceMixed, reinterpret_cast<const void*>(&WallRecordRaceMixedOriginal));
            oracle_test::EntryPatch canPatch(kOrigCanLevelUp, reinterpret_cast<const void*>(&WallRecordCanLevelUp));
            oracle_test::EntryPatch labelPatch(kOrigUpdateLabel, reinterpret_cast<const void*>(&WallRecordUpdateLabelOriginal));
            oracle_test::EntryPatch highlightPatch(kOrigHighlightLabel, reinterpret_cast<const void*>(&WallRecordHighlightLabelOriginal));
            oracle_test::EntryPatch textPatch(kOrigUpdateText, reinterpret_cast<const void*>(&WallRecordUpdateTextOriginal));
            oracle_test::EntryPatch colorPatch(kOrigUpdateTextForceColor, reinterpret_cast<const void*>(&WallRecordUpdateTextForceColorOriginal));
            oracle_test::EntryPatch fetchPatch(kOrigFetchString, reinterpret_cast<const void*>(&WallRecordFetchStringOriginal));
            oracle_test::EntryPatch removePatch(kOrigRemoveAll, reinterpret_cast<const void*>(&WallRecordRemoveAll));
            oracle_test::EntryPatch topPatch(kOrigSetTopString, reinterpret_cast<const void*>(&WallRecordSetTopString));
            oracle_test::EntryPatch enablePatch(kOrigSetEnabled, reinterpret_cast<const void*>(&WallRecordSetEnabled));
            oracle_test::EntryPatch selectPatch(kOrigSetSelected, reinterpret_cast<const void*>(&WallRecordSetSelected));
            reinterpret_cast<void(__fastcall*)(void*, void*, int)>(0x5DBDE0)(engine.screen, nullptr, arm.changed);
            originalLog = g_wallLog;
            uint8_t* bar = nullptr;
            std::memcpy(&bar, engine.screen + 0xFA, 4);
            originalBar = bar == controls[0] ? 1 : 0;
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        Put<uint32_t>(reinterpret_cast<uint8_t*>(sprite),
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
        sprite->m_baseStats.m_name = static_cast<DWORD>(arm.name);
        sprite->m_baseStats.m_flags = arm.flags800 ? 0x800 : 0;
        sprite->m_baseStats.m_hitPoints = static_cast<SHORT>(arm.hitPoints);
        std::memcpy(sprite->m_baseStats.m_portraitLarge, arm.portrait, 8);
        BYTE* baseAbilities[6] = { &sprite->m_baseStats.m_STRBase, &sprite->m_baseStats.m_INTBase,
            &sprite->m_baseStats.m_WISBase, &sprite->m_baseStats.m_DEXBase, &sprite->m_baseStats.m_CONBase,
            &sprite->m_baseStats.m_CHRBase };
        for (int i = 0; i < 6; i++) {
            *baseAbilities[i] = arm.bases[i];
        }
        sprite->m_derivedStats.m_generalState = arm.dead ? 0x800 : 0;
        sprite->m_derivedStats.m_nMaxHitPoints = static_cast<SHORT>(arm.maxHP);
        sprite->m_derivedStats.m_nSTR = static_cast<SHORT>(arm.str);
        sprite->m_derivedStats.m_nINT = static_cast<SHORT>(arm.intel);
        sprite->m_derivedStats.m_nWIS = static_cast<SHORT>(arm.wis);
        sprite->m_derivedStats.m_nDEX = static_cast<SHORT>(arm.dex);
        sprite->m_derivedStats.m_nCON = static_cast<SHORT>(arm.con);
        sprite->m_derivedStats.m_nCHR = static_cast<SHORT>(arm.chr);
        sprite->m_derivedStats.m_bPolymorphed = arm.polymorphed ? TRUE : FALSE;
        if (arm.suppressHP) {
            sprite->m_derivedStats.m_spellStates.set(SPLSTATE_SUPPRESS_HP_INFO);
        }
        auto* typeAI = new uint8_t[0x3C]();
        typeAI[6] = arm.race;
        typeAI[7] = arm.sub;
        typeAI[0x15] = arm.alignment;
        g_wallTypeAI = typeAI;
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        our.Screen()->m_nSelectedCharacter = 0;
        our.Screen()->m_bMultiPlayerViewable = arm.viewable;
        our.Screen()->m_bMultiPlayerModifyable = arm.modifyable;
        our.Screen()->field_1844 = static_cast<unsigned char>(arm.folder);
        WallInitOursArray(our.Game(), sprite, 1);
        uint8_t* text = new uint8_t[0xB00]();
        auto* textObj = reinterpret_cast<CUIControlTextDisplay*>(text);
        Put<uint32_t>(text + kControlIdOffset, 45);
        textObj->m_plstStrings = reinterpret_cast<CTypedPtrList<CPtrList, CDisplayString*>*>(new uint8_t[0x20]());
        new (&textObj->m_sNameSeparator) CString();
        textObj->field_5A = static_cast<short>(arm.oldTop);
        std::vector<uint8_t*> controls;
        controls.push_back(WallMakeControl(46, nullptr, 0, 0));
        controls.push_back(text);
        for (DWORD id : { 1u, 50u, 36u, 37u, 60u, 61u, 62u, 63u }) {
            controls.push_back(WallMakeControl(id, nullptr, 0, 0));
        }
        uint8_t* panel = WallMakePanel(2, controls);
        for (size_t i = 0; i < controls.size(); i++) {
            Put<uint32_t>(controls[i] + 6, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
        }
        g_wallPortraitControl = controls[2];
        std::vector<uint8_t*> panels = { panel };
        WallAttachOursPanels(our.Screen(), panels);
        g_wallSprite = sprite;
        g_wallTextDisplay = text;
        g_wallAC = arm.ac;
        g_wallCanLevelUp = arm.canLevelUp;
        g_wallLog.clear();
        oracle_test::EntryPatch genPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeUpdateGeneralInfo)),
            reinterpret_cast<const void*>(&WallRecordUpdateGeneralInfo));
        oracle_test::EntryPatch eqPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeUpdateEquipmentInfo)),
            reinterpret_cast<const void*>(&WallRecordUpdateEquipmentInfo));
        oracle_test::EntryPatch miscPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeUpdateMiscInfo)),
            reinterpret_cast<const void*>(&WallRecordUpdateMiscInfo));
        oracle_test::EntryPatch skillsPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDisplaySkills)),
            reinterpret_cast<const void*>(&WallRecordDisplaySkills));
        oracle_test::EntryPatch featsPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDisplayFeats)),
            reinterpret_cast<const void*>(&WallRecordDisplayFeats));
        oracle_test::EntryPatch portraitPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSetPortrait)),
            reinterpret_cast<const void*>(&WallRecordSetPortrait));
        oracle_test::EntryPatch viewPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCheckViewableModifyable)),
            reinterpret_cast<const void*>(&WallRecordCheckViewableModifyable));
        oracle_test::EntryPatch acPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetAC)),
            reinterpret_cast<const void*>(&WallRecordGetAC));
        oracle_test::EntryPatch racePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeRaceMixed)),
            reinterpret_cast<const void*>(&WallRecordRaceMixedOurs));
        oracle_test::EntryPatch canPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCanLevelUp)),
            reinterpret_cast<const void*>(&WallRecordCanLevelUp));
        oracle_test::EntryPatch labelPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateLabel)),
            reinterpret_cast<const void*>(&WallRecordUpdateLabelOurs));
        oracle_test::EntryPatch highlightPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallHighlightLabel)),
            reinterpret_cast<const void*>(&WallRecordHighlightLabelOurs));
        oracle_test::EntryPatch textPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateText)),
            reinterpret_cast<const void*>(&WallRecordUpdateTextOurs));
        oracle_test::EntryPatch colorPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeUpdateTextForceColor)),
            reinterpret_cast<const void*>(&WallRecordUpdateTextForceColorOurs));
        oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeFetchString)),
            reinterpret_cast<const void*>(&WallRecordFetchStringOurs));
        oracle_test::EntryPatch removePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallRemoveAll)),
            reinterpret_cast<const void*>(&WallRecordRemoveAll));
        oracle_test::EntryPatch topPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetTopString)),
            reinterpret_cast<const void*>(&WallRecordSetTopString));
        oracle_test::EntryPatch enablePatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetEnabled)),
            reinterpret_cast<const void*>(&WallRecordSetEnabled));
        oracle_test::EntryPatch selectPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallSetSelected)),
            reinterpret_cast<const void*>(&WallRecordSetSelected));
        our.Screen()->UpdateMainPanel(arm.changed != 0 ? TRUE : FALSE);
        const std::vector<std::string> oursLog = g_wallLog;
        const int32_t oursBar = reinterpret_cast<uint8_t*>(our.Screen()->m_pCurrentScrollBar) == controls[0] ? 1 : 0;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalBar, oursBar);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5DC9D0 CScreenCharacter::UpdateGeneralInformation --------------------

void __fastcall WallRecordUpdateSavingThrows(void* self, void* edx, void* text, void* dstats)
{
    (void)edx;
    const uint8_t* d = static_cast<const uint8_t*>(dstats);
    WallAdd(std::string("savingThrows self=") + (self == g_wallScreen ? "1" : "0") + " text="
        + Num(WallSelfTag(text)) + " level=" + Num(d != nullptr ? d[0x46] : 0));
}

__declspec(noinline) void B2ProbeUpdateSavingThrows(CScreenCharacter* self, CUIControlTextDisplay* text,
    CDerivedStats& dstats)
{
    self->UpdateSavingThrows(text, dstats);
    g_wallProbeSink = 180;
}

void __fastcall WallRecordClassMixedOriginal(void* self, void* edx, uint32_t classArg, uint32_t spec, uint32_t flags,
    void* out, int a5)
{
    (void)self;
    (void)edx;
    const uint32_t cls = classArg & 0xFF;
    std::string text = "class" + Num(cls) + ":" + Num(spec) + ":" + Num(flags);
    WallAdd("classMixed class=" + Num(cls) + " spec=" + Num(spec) + " flags=" + Num(flags) + " a5=" + Num(a5));
    WallFillOriginalString(out, text);
}

void __fastcall WallRecordClassMixedOurs(void* self, void* edx, uint32_t classArg, uint32_t spec, uint32_t flags,
    void* out, int a5)
{
    (void)self;
    (void)edx;
    const uint32_t cls = classArg & 0xFF;
    std::string text = "class" + Num(cls) + ":" + Num(spec) + ":" + Num(flags);
    WallAdd("classMixed class=" + Num(cls) + " spec=" + Num(spec) + " flags=" + Num(flags) + " a5=" + Num(a5));
    WallFillOursString(out, text);
}

__declspec(noinline) void B2ProbeClassMixed(CRuleTables* self, BYTE cls, DWORD spec, DWORD flags, CString& out, int a5)
{
    self->GetClassStringMixed(cls, spec, flags, out, a5);
    g_wallProbeSink = 181;
}

void __fastcall WallRecordAlignmentMixedOriginal(void* self, void* edx, uint32_t alignArg, void* out)
{
    (void)self;
    (void)edx;
    const uint32_t align = alignArg & 0xFF;
    WallAdd("alignmentMixed align=" + Num(align));
    WallFillOriginalString(out, "align" + Num(align));
}

void __fastcall WallRecordAlignmentMixedOurs(void* self, void* edx, uint32_t alignArg, void* out)
{
    (void)self;
    (void)edx;
    const uint32_t align = alignArg & 0xFF;
    WallAdd("alignmentMixed align=" + Num(align));
    WallFillOursString(out, "align" + Num(align));
}

__declspec(noinline) void B2ProbeAlignmentMixed(CRuleTables* self, BYTE align, CString& out)
{
    self->GetAlignmentStringMixed(align, out);
    g_wallProbeSink = 182;
}

void __fastcall WallRecordStateDescOriginal(void* self, void* edx, int state, void* out)
{
    (void)self;
    (void)edx;
    WallAdd("stateDesc state=" + Num(state));
    WallFillOriginalString(out, "state" + Num(state));
}

void __fastcall WallRecordStateDescOurs(void* self, void* edx, int state, void* out)
{
    (void)self;
    (void)edx;
    WallAdd("stateDesc state=" + Num(state));
    WallFillOursString(out, "state" + Num(state));
}

__declspec(noinline) void B2ProbeStateDesc(CRuleTables* self, INT state, CString& out)
{
    self->GetCharacterStateDescription(state, out);
    g_wallProbeSink = 183;
}

uint32_t __fastcall WallRecordNextLevelXP(void* self, void* edx, uint32_t levelArg)
{
    (void)self;
    (void)edx;
    const uint32_t level = levelArg & 0xFF;
    WallAdd("nextLevelXP level=" + Num(level));
    return 100000 + level;
}

__declspec(noinline) uint32_t B2ProbeNextLevelXP(CRuleTables* self, BYTE level)
{
    const uint32_t result = self->GetNextLevelXP(level);
    g_wallProbeSink = 184;
    return result;
}

int32_t g_wallEncMod;

int32_t __fastcall WallRecordEncumbrance(void* self, void* edx, void* sprite)
{
    (void)self;
    (void)edx;
    WallAdd(std::string("encumbrance sprite=") + (sprite == g_wallSprite ? "1" : "0"));
    return g_wallEncMod;
}

__declspec(noinline) int32_t B2ProbeEncumbrance(CRuleTables* self, CGameSprite* sprite)
{
    const int32_t result = self->GetEncumbranceMod(sprite);
    g_wallProbeSink = 185;
    return result;
}

int32_t g_wallHatedBonus;

int32_t __fastcall WallRecordHatedRaceBonus(void* self, void* edx, const uint8_t* race, const void* bstats)
{
    (void)self;
    (void)edx;
    (void)bstats;
    const int32_t value = race != nullptr ? *race : 0;
    WallAdd("hatedRaceBonus race=" + Num(value));
    return g_wallHatedBonus;
}

__declspec(noinline) int32_t B2ProbeHatedRaceBonus(CRuleTables* self, BYTE& race, const CCreatureFileHeader& bstats)
{
    const int32_t result = self->GetHatedRaceBonus(race, bstats);
    g_wallProbeSink = 186;
    return result;
}

int32_t g_wallWholeness;
int32_t g_wallLathander;

int32_t __fastcall WallRecordWholeness(void* self, void* edx, const void* typeAI, void* dstats)
{
    (void)self;
    (void)edx;
    const uint8_t* t = static_cast<const uint8_t*>(typeAI);
    const uint8_t* d = static_cast<const uint8_t*>(dstats);
    WallAdd("wholeness classMask=" + Num(t != nullptr ? t[0x18] : 0) + " level="
        + Num(d != nullptr ? d[0x46] : 0));
    return g_wallWholeness;
}

__declspec(noinline) int32_t B2ProbeWholeness(CRuleTables* self, const CAIObjectType& typeAI, CDerivedStats& DStats)
{
    const int32_t result = self->GetWholenessOfBodyAmount(typeAI, DStats);
    g_wallProbeSink = 187;
    return result;
}

int32_t __fastcall WallRecordLathander(void* self, void* edx, const void* typeAI, void* dstats)
{
    (void)self;
    (void)edx;
    const uint8_t* t = static_cast<const uint8_t*>(typeAI);
    const uint8_t* d = static_cast<const uint8_t*>(dstats);
    WallAdd("lathander classMask=" + Num(t != nullptr ? t[0x18] : 0) + " level="
        + Num(d != nullptr ? d[0x46] : 0));
    return g_wallLathander;
}

__declspec(noinline) int32_t B2ProbeLathander(CRuleTables* self, const CAIObjectType& typeAI, CDerivedStats& DStats)
{
    const int32_t result = self->GetLathanderRenewalAmount(typeAI, DStats);
    g_wallProbeSink = 188;
    return result;
}

uint32_t __fastcall WallRecordSpellcasterClass(void* self, void* edx, const uint32_t* index)
{
    (void)self;
    (void)edx;
    const uint32_t i = index != nullptr ? *index : 0;
    static const uint32_t classes[7] = { CAIOBJECTTYPE_C_BARD, CAIOBJECTTYPE_C_CLERIC,
        CAIOBJECTTYPE_C_DRUID, CAIOBJECTTYPE_C_PALADIN, CAIOBJECTTYPE_C_RANGER,
        CAIOBJECTTYPE_C_SORCERER, CAIOBJECTTYPE_C_WIZARD };
    const uint32_t cls = i < 7 ? classes[i] : CAIOBJECTTYPE_C_WIZARD;
    WallAdd("spellcasterClass index=" + Num(i) + " class=" + Num(cls));
    return cls;
}

__declspec(noinline) uint32_t B2ProbeSpellcasterClass(CInfGame* self, const UINT& index)
{
    const uint32_t result = self->GetSpellcasterClass(index);
    g_wallProbeSink = 189;
    return result;
}

uint32_t g_wallSpecialization;
uint32_t g_wallClassMask;
BYTE g_wallClassLevels[12];
uint32_t g_wallECL;
uint32_t g_wallFavoredClass;
uint32_t g_wallFavoredSpec;
int32_t g_wallMcPenalty;
uint32_t g_wallMonkBonus;
uint8_t g_wallFeatActive[512];
int32_t g_wallFeatRanks[512];

uint32_t __fastcall WallRecordGetSpecialization(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("specialization " + Num(g_wallSpecialization));
    return g_wallSpecialization;
}

__declspec(noinline) uint32_t B2ProbeGetSpecialization(CGameSprite* self)
{
    const uint32_t result = self->GetSpecialization();
    g_wallProbeSink = 190;
    return result;
}

int32_t __fastcall WallRecordHasClassMask(void* self, void* edx, uint32_t mask)
{
    (void)self;
    (void)edx;
    const bool result = (mask & g_wallClassMask) != 0;
    WallAdd("hasClassMask mask=" + Num(mask) + " result=" + (result ? "1" : "0"));
    return result ? 1 : 0;
}

__declspec(noinline) int32_t B2ProbeHasClassMask(CGameSprite* self, DWORD mask)
{
    const int32_t result = self->HasClassMask(mask) ? 1 : 0;
    g_wallProbeSink = 191;
    return result;
}

int32_t __fastcall WallRecordHasClassLevel(void* self, void* edx, int clsArg)
{
    (void)self;
    (void)edx;
    const int cls = clsArg & 0xFF;
    const bool result = cls >= 1 && cls <= 11 && g_wallClassLevels[cls - 1] != 0;
    WallAdd("hasClassLevel class=" + Num(cls) + " result=" + (result ? "1" : "0"));
    return result ? 1 : 0;
}

__declspec(noinline) int32_t B2ProbeHasClassLevel(CGameSprite* self, INT cls)
{
    const int32_t result = self->HasClassLevel(cls) ? 1 : 0;
    g_wallProbeSink = 192;
    return result;
}

int32_t __fastcall WallRecordGetClassLevel(void* self, void* edx, int clsArg)
{
    (void)self;
    (void)edx;
    const int cls = clsArg & 0xFF;
    const int32_t result = (cls >= 1 && cls <= 11) ? g_wallClassLevels[cls - 1] : 0;
    WallAdd("getClassLevel class=" + Num(cls) + " result=" + Num(result));
    return result;
}

__declspec(noinline) int32_t B2ProbeGetClassLevel(CGameSprite* self, INT cls)
{
    const int32_t result = self->GetClassLevel(cls);
    g_wallProbeSink = 193;
    return result;
}

int32_t __fastcall WallRecordEffectiveLevel(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("effectiveLevel " + Num(g_wallECL));
    return static_cast<int32_t>(g_wallECL);
}

__declspec(noinline) int32_t B2ProbeEffectiveLevel(CGameSprite* self)
{
    const int32_t result = self->GetEffectiveCharacterLevel();
    g_wallProbeSink = 194;
    return result;
}

int32_t __fastcall WallRecordRacialFavoredClass(void* self, void* edx, uint32_t* specOut)
{
    (void)self;
    (void)edx;
    if (specOut != nullptr) {
        *specOut = g_wallFavoredSpec;
    }
    WallAdd("racialFavoredClass " + Num(g_wallFavoredClass) + " spec=" + Num(g_wallFavoredSpec));
    return static_cast<int32_t>(g_wallFavoredClass);
}

__declspec(noinline) int32_t B2ProbeRacialFavoredClass(CGameSprite* self, DWORD& spec)
{
    const int32_t result = self->GetRacialFavoredClass(spec);
    g_wallProbeSink = 195;
    return result;
}

int32_t __fastcall WallRecordMulticlassPenalty(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("multiclassPenalty " + Num(g_wallMcPenalty));
    return g_wallMcPenalty;
}

__declspec(noinline) int32_t B2ProbeMulticlassPenalty(CGameSprite* self)
{
    const int32_t result = self->GetMulticlassingPenalty();
    g_wallProbeSink = 196;
    return result;
}

int32_t __fastcall WallRecordFeatActive(void* self, void* edx, uint32_t feat)
{
    (void)self;
    (void)edx;
    const bool result = feat < 512 && g_wallFeatActive[feat] != 0;
    WallAdd("featActive feat=" + Num(feat) + " result=" + (result ? "1" : "0"));
    return result ? 1 : 0;
}

__declspec(noinline) int32_t B2ProbeFeatActive(CGameSprite* self, UINT feat)
{
    const int32_t result = self->sub_763150(feat) ? 1 : 0;
    g_wallProbeSink = 197;
    return result;
}

int32_t __fastcall WallRecordFeatRanks(void* self, void* edx, uint32_t feat)
{
    (void)self;
    (void)edx;
    const int32_t result = feat < 512 ? g_wallFeatRanks[feat] : 0;
    WallAdd("featRanks feat=" + Num(feat) + " result=" + Num(result));
    return result;
}

__declspec(noinline) int32_t B2ProbeFeatRanks(CGameSprite* self, UINT feat)
{
    const int32_t result = self->sub_726270(feat);
    g_wallProbeSink = 198;
    return result;
}

int32_t __fastcall WallRecordMonkBonus(void* self, void* edx)
{
    (void)self;
    (void)edx;
    WallAdd("monkBonus " + Num(g_wallMonkBonus));
    return static_cast<int32_t>(g_wallMonkBonus);
}

__declspec(noinline) int32_t B2ProbeMonkBonus(CGameSprite* self)
{
    const int32_t result = self->sub_723F60();
    g_wallProbeSink = 199;
    return result;
}

constexpr uintptr_t kOrigUpdateSavingThrows = 0x5D79B0;
constexpr uintptr_t kOrigClassMixed = 0x544120;
constexpr uintptr_t kOrigAlignmentMixed = 0x545490;
constexpr uintptr_t kOrigStateDesc = 0x5446B0;
constexpr uintptr_t kOrigNextLevelXP = 0x5438D0;
constexpr uintptr_t kOrigEncumbrance = 0x546AA0;
constexpr uintptr_t kOrigHatedRaceBonus = 0x546860;
constexpr uintptr_t kOrigWholeness = 0x5449F0;
constexpr uintptr_t kOrigLathander = 0x544A20;
constexpr uintptr_t kOrigSpellcasterClass = 0x5CA730;
constexpr uintptr_t kOrigGetSpecialization = 0x728570;
constexpr uintptr_t kOrigHasClassMask = 0x762740;
constexpr uintptr_t kOrigHasClassLevel = 0x762830;
constexpr uintptr_t kOrigGetClassLevel = 0x762760;
constexpr uintptr_t kOrigEffectiveLevel = 0x764520;
constexpr uintptr_t kOrigRacialFavoredClass = 0x764590;
constexpr uintptr_t kOrigMulticlassPenalty = 0x7646E0;
constexpr uintptr_t kOrigFeatActive = 0x763150;
constexpr uintptr_t kOrigFeatRanks = 0x726270;
constexpr uintptr_t kOrigMonkBonus = 0x723F60;

void WallUpdateGeneralInformationCase(CaseContext& ctx)
{
    struct Arm {
        int level;
        BYTE classLevels[11];
        DWORD classMask;
        DWORD generalState;
        int xp;
        int ecl;
        BYTE race, sub, gender, alignment;
        int turnUndead;
        int layOnHands;
        int mcPenalty;
        uint32_t favoredClass;
        uint32_t favoredSpec;
        uint32_t specialization;
        int wholeness;
        int lathander;
        int encMod;
        int hatedBonus;
        int maxReturn;
        int maxBonus;
        const char* activeFeats;
        int featRanks[512];
        int resistFire, resistCold, resistElectricity, resistAcid, resistMagic, resistMissile, resistPoison;
        int resistCrushing, resistPiercing, resistSlashing, magicDamage;
        BYTE favoredEnemies[16];
    };
    Arm arms[4] = {};
    // Arm 0: minimal fighter.
    arms[0].level = 1;
    arms[0].classLevels[4] = 1;
    arms[0].classMask = 0x10;
    arms[0].generalState = 0;
    arms[0].xp = 1234;
    arms[0].ecl = 1;
    arms[0].race = 1;
    arms[0].sub = 0;
    arms[0].gender = 1;
    arms[0].alignment = 0x11;
    arms[0].favoredClass = CAIOBJECTTYPE_C_FIGHTER;
    arms[0].favoredSpec = 0;
    arms[0].specialization = 0;
    arms[0].encMod = 100;
    arms[0].maxReturn = 0;
    arms[0].maxBonus = 0;
    arms[0].activeFeats = "";
    arms[0].favoredEnemies[0] = CAIOBJECTTYPE_R_NO_RACE;
    // Arm 1: rich multiclass, dead, all branch stubs on.
    arms[1].level = 18;
    arms[1].classLevels[8] = 2;
    arms[1].classLevels[5] = 8;
    arms[1].classLevels[6] = 2;
    arms[1].classLevels[7] = 2;
    arms[1].classLevels[2] = 2;
    arms[1].classLevels[10] = 2;
    arms[1].classMask = 0x00000796;
    arms[1].generalState = 0x800;
    arms[1].xp = 99999;
    arms[1].ecl = 21;
    arms[1].race = 3;
    arms[1].sub = 1;
    arms[1].gender = 2;
    arms[1].alignment = 0x22;
    arms[1].turnUndead = 5;
    arms[1].layOnHands = 12;
    arms[1].mcPenalty = 20;
    arms[1].favoredClass = CAIOBJECTTYPE_C_WIZARD;
    arms[1].favoredSpec = 0x100;
    arms[1].specialization = 0x200;
    arms[1].wholeness = 16;
    arms[1].lathander = 4;
    arms[1].encMod = 75;
    arms[1].hatedBonus = 3;
    arms[1].maxReturn = 9;
    arms[1].maxBonus = 1;
    arms[1].activeFeats = "expertise";
    arms[1].featRanks[CGAMESPRITE_FEAT_EXPERTISE] = 2;
    arms[1].resistFire = 5;
    arms[1].resistCold = 6;
    arms[1].resistElectricity = 7;
    arms[1].resistAcid = 8;
    arms[1].resistMagic = 9;
    arms[1].resistMissile = 10;
    arms[1].resistPoison = 11;
    arms[1].resistCrushing = 12;
    arms[1].resistPiercing = 13;
    arms[1].resistSlashing = 14;
    arms[1].magicDamage = 15;
    const BYTE favored1[16] = { CAIOBJECTTYPE_R_OGRE, CAIOBJECTTYPE_R_GOBLIN, CAIOBJECTTYPE_R_UNDEAD, 0xFE, 0xFF };
    std::memcpy(arms[1].favoredEnemies, favored1, 16);
    // Arm 2: active feats and bard/sorcerer bonus spells.
    arms[2].level = 5;
    arms[2].classLevels[1] = 3;
    arms[2].classLevels[9] = 2;
    arms[2].classMask = CLASSMASK_BARD | CLASSMASK_SORCERER;
    arms[2].generalState = 0;
    arms[2].xp = 5000;
    arms[2].ecl = 5;
    arms[2].race = 2;
    arms[2].sub = 1;
    arms[2].gender = 1;
    arms[2].alignment = 0x12;
    arms[2].favoredClass = CAIOBJECTTYPE_C_BARD;
    arms[2].favoredSpec = 0;
    arms[2].specialization = 0;
    arms[2].encMod = 90;
    arms[2].hatedBonus = 1;
    arms[2].maxReturn = 2;
    arms[2].maxBonus = 2;
    arms[2].activeFeats = "all";
    for (int feat : { CGAMESPRITE_FEAT_ARTERIAL_STRIKE, CGAMESPRITE_FEAT_EXPERTISE, CGAMESPRITE_FEAT_HAMSTRING,
             CGAMESPRITE_FEAT_POWER_ATTACK, CGAMESPRITE_FEAT_RAPID_SHOT }) {
        arms[2].featRanks[feat] = 1;
    }
    arms[2].favoredEnemies[0] = CAIOBJECTTYPE_R_NO_RACE;
    // Arm 3: level 30 Godhood, three classes with no features.
    arms[3].level = 30;
    arms[3].classLevels[0] = 10;
    arms[3].classLevels[4] = 10;
    arms[3].classLevels[10] = 10;
    arms[3].classMask = 0;
    arms[3].generalState = 0;
    arms[3].xp = 0;
    arms[3].ecl = 30;
    arms[3].race = 6;
    arms[3].sub = 1;
    arms[3].gender = 1;
    arms[3].alignment = 0x21;
    arms[3].favoredClass = CAIOBJECTTYPE_C_FIGHTER;
    arms[3].favoredSpec = 0;
    arms[3].specialization = 0;
    arms[3].encMod = 100;
    arms[3].maxReturn = 0;
    arms[3].maxBonus = 0;
    arms[3].activeFeats = "";
    arms[3].favoredEnemies[0] = CAIOBJECTTYPE_R_NO_RACE;

    for (const Arm& arm : arms) {
        ctx.SetInputs("level " + Num(arm.level) + ", mask " + Num(arm.classMask) + ", state " + Num(arm.generalState)
            + ", xp " + Num(arm.xp) + ", ecl " + Num(arm.ecl) + ", feats " + arm.activeFeats);
        std::vector<std::string> originalLog;
        std::vector<std::string> originalTokens;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            Put<uint32_t>(sprite, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
            uint8_t* derived = sprite + kSpriteDerivedStatsOffset;
            uint8_t* base = sprite + kSpriteBaseStats;
            Put<uint32_t>(derived + 0x00, arm.generalState);
            Put<SHORT>(derived + 0x04, 40);
            Put<uint8_t>(derived + 0x46, static_cast<uint8_t>(arm.level));
            for (int i = 0; i < 11; i++) {
                Put<uint8_t>(derived + 0x47 + i, arm.classLevels[i]);
            }
            Put<SHORT>(derived + 0x54, 12);
            Put<SHORT>(derived + 0x56, 13);
            Put<SHORT>(derived + 0x58, 14);
            Put<SHORT>(derived + 0x5A, 15);
            Put<SHORT>(derived + 0x5C, 16);
            Put<SHORT>(derived + 0x5E, 17);
            Put<int32_t>(derived + 0x64, arm.xp);
            Put<SHORT>(derived + 0x90, static_cast<SHORT>(arm.turnUndead));
            Put<SHORT>(derived + 0x94, static_cast<SHORT>(arm.layOnHands));
            Put<uint32_t>(derived + 0xA2, arm.specialization);
            Put<uint32_t>(derived + 0x00, arm.generalState);
            Put<SHORT>(derived + 0x22, static_cast<SHORT>(arm.resistFire));
            Put<SHORT>(derived + 0x24, static_cast<SHORT>(arm.resistCold));
            Put<SHORT>(derived + 0x26, static_cast<SHORT>(arm.resistElectricity));
            Put<SHORT>(derived + 0x28, static_cast<SHORT>(arm.resistAcid));
            Put<SHORT>(derived + 0x2A, static_cast<SHORT>(arm.resistMagic));
            Put<SHORT>(derived + 0x30, static_cast<SHORT>(arm.resistSlashing));
            Put<SHORT>(derived + 0x32, static_cast<SHORT>(arm.resistCrushing));
            Put<SHORT>(derived + 0x34, static_cast<SHORT>(arm.resistPiercing));
            Put<SHORT>(derived + 0x36, static_cast<SHORT>(arm.resistMissile));
            Put<SHORT>(derived + 0xB8, static_cast<SHORT>(arm.magicDamage));
            Put<SHORT>(derived + 0xBA, static_cast<SHORT>(arm.resistPoison));
            for (int feat = 0; feat < 512; feat++) {
                if (arm.featRanks[feat] != 0) {
                    derived[0xEC + (feat / 8)] |= static_cast<uint8_t>(1 << (feat % 8));
                }
            }
            Put<uint32_t>(base + 0x08, arm.specialization != 0 ? 0x12 : 0);
            for (int i = 0; i < 16; i++) {
                base[0x253 + i] = arm.favoredEnemies[i];
            }
            Put<uint32_t>(base + 0x268, arm.specialization);
            uint8_t* typeAI = OriginalBlock(0x3C);
            typeAI[6] = arm.race;
            typeAI[7] = arm.sub;
            typeAI[8] = 5;
            typeAI[0x14] = arm.gender;
            typeAI[0x15] = arm.alignment;
            typeAI[0x18] = static_cast<uint8_t>(arm.classMask & 0xFF);
            typeAI[0x19] = static_cast<uint8_t>((arm.classMask >> 8) & 0xFF);
            g_wallTypeAI = typeAI;
            {
                const std::vector<std::string> cols = { "C0", "C1", "C2", "C3" };
                std::vector<std::string> rows;
                std::vector<std::string> cells;
                for (int r = 0; r < 30; r++) {
                    rows.push_back(std::to_string(r + 1));
                    cells.push_back("0");
                    cells.push_back("0");
                    cells.push_back("0");
                    cells.push_back(std::to_string(10 + r * 5));
                }
                FillOriginalC2DArray(engine.game + 0x700, cols, rows, cells, "0");
            }
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            uint8_t* spriteEntries = OriginalBlock(0x0C);
            (void)spriteEntries;
            WallInitOriginalArray(engine.game, spriteEntries, sprite, 1);
            uint8_t* text = new uint8_t[0xB00]();
            Put<uint32_t>(text + kControlIdOffset, 3);
            g_wallTextDisplay = text;
            g_wallSprite = sprite;
            g_wallSpecialization = arm.specialization;
            g_wallClassMask = arm.classMask;
            std::memcpy(g_wallClassLevels, arm.classLevels, 11);
            g_wallECL = arm.ecl;
            g_wallFavoredClass = arm.favoredClass;
            g_wallFavoredSpec = arm.favoredSpec;
            g_wallMcPenalty = arm.mcPenalty;
            g_wallMonkBonus = 3;
            std::memset(g_wallFeatActive, 0, sizeof(g_wallFeatActive));
            if (std::strcmp(arm.activeFeats, "all") == 0) {
                for (int feat : { CGAMESPRITE_FEAT_ARTERIAL_STRIKE, CGAMESPRITE_FEAT_EXPERTISE,
                         CGAMESPRITE_FEAT_HAMSTRING, CGAMESPRITE_FEAT_POWER_ATTACK, CGAMESPRITE_FEAT_RAPID_SHOT }) {
                    g_wallFeatActive[feat] = 1;
                }
            } else if (std::strcmp(arm.activeFeats, "expertise") == 0) {
                g_wallFeatActive[CGAMESPRITE_FEAT_EXPERTISE] = 1;
                g_wallFeatActive[CGAMESPRITE_FEAT_POWER_ATTACK] = 1;
            }
            std::memcpy(g_wallFeatRanks, arm.featRanks, sizeof(g_wallFeatRanks));
            g_wallEncMod = arm.encMod;
            g_wallHatedBonus = arm.hatedBonus;
            g_wallWholeness = arm.wholeness;
            g_wallLathander = arm.lathander;
            g_wallMaxKnownReturn = arm.maxReturn;
            g_wallMaxKnownBonus = arm.maxBonus;
            g_wallTokenSlots.clear();
            g_wallLog.clear();
            oracle_test::EntryPatch savingPatch(kOrigUpdateSavingThrows, reinterpret_cast<const void*>(&WallRecordUpdateSavingThrows));
            oracle_test::EntryPatch classPatch(kOrigClassMixed, reinterpret_cast<const void*>(&WallRecordClassMixedOriginal));
            oracle_test::EntryPatch racePatch(kOrigRaceMixed, reinterpret_cast<const void*>(&WallRecordRaceMixedOriginal));
            oracle_test::EntryPatch alignPatch(kOrigAlignmentMixed, reinterpret_cast<const void*>(&WallRecordAlignmentMixedOriginal));
            oracle_test::EntryPatch statePatch(kOrigStateDesc, reinterpret_cast<const void*>(&WallRecordStateDescOriginal));
            oracle_test::EntryPatch nextPatch(kOrigNextLevelXP, reinterpret_cast<const void*>(&WallRecordNextLevelXP));
            oracle_test::EntryPatch encPatch(kOrigEncumbrance, reinterpret_cast<const void*>(&WallRecordEncumbrance));
            oracle_test::EntryPatch hatedPatch(kOrigHatedRaceBonus, reinterpret_cast<const void*>(&WallRecordHatedRaceBonus));
            oracle_test::EntryPatch wholePatch(kOrigWholeness, reinterpret_cast<const void*>(&WallRecordWholeness));
            oracle_test::EntryPatch lathPatch(kOrigLathander, reinterpret_cast<const void*>(&WallRecordLathander));
            oracle_test::EntryPatch castPatch(kOrigSpellcasterClass, reinterpret_cast<const void*>(&WallRecordSpellcasterClass));
            oracle_test::EntryPatch specPatch(kOrigGetSpecialization, reinterpret_cast<const void*>(&WallRecordGetSpecialization));
            oracle_test::EntryPatch maskPatch(kOrigHasClassMask, reinterpret_cast<const void*>(&WallRecordHasClassMask));
            oracle_test::EntryPatch levelPatch(kOrigHasClassLevel, reinterpret_cast<const void*>(&WallRecordHasClassLevel));
            oracle_test::EntryPatch getLevelPatch(kOrigGetClassLevel, reinterpret_cast<const void*>(&WallRecordGetClassLevel));
            oracle_test::EntryPatch eclPatch(kOrigEffectiveLevel, reinterpret_cast<const void*>(&WallRecordEffectiveLevel));
            oracle_test::EntryPatch favoredPatch(kOrigRacialFavoredClass, reinterpret_cast<const void*>(&WallRecordRacialFavoredClass));
            oracle_test::EntryPatch mcPatch(kOrigMulticlassPenalty, reinterpret_cast<const void*>(&WallRecordMulticlassPenalty));
            oracle_test::EntryPatch activePatch(kOrigFeatActive, reinterpret_cast<const void*>(&WallRecordFeatActive));
            oracle_test::EntryPatch ranksPatch(kOrigFeatRanks, reinterpret_cast<const void*>(&WallRecordFeatRanks));
            oracle_test::EntryPatch monkPatch(kOrigMonkBonus, reinterpret_cast<const void*>(&WallRecordMonkBonus));
            oracle_test::EntryPatch maxPatch(kOrigMaxKnownSpells, reinterpret_cast<const void*>(&WallRecordMaxKnownSpells));
            oracle_test::EntryPatch labelPatch(kOrigUpdateLabel, reinterpret_cast<const void*>(&WallRecordUpdateLabelOriginal));
            oracle_test::EntryPatch textPatch(kOrigUpdateText, reinterpret_cast<const void*>(&WallRecordUpdateTextOriginal));
            oracle_test::EntryPatch noTrimPatch(kOrigUpdateTextNoTrim, reinterpret_cast<const void*>(&WallRecordUpdateTextNoTrimOriginal));
            oracle_test::EntryPatch colorPatch(kOrigUpdateTextForceColor, reinterpret_cast<const void*>(&WallRecordUpdateTextForceColorOriginal));
            oracle_test::EntryPatch fetchPatch(kOrigFetchString, reinterpret_cast<const void*>(&WallRecordFetchStringOriginal));
            oracle_test::EntryPatch displayPatch(kOrigDisplayString, reinterpret_cast<const void*>(&WallRecordDisplayString));
            oracle_test::EntryPatch mapPatch(kOrigMapOperator, reinterpret_cast<const void*>(&WallRecordOriginalMapOperator));
            reinterpret_cast<void(__fastcall*)(void*, void*, void*, void*)>(0x5DC9D0)(engine.screen, nullptr, text, sprite);
            originalLog = g_wallLog;
            std::map<std::string, std::string> tokenMap;
            for (size_t i = 0; i + 1 < g_wallTokenSlots.size(); i += 2) {
                const uint8_t* member = reinterpret_cast<const uint8_t*>(
                    static_cast<uintptr_t>(std::stoull(g_wallTokenSlots[i + 1])));
                const char* data = *reinterpret_cast<const char* const*>(member);
                std::string value;
                if (data != nullptr) {
                    int32_t length = 0;
                    std::memcpy(&length, data - 8, 4);
                    value.assign(data, length > 0 ? static_cast<size_t>(length) : 0);
                }
                tokenMap[g_wallTokenSlots[i]] = value;
            }
            for (const auto& entry : tokenMap) {
                originalTokens.push_back(entry.first + "=" + entry.second);
            }
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        new (&our.Chitin()->m_cTlkTable) CTlkTable();
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        Put<uint32_t>(reinterpret_cast<uint8_t*>(sprite),
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
        sprite->m_derivedStats.m_generalState = arm.generalState;
        sprite->m_derivedStats.m_nMaxHitPoints = 40;
        sprite->m_derivedStats.m_nLevel = static_cast<BYTE>(arm.level);
        for (int i = 0; i < 11; i++) {
            sprite->m_derivedStats.m_nClassLevels[i] = arm.classLevels[i];
        }
        sprite->m_derivedStats.m_nSTR = 12;
        sprite->m_derivedStats.m_nINT = 13;
        sprite->m_derivedStats.m_nWIS = 14;
        sprite->m_derivedStats.m_nDEX = 15;
        sprite->m_derivedStats.m_nCON = 16;
        sprite->m_derivedStats.m_nCHR = 17;
        sprite->m_derivedStats.m_nXP = static_cast<DWORD>(arm.xp);
        sprite->m_derivedStats.m_nTurnUndeadLevel = static_cast<SHORT>(arm.turnUndead);
        sprite->m_derivedStats.m_nLayOnHandsAmount = static_cast<SHORT>(arm.layOnHands);
        sprite->m_derivedStats.m_nSpecialization = arm.specialization;
        sprite->m_derivedStats.m_nResistFire = static_cast<SHORT>(arm.resistFire);
        sprite->m_derivedStats.m_nResistCold = static_cast<SHORT>(arm.resistCold);
        sprite->m_derivedStats.m_nResistElectricity = static_cast<SHORT>(arm.resistElectricity);
        sprite->m_derivedStats.m_nResistAcid = static_cast<SHORT>(arm.resistAcid);
        sprite->m_derivedStats.m_nResistMagic = static_cast<SHORT>(arm.resistMagic);
        sprite->m_derivedStats.m_nResistSlashing = static_cast<SHORT>(arm.resistSlashing);
        sprite->m_derivedStats.m_nResistCrushing = static_cast<SHORT>(arm.resistCrushing);
        sprite->m_derivedStats.m_nResistPiercing = static_cast<SHORT>(arm.resistPiercing);
        sprite->m_derivedStats.m_nResistMissile = static_cast<SHORT>(arm.resistMissile);
        sprite->m_derivedStats.m_nMagicDamageResistance = static_cast<SHORT>(arm.magicDamage);
        sprite->m_derivedStats.m_nResistPoison = static_cast<SHORT>(arm.resistPoison);
        for (int feat = 0; feat < 512; feat++) {
            if (arm.featRanks[feat] != 0) {
                sprite->m_derivedStats.m_spellStates.set(feat);
            }
        }
        sprite->m_baseStats.m_flags = arm.specialization != 0 ? 0x12 : 0;
        std::memcpy(sprite->m_baseStats.m_favoredEnemies, arm.favoredEnemies, 16);
        sprite->m_baseStats.m_specialization = arm.specialization;
        auto* typeAI = new uint8_t[0x3C]();
        typeAI[6] = arm.race;
        typeAI[7] = arm.sub;
        typeAI[8] = 5;
        typeAI[0x14] = arm.gender;
        typeAI[0x15] = arm.alignment;
        typeAI[0x18] = static_cast<uint8_t>(arm.classMask & 0xFF);
        typeAI[0x19] = static_cast<uint8_t>((arm.classMask >> 8) & 0xFF);
        g_wallTypeAI = typeAI;
        {
            const std::vector<std::string> cols = { "C0", "C1", "C2", "C3" };
            std::vector<std::string> rows;
            std::vector<std::string> cells;
            for (int r = 0; r < 30; r++) {
                rows.push_back(std::to_string(r + 1));
                cells.push_back("0");
                cells.push_back("0");
                cells.push_back("0");
                cells.push_back(std::to_string(10 + r * 5));
            }
            new (&our.Game()->m_ruleTables.m_tStrengthMod) C2DArray();
            our.Game()->m_ruleTables.m_tStrengthMod.LoadText(CString(TableText(cols, rows, cells, "0").c_str()));
        }
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        uint8_t* text = new uint8_t[0xB00]();
        Put<uint32_t>(text + kControlIdOffset, 3);
        g_wallTextDisplay = text;
        g_wallSprite = sprite;
        g_wallSpecialization = arm.specialization;
        g_wallClassMask = arm.classMask;
        std::memcpy(g_wallClassLevels, arm.classLevels, 11);
        g_wallECL = arm.ecl;
        g_wallFavoredClass = arm.favoredClass;
        g_wallFavoredSpec = arm.favoredSpec;
        g_wallMcPenalty = arm.mcPenalty;
        g_wallMonkBonus = 3;
        std::memset(g_wallFeatActive, 0, sizeof(g_wallFeatActive));
        if (std::strcmp(arm.activeFeats, "all") == 0) {
            for (int feat : { CGAMESPRITE_FEAT_ARTERIAL_STRIKE, CGAMESPRITE_FEAT_EXPERTISE,
                     CGAMESPRITE_FEAT_HAMSTRING, CGAMESPRITE_FEAT_POWER_ATTACK, CGAMESPRITE_FEAT_RAPID_SHOT }) {
                g_wallFeatActive[feat] = 1;
            }
        } else if (std::strcmp(arm.activeFeats, "expertise") == 0) {
            g_wallFeatActive[CGAMESPRITE_FEAT_EXPERTISE] = 1;
            g_wallFeatActive[CGAMESPRITE_FEAT_POWER_ATTACK] = 1;
        }
        std::memcpy(g_wallFeatRanks, arm.featRanks, sizeof(g_wallFeatRanks));
        g_wallEncMod = arm.encMod;
        g_wallHatedBonus = arm.hatedBonus;
        g_wallWholeness = arm.wholeness;
        g_wallLathander = arm.lathander;
        g_wallMaxKnownReturn = arm.maxReturn;
        g_wallMaxKnownBonus = arm.maxBonus;
        g_wallLog.clear();
        oracle_test::EntryPatch savingPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeUpdateSavingThrows)),
            reinterpret_cast<const void*>(&WallRecordUpdateSavingThrows));
        oracle_test::EntryPatch classPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeClassMixed)),
            reinterpret_cast<const void*>(&WallRecordClassMixedOurs));
        oracle_test::EntryPatch racePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeRaceMixed)),
            reinterpret_cast<const void*>(&WallRecordRaceMixedOurs));
        oracle_test::EntryPatch alignPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeAlignmentMixed)),
            reinterpret_cast<const void*>(&WallRecordAlignmentMixedOurs));
        oracle_test::EntryPatch statePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeStateDesc)),
            reinterpret_cast<const void*>(&WallRecordStateDescOurs));
        oracle_test::EntryPatch nextPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeNextLevelXP)),
            reinterpret_cast<const void*>(&WallRecordNextLevelXP));
        oracle_test::EntryPatch encPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeEncumbrance)),
            reinterpret_cast<const void*>(&WallRecordEncumbrance));
        oracle_test::EntryPatch hatedPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeHatedRaceBonus)),
            reinterpret_cast<const void*>(&WallRecordHatedRaceBonus));
        oracle_test::EntryPatch wholePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeWholeness)),
            reinterpret_cast<const void*>(&WallRecordWholeness));
        oracle_test::EntryPatch lathPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeLathander)),
            reinterpret_cast<const void*>(&WallRecordLathander));
        oracle_test::EntryPatch castPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSpellcasterClass)),
            reinterpret_cast<const void*>(&WallRecordSpellcasterClass));
        oracle_test::EntryPatch specPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetSpecialization)),
            reinterpret_cast<const void*>(&WallRecordGetSpecialization));
        oracle_test::EntryPatch maskPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeHasClassMask)),
            reinterpret_cast<const void*>(&WallRecordHasClassMask));
        oracle_test::EntryPatch levelPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeHasClassLevel)),
            reinterpret_cast<const void*>(&WallRecordHasClassLevel));
        oracle_test::EntryPatch getLevelPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetClassLevel)),
            reinterpret_cast<const void*>(&WallRecordGetClassLevel));
        oracle_test::EntryPatch eclPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeEffectiveLevel)),
            reinterpret_cast<const void*>(&WallRecordEffectiveLevel));
        oracle_test::EntryPatch favoredPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeRacialFavoredClass)),
            reinterpret_cast<const void*>(&WallRecordRacialFavoredClass));
        oracle_test::EntryPatch mcPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeMulticlassPenalty)),
            reinterpret_cast<const void*>(&WallRecordMulticlassPenalty));
        oracle_test::EntryPatch activePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeFeatActive)),
            reinterpret_cast<const void*>(&WallRecordFeatActive));
        oracle_test::EntryPatch ranksPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeFeatRanks)),
            reinterpret_cast<const void*>(&WallRecordFeatRanks));
        oracle_test::EntryPatch monkPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeMonkBonus)),
            reinterpret_cast<const void*>(&WallRecordMonkBonus));
        oracle_test::EntryPatch maxPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeMaxKnownSpells)),
            reinterpret_cast<const void*>(&WallRecordMaxKnownSpells));
        oracle_test::EntryPatch labelPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateLabel)),
            reinterpret_cast<const void*>(&WallRecordUpdateLabelOurs));
        oracle_test::EntryPatch textPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallUpdateText)),
            reinterpret_cast<const void*>(&WallRecordUpdateTextOurs));
        oracle_test::EntryPatch noTrimPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeUpdateTextNoTrim)),
            reinterpret_cast<const void*>(&WallRecordUpdateTextNoTrimOurs));
        oracle_test::EntryPatch colorPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeUpdateTextForceColor)),
            reinterpret_cast<const void*>(&WallRecordUpdateTextForceColorOurs));
        oracle_test::EntryPatch fetchPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeFetchString)),
            reinterpret_cast<const void*>(&WallRecordFetchStringOurs));
        oracle_test::EntryPatch displayPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDisplayString)),
            reinterpret_cast<const void*>(&WallRecordDisplayString));
        our.Screen()->UpdateGeneralInformation(reinterpret_cast<CUIControlTextDisplay*>(text), sprite);
        const std::vector<std::string> oursLog = g_wallLog;
        std::vector<std::string> oursTokens;
        {
            std::map<std::string, std::string> tokenMap;
            for (POSITION pos = our.Chitin()->m_cTlkTable.m_mapTokens.GetStartPosition(); pos != NULL;) {
                CString key;
                CString value;
                our.Chitin()->m_cTlkTable.m_mapTokens.GetNextAssoc(pos, key, value);
                tokenMap[static_cast<const char*>(key)] = static_cast<const char*>(value);
            }
            for (const auto& entry : tokenMap) {
                oursTokens.push_back(entry.first + "=" + entry.second);
            }
        }
        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int32_t>(originalTokens.size()), static_cast<int32_t>(oursTokens.size()));
        const size_t common = originalTokens.size() < oursTokens.size() ? originalTokens.size() : oursTokens.size();
        for (size_t i = 0; i < common; i++) {
            oracle::Compare(ctx, originalTokens[i], oursTokens[i]);
        }
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

// --- 0x5E2210 OnDoneButtonClick and 0x5E3B80 OnCancelButtonClick ------------

int32_t g_wallSummonPreviousResult;
int32_t g_wallIsDoneResult;
int32_t g_wallUnexportable;
int32_t g_wallExtraFeats;
int32_t g_wallExtraSkillPoints;
int32_t g_wallCharSlot = 2;
int32_t g_wallFixedPortrait = 3;
std::string g_wallEditText;
CResRef g_b2ResRef("X");

int32_t __fastcall WallRecordSummonPrevious(void* self, void* edx, uint32_t id, void* sprite)
{
    (void)edx;
    WallAdd(std::string("summonPrev self=") + (self == g_wallScreen ? "1" : "0") + " popup=" + Num(id)
        + " sprite=" + (sprite == g_wallSprite ? "1" : "0"));
    return g_wallSummonPreviousResult;
}

__declspec(noinline) int32_t B2ProbeSummonPrevious(CScreenCharacter* self, DWORD id, CGameSprite* sprite)
{
    const int32_t result = self->SummonPreviousPopup(id, sprite) ? 1 : 0;
    g_wallProbeSink = 200;
    return result;
}

void __fastcall WallRecordLevelUpStart(void* self, void* edx, void* sprite)
{
    (void)self;
    (void)edx;
    WallAdd(std::string("levelUpStart sprite=") + (sprite == g_wallSprite ? "1" : "0"));
}

__declspec(noinline) void B2ProbeLevelUpStart(CScreenCharacter* self, CGameSprite* sprite)
{
    self->LevelUpStartAbilities(sprite);
    g_wallProbeSink = 201;
}

int32_t __fastcall WallRecordIsDone(void* self, void* edx, void* sprite)
{
    (void)self;
    (void)edx;
    WallAdd(std::string("isDoneClickable sprite=") + (sprite == g_wallSprite ? "1" : "0"));
    return g_wallIsDoneResult;
}

__declspec(noinline) int32_t B2ProbeIsDone(CScreenCharacter* self, CGameSprite* sprite)
{
    const int32_t result = self->IsDoneButtonClickable(sprite) ? 1 : 0;
    g_wallProbeSink = 202;
    return result;
}

void __fastcall WallRecordOnErrorClick(void* self, void* edx, int button)
{
    (void)self;
    (void)edx;
    WallAdd("onErrorButton " + Num(button));
}

__declspec(noinline) void B2ProbeOnErrorClick(CScreenCharacter* self, INT button)
{
    self->OnErrorButtonClick(button);
    g_wallProbeSink = 203;
}

void __fastcall WallRecordScriptRead(void* self, void* edx, uint32_t lo, uint32_t hi, int playerScript)
{
    (void)self;
    (void)edx;
    uint8_t bytes[8];
    std::memcpy(bytes, &lo, 4);
    std::memcpy(bytes + 4, &hi, 4);
    std::string res;
    for (int i = 0; i < 8 && bytes[i] != 0; i++) {
        res.push_back(static_cast<char>(bytes[i]));
    }
    WallAdd("scriptRead res=" + res + " player=" + Num(playerScript));
}

__declspec(noinline) void B2ProbeScriptRead(CAIScript* self, CResRef ref, BOOL playerScript)
{
    self->Read(ref, playerScript);
    g_wallProbeSink = 204;
}

int32_t __fastcall WallRecordHaveUnexportable(void* self, void* edx)
{
    (void)edx;
    WallAdd(std::string("haveUnexportable self=") + (self == g_wallSprite ? "1" : "0"));
    return g_wallUnexportable;
}

__declspec(noinline) int32_t B2ProbeHaveUnexportable(CGameSprite* self)
{
    const int32_t result = self->HaveUnexportableItems() ? 1 : 0;
    g_wallProbeSink = 205;
    return result;
}

int32_t __fastcall WallRecordExtraFeats(void* self, void* edx, int classArg)
{
    (void)self;
    (void)edx;
    WallAdd("extraFeats class=" + Num(classArg & 0xFF));
    return g_wallExtraFeats;
}

__declspec(noinline) int32_t B2ProbeExtraFeats(CGameSprite* self, BYTE nClass)
{
    const int32_t result = self->GetExtraFeats(nClass);
    g_wallProbeSink = 206;
    return result;
}

int32_t __fastcall WallRecordExtraSkillPoints(void* self, void* edx, int classArg)
{
    (void)self;
    (void)edx;
    WallAdd("extraSkillPoints class=" + Num(classArg & 0xFF));
    return g_wallExtraSkillPoints;
}

__declspec(noinline) int32_t B2ProbeExtraSkillPoints(CGameSprite* self, BYTE nClass)
{
    const int32_t result = self->GetExtraSkillPoints(nClass);
    g_wallProbeSink = 207;
    return result;
}

void __fastcall WallRecordBroadcastSlot(void* self, void* edx, int all, int slot, int progress)
{
    (void)self;
    (void)edx;
    WallAdd("broadcastSlot all=" + Num(all) + " slot=" + Num(slot) + " progress=" + Num(progress));
}

__declspec(noinline) void B2ProbeBroadcastSlot(CBaldurMessage* self, BOOLEAN all, INT slot, BOOLEAN progress)
{
    self->BroadcastUpdateCharacterSlot(all, slot, progress);
    g_wallProbeSink = 208;
}

int32_t __fastcall WallRecordCharacterSlotFromId(void* self, void* edx, int32_t id)
{
    (void)self;
    (void)edx;
    WallAdd("slotFromId id=" + Num(id));
    return g_wallCharSlot;
}

__declspec(noinline) int32_t B2ProbeCharacterSlotFromId(CInfGame* self, LONG id)
{
    const int32_t result = self->GetCharacterSlotFromId(id);
    g_wallProbeSink = 209;
    return result;
}

int32_t __fastcall WallRecordFixedPortrait(void* self, void* edx, int32_t id)
{
    (void)self;
    (void)edx;
    WallAdd("fixedPortrait id=" + Num(id));
    return g_wallFixedPortrait;
}

__declspec(noinline) int32_t B2ProbeFixedPortrait(CInfGame* self, LONG id)
{
    const int32_t result = self->GetFixedOrderCharacterPortraitNum(id);
    g_wallProbeSink = 210;
    return result;
}

void __fastcall WallRecordSetSkillValue(void* self, void* edx, int skill, int value)
{
    (void)edx;
    WallAdd(std::string("setSkillValue self=") + (self == g_wallSprite ? "1" : "0") + " skill=" + Num(skill)
        + " value=" + Num(value));
}

__declspec(noinline) void B2ProbeSetSkillValue(CGameSprite* self, UINT skill, INT value)
{
    self->SetSkillValue(skill, value);
    g_wallProbeSink = 211;
}

void __fastcall WallRecordSetFeatValue(void* self, void* edx, int feat, int value)
{
    (void)edx;
    WallAdd(std::string("setFeatValue self=") + (self == g_wallSprite ? "1" : "0") + " feat=" + Num(feat)
        + " value=" + Num(value));
}

__declspec(noinline) void B2ProbeSetFeatValue(CGameSprite* self, UINT feat, INT value)
{
    self->SetFeatValue(feat, value);
    g_wallProbeSink = 212;
}

uint32_t __fastcall WallRecordGetFeatId(void* self, void* edx, uint32_t index)
{
    (void)self;
    (void)edx;
    WallAdd("getFeatId index=" + Num(index));
    return index * 2 + 1;
}

__declspec(noinline) uint32_t B2ProbeGetFeatId(CRuleTables* self, DWORD index)
{
    const uint32_t result = self->GetFeatId(index);
    g_wallProbeSink = 213;
    return result;
}

void __fastcall WallRecordManagerInvalidate(void* self, void* edx, const void* rect)
{
    (void)self;
    (void)edx;
    WallAdd("managerInvalidate rect=" + std::string(rect == nullptr ? "null" : "nonNull"));
}

__declspec(noinline) void B2ProbeManagerInvalidate(CUIManager* self, const CRect* rect)
{
    self->InvalidateRect(rect);
    g_wallProbeSink = 214;
}

void* __fastcall B2OursGetText(void*, void*, void* sret)
{
    new (sret) CString(g_wallEditText.c_str());
    return sret;
}

void* __fastcall B2OriginalGetText(void*, void*, void* sret)
{
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(sret, nullptr, g_wallEditText.c_str());
    return sret;
}

constexpr uintptr_t kOrigSummonPrevious = 0x5E1B20;
constexpr uintptr_t kOrigLevelUpStart = 0x5D8EA0;
constexpr uintptr_t kOrigIsDone = 0x5E1F50;
constexpr uintptr_t kOrigOnErrorClick = 0x5E7FF0;
constexpr uintptr_t kOrigScriptRead = 0x40F160;
constexpr uintptr_t kOrigHaveUnexportable = 0x723350;
constexpr uintptr_t kOrigExtraFeats = 0x763CB0;
constexpr uintptr_t kOrigExtraSkillPoints = 0x763DA0;
constexpr uintptr_t kOrigBroadcastSlot = 0x42DCF0;
constexpr uintptr_t kOrigCharacterSlotFromId = 0x5BD690;
constexpr uintptr_t kOrigFixedPortrait = 0x5AF510;
constexpr uintptr_t kOrigSetSkillValue = 0x764270;
constexpr uintptr_t kOrigSetFeatValue = 0x762890;
constexpr uintptr_t kOrigGetFeatId = 0x545B70;
constexpr uintptr_t kOrigManagerInvalidate = 0x4D45E0;

struct DoneArm {
    DWORD popup = 4;
    int isDone = 1;
    const char* editText = "";
    int unexportable = 0;
    DWORD allowPopup = 0;
    BYTE nClass = 5;
    DWORD baseSpec = 0x400;
    DWORD screen77C = 0x101;
    DWORD screenSpec = 0x202;
    BYTE spriteLevel = 5;
    BYTE tempLevel = 3;
    BYTE baseSkillPoints = 7;
    int extraFeats = 2;
    int extraSkills = 3;
    int scriptIndex = 1;
    int portraitSmallIndex = 0;
    int portraitLargeIndex = 2;
    const char* scriptRes = "MYSCRIPT";
};

void WallOnDoneButtonClickCase(CaseContext& ctx)
{
    std::vector<DoneArm> arms;
    for (DWORD id : { 9u, 10u, 50u }) {
        DoneArm a;
        a.popup = id;
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 4;
        a.isDone = 0;
        arms.push_back(a);
    }
    for (DWORD id : { 4u, 53u, 12u, 57u, 18u, 52u }) {
        DoneArm a;
        a.popup = id;
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 6;
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 7;
        a.nClass = 5;
        a.spriteLevel = 6;
        a.tempLevel = 3;
        a.baseSkillPoints = 7;
        a.extraFeats = 2;
        a.extraSkills = 3;
        arms.push_back(a);
    }
    for (int allow : { 0, 8 }) {
        DoneArm a;
        a.popup = 8;
        a.allowPopup = static_cast<DWORD>(allow);
        arms.push_back(a);
    }
    for (int allow : { 0, 16 }) {
        DoneArm a;
        a.popup = 16;
        a.allowPopup = static_cast<DWORD>(allow);
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 11;
        a.scriptIndex = 1;
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 13;
        a.editText = "TAKEN";
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 13;
        a.editText = " a/b:c ";
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 13;
        a.editText = "NEWNAME";
        a.unexportable = 1;
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 17;
        a.scriptRes = "MYSCRIPT";
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 19;
        a.portraitSmallIndex = 0;
        a.portraitLargeIndex = 2;
        arms.push_back(a);
    }
    {
        DoneArm a;
        a.popup = 54;
        a.nClass = 5;
        a.spriteLevel = 5;
        a.tempLevel = 4;
        a.baseSkillPoints = 4;
        a.extraFeats = 1;
        a.extraSkills = 2;
        arms.push_back(a);
    }
    const BYTE classes[] = { CAIOBJECTTYPE_C_BARD, CAIOBJECTTYPE_C_SORCERER, CAIOBJECTTYPE_C_BARBARIAN,
        CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_DRUID, CAIOBJECTTYPE_C_FIGHTER, CAIOBJECTTYPE_C_MONK,
        CAIOBJECTTYPE_C_PALADIN, CAIOBJECTTYPE_C_RANGER, CAIOBJECTTYPE_C_ROGUE, CAIOBJECTTYPE_C_WIZARD };
    for (DWORD popup : { 55u, 56u }) {
        for (BYTE nClass : classes) {
            DoneArm a;
            a.popup = popup;
            a.nClass = nClass;
            arms.push_back(a);
        }
    }

    for (const DoneArm& arm : arms) {
        ctx.SetInputs("popup " + Num(arm.popup) + ", class " + Num(arm.nClass) + ", done " + Num(arm.isDone)
            + (arm.popup == 13 ? std::string(", edit \"") + arm.editText + "\"" : ""));
        std::vector<std::string> originalLog;
        struct Snapshot {
            BYTE baseSpec[8] = {};
            DWORD screen77C = 0;
            DWORD screenSpec = 0;
            int32_t levelUpFeats = 0;
            int32_t levelUpSkillPoints = 0;
            int32_t field1840 = 0;
            int32_t errorState = 0;
            DWORD errorText = 0;
            int32_t errorButtons[2] = {};
            std::string errorName;
            BYTE tempSmall[8] = {};
            BYTE tempLarge[8] = {};
            BYTE baseSmall[8] = {};
            BYTE baseLarge[8] = {};
            BYTE secondarySounds[8] = {};
            BYTE soundSetName[32] = {};
            bool scriptsNull = false;
            bool portraitsNull = false;
            int32_t spriteLevel = 0;
            BYTE spriteClassLevel = 0;
            BYTE spellLevel = 0;
            int32_t aiRace = 0;
            int32_t aiMask = 0;
            int32_t baseSpecWord = 0;
        };
        Snapshot original;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            InitVtables();
            g_oursVtable[27] = reinterpret_cast<void*>(&B2OursGetText);
            g_originalVtable[27] = reinterpret_cast<void*>(&B2OriginalGetText);
            g_wallEditText = arm.editText;
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            Put<uint32_t>(sprite, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
            Put<int32_t>(sprite + 0x5C, 42);
            uint8_t* base = sprite + kSpriteBaseStats;
            for (int i = 0; i < 0x37C; i++) {
                base[i] = static_cast<uint8_t>((i * 5 + 1) & 0xFF);
            }
            Put<uint32_t>(base + 0x08, 0x800);
            Put<uint32_t>(base + 0x268, arm.baseSpec);
            Put<uint8_t>(base + 0x2FF, arm.baseSkillPoints);
            Put<uint8_t>(sprite + 0x3E36 + 6, 3);
            Put<uint8_t>(sprite + 0x3E36 + 7, 4);
            Put<uint8_t>(sprite + 0x3E36 + 8, arm.nClass);
            Put<uint8_t>(sprite + 0x3E36 + 0x14, 1);
            Put<uint8_t>(sprite + 0x3E36 + 0x15, 0x11);
            Put<int32_t>(sprite + 0x3E36 + 0x18, 0);
            uint8_t* derived = sprite + kSpriteDerivedStatsOffset;
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(derived, nullptr);
            Put<uint8_t>(derived + 0x46, arm.spriteLevel);
            Put<uint8_t>(derived + 0x47 + (arm.nClass >= 1 && arm.nClass <= 11 ? arm.nClass - 1 : 0), 2);
            Put<uint16_t>(derived + 4, 40);
            Put<uint32_t>(derived + 0, 0);
            Put<uint64_t>(sprite + 0x7252, 0);
            std::memset(sprite + 0x725A, 0, 32);
            uint8_t* tempDerived = OriginalBlock(0xE58);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(tempDerived, nullptr);
            Put<uint8_t>(tempDerived + 0x46, arm.tempLevel);
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<uint32_t>(engine.screen + 0x66, 0x848218u);
            InitializeOriginalCriticalSection(engine.screen + 0x6E);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            Put<uint8_t>(engine.screen + kClassOffset, arm.nClass);
            Put<uint32_t>(engine.screen + 0x77C, arm.screen77C);
            Put<uint32_t>(engine.screen + 0x846, arm.screenSpec);
            Put<int32_t>(engine.screen + kScriptIndexOffset, arm.scriptIndex);
            Put<int32_t>(engine.screen + 0x806, arm.portraitLargeIndex);
            Put<int32_t>(engine.screen + 0x80A, arm.portraitSmallIndex);
            Put<int32_t>(engine.screen + 0x812, 0);
            Put<uint32_t>(engine.screen + 0x85E, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempDerived)));
            Put<int32_t>(engine.screen + 0x866, 0x1234);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(engine.screen + 0x176E, nullptr, "");
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(engine.screen + 0x856, nullptr, "SOUNDSET ");
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(engine.screen + 0x832, nullptr, arm.scriptRes);
            std::memcpy(engine.screen + 0x81B, "SMALL001", 8);
            std::memcpy(engine.screen + 0x823, "LARGE001", 8);
            std::memset(engine.screen + 0x836, 0, 8);
            std::memset(engine.screen + 0x83E, 0, 8);
            std::memcpy(engine.screen + 0x84E, "SNDSET01", 8);
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 42);
            uint8_t* panel = nullptr;
            if (arm.popup == 13) {
                uint8_t* edit = OriginalBlock(0x80);
                *reinterpret_cast<void***>(edit) = g_originalVtable;
                Put<uint32_t>(edit + kControlIdOffset, 6);
                std::vector<uint8_t*> controls = { edit };
                panel = WallMakePanel(13, controls);
            } else {
                panel = MakePanelBlock(arm.popup);
            }
            WallSetOriginalPopup(engine.screen, panel);
            if (arm.popup == 11) {
                Put<uint32_t>(engine.screen + 0x7BE,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallMakeOriginalStringList({ "STD_A", "STD_B" }))));
            }
            if (arm.popup == 13) {
                Put<uint32_t>(engine.screen + 0x7E2,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallMakeOriginalStringList({ "TAKEN", "a_b_c" }))));
            }
            if (arm.popup == 19) {
                Put<uint32_t>(engine.screen + 0x80E,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallMakeOriginalStringList({ "SMALL001", "SMALL002", "LARGE001" }))));
            }
            g_wallSprite = sprite;
            g_wallScreenTypeAI = engine.screen + 0x12C;
            g_wallIsDoneResult = arm.isDone;
            g_wallAllowPopup = arm.allowPopup;
            g_wallUnexportable = arm.unexportable;
            g_wallExtraFeats = arm.extraFeats;
            g_wallExtraSkillPoints = arm.extraSkills;
            g_wallCharSlot = 2;
            g_wallLog.clear();
            oracle_test::EntryPatch isDonePatch(kOrigIsDone, reinterpret_cast<const void*>(&WallRecordIsDone));
            oracle_test::EntryPatch dismissPatch(kOrigDismissPopup, reinterpret_cast<const void*>(&WallRecordDismissPopupOriginal));
            oracle_test::EntryPatch checkPatch(kOrigCheckSummonPopup, reinterpret_cast<const void*>(&WallRecordCheckSummonPopup));
            oracle_test::EntryPatch summonPatch(kOrigSummonPopup, reinterpret_cast<const void*>(&WallRecordSummonPopup));
            oracle_test::EntryPatch nextPatch(kOrigSummonNext, reinterpret_cast<const void*>(&WallRecordSummonNext));
            oracle_test::EntryPatch scriptReadPatch(kOrigScriptRead, reinterpret_cast<const void*>(&WallRecordScriptRead));
            oracle_test::EntryPatch unexportablePatch(kOrigHaveUnexportable, reinterpret_cast<const void*>(&WallRecordHaveUnexportable));
            oracle_test::EntryPatch extraFeatsPatch(kOrigExtraFeats, reinterpret_cast<const void*>(&WallRecordExtraFeats));
            oracle_test::EntryPatch extraSkillsPatch(kOrigExtraSkillPoints, reinterpret_cast<const void*>(&WallRecordExtraSkillPoints));
            oracle_test::EntryPatch broadcastPatch(kOrigBroadcastSlot, reinterpret_cast<const void*>(&WallRecordBroadcastSlot));
            oracle_test::EntryPatch slotPatch(kOrigCharacterSlotFromId, reinterpret_cast<const void*>(&WallRecordCharacterSlotFromId));
            oracle_test::EntryPatch levelStartPatch(kOrigLevelUpStart, reinterpret_cast<const void*>(&WallRecordLevelUpStart));
            oracle_test::EntryPatch aiPatch(kOrigAITypeSet, reinterpret_cast<const void*>(&WallRecordAITypeSet));
            oracle_test::EntryPatch errorPatch(kOrigOnErrorClick, reinterpret_cast<const void*>(&WallRecordOnErrorClick));
            oracle_test::EntryPatch invalidatePatch(kOrigManagerInvalidate, reinterpret_cast<const void*>(&WallRecordManagerInvalidate));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x5E2210)(engine.screen, nullptr);
            originalLog = g_wallLog;
            std::memcpy(original.baseSpec, base + 0x268, 4);
            std::memcpy(&original.screen77C, engine.screen + 0x77C, 4);
            std::memcpy(&original.screenSpec, engine.screen + 0x846, 4);
            std::memcpy(&original.levelUpFeats, engine.screen + 0x64C, 4);
            std::memcpy(&original.levelUpSkillPoints, engine.screen + 0x2BC, 4);
            std::memcpy(&original.field1840, engine.screen + 0x1840, 4);
            std::memcpy(&original.errorState, engine.screen + 0x7C6, 4);
            std::memcpy(&original.errorText, engine.screen + 0x7CA, 4);
            std::memcpy(original.errorButtons, engine.screen + 0x7D2, 8);
            original.errorName = WallReadCString(engine.screen + 0x176E);
            std::memcpy(original.tempSmall, engine.screen + 0x836, 8);
            std::memcpy(original.tempLarge, engine.screen + 0x83E, 8);
            std::memcpy(original.baseSmall, base + 0x2C, 8);
            std::memcpy(original.baseLarge, base + 0x34, 8);
            std::memcpy(original.secondarySounds, sprite + 0x7252, 8);
            std::memcpy(original.soundSetName, sprite + 0x725A, 32);
            uint8_t* scriptsPtr = nullptr;
            uint8_t* portraitsPtr = nullptr;
            std::memcpy(&scriptsPtr, engine.screen + 0x7BE, 4);
            std::memcpy(&portraitsPtr, engine.screen + 0x80E, 4);
            original.scriptsNull = scriptsPtr == nullptr;
            original.portraitsNull = portraitsPtr == nullptr;
            original.spriteLevel = derived[0x46];
            original.spriteClassLevel = derived[0x47 + (arm.nClass >= 1 && arm.nClass <= 11 ? arm.nClass - 1 : 0)];
            original.spellLevel = engine.screen[kSpellLevelOffset];
            original.aiRace = engine.screen[0x12C + 6];
            std::memcpy(&original.aiMask, engine.screen + 0x12C + 0x18, 4);
            std::memcpy(&original.baseSpecWord, base + 0x268, 4);
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        InitVtables();
        g_oursVtable[27] = reinterpret_cast<void*>(&B2OursGetText);
        g_originalVtable[27] = reinterpret_cast<void*>(&B2OriginalGetText);
        g_wallEditText = arm.editText;
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        Put<uint32_t>(reinterpret_cast<uint8_t*>(sprite),
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
        sprite->m_id = 42;
        uint8_t* base = reinterpret_cast<uint8_t*>(&sprite->m_baseStats);
        for (int i = 0; i < 0x37C; i++) {
            base[i] = static_cast<uint8_t>((i * 5 + 1) & 0xFF);
        }
        sprite->m_baseStats.m_flags = 0x800;
        sprite->m_baseStats.m_specialization = arm.baseSpec;
        sprite->m_baseStats.field_2FF = arm.baseSkillPoints;
        sprite->m_startTypeAI.m_nRace = 3;
        sprite->m_startTypeAI.m_nSubRace = 4;
        sprite->m_startTypeAI.m_nClass = arm.nClass;
        sprite->m_startTypeAI.m_nGender = 1;
        sprite->m_startTypeAI.m_nAlignment = 0x11;
        sprite->m_startTypeAI.m_nClassMask = 0;
        new (&sprite->m_derivedStats) CDerivedStats();
        sprite->m_derivedStats.m_nLevel = arm.spriteLevel;
        if (arm.nClass >= 1 && arm.nClass <= 11) {
            sprite->m_derivedStats.m_nClassLevels[arm.nClass - 1] = 2;
        }
        sprite->m_derivedStats.m_nMaxHitPoints = 40;
        sprite->m_derivedStats.m_generalState = 0;
        std::memset(&sprite->m_secondarySounds, 0, 8);
        std::memset(sprite->field_725A, 0, 32);
        auto* tempDerived = reinterpret_cast<CDerivedStats*>(new uint8_t[sizeof(CDerivedStats)]());
        new (tempDerived) CDerivedStats();
        tempDerived->m_nLevel = arm.tempLevel;
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        new (&our.Screen()->m_cUIManager.field_36) CCriticalSection();
        our.Screen()->m_nSelectedCharacter = 0;
        our.Screen()->m_nClass = arm.nClass;
        our.Screen()->field_77C = arm.screen77C;
        our.Screen()->m_nSpecialization = arm.screenSpec;
        our.Screen()->m_nScriptIndex = arm.scriptIndex;
        our.Screen()->m_nPortraitLargeIndex = arm.portraitLargeIndex;
        our.Screen()->m_nPortraitSmallIndex = arm.portraitSmallIndex;
        our.Screen()->m_nCustomSoundSetIndex = 0;
        our.Screen()->m_pTempDerivedStats = tempDerived;
        our.Screen()->field_866 = 0x1234;
        new (&our.Screen()->field_176E) CString();
        new (&our.Screen()->field_856) CString("SOUNDSET ");
        new (&our.Screen()->field_832) CString(arm.scriptRes);
        std::memcpy(&our.Screen()->m_cResPortraitSmall, "SMALL001", 8);
        std::memcpy(&our.Screen()->m_cResPortraitLarge, "LARGE001", 8);
        std::memset(&our.Screen()->m_cResPortraitSmallTemp, 0, 8);
        std::memset(&our.Screen()->m_cResPortraitLargeTemp, 0, 8);
        std::memcpy(&our.Screen()->m_cResSoundSet, "SNDSET01", 8);
        WallInitOursArray(our.Game(), sprite, 42);
        uint8_t* panel = nullptr;
        if (arm.popup == 13) {
            uint8_t* edit = new uint8_t[0x80]();
            *reinterpret_cast<void***>(edit) = g_oursVtable;
            Put<uint32_t>(edit + kControlIdOffset, 6);
            std::vector<uint8_t*> controls = { edit };
            panel = WallMakePanel(13, controls);
        } else {
            panel = MakePanelBlock(arm.popup);
        }
        our.Screen()->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panel));
        if (arm.popup == 11) {
            auto* list = new CStringList();
            list->AddTail("STD_A");
            list->AddTail("STD_B");
            our.Screen()->m_pScripts = list;
        }
        if (arm.popup == 13) {
            auto* list = new CStringList();
            list->AddTail("TAKEN");
            list->AddTail("a_b_c");
            our.Screen()->m_pCharacters = list;
        }
        if (arm.popup == 19) {
            auto* list = new CStringList();
            list->AddTail("SMALL001");
            list->AddTail("SMALL002");
            list->AddTail("LARGE001");
            our.Screen()->m_pPortraits = list;
        }
        g_wallSprite = sprite;
        g_wallScreenTypeAI = &our.Screen()->m_typeAI;
        g_wallIsDoneResult = arm.isDone;
        g_wallAllowPopup = arm.allowPopup;
        g_wallUnexportable = arm.unexportable;
        g_wallExtraFeats = arm.extraFeats;
        g_wallExtraSkillPoints = arm.extraSkills;
        g_wallCharSlot = 2;
        g_wallLog.clear();
        oracle_test::EntryPatch isDonePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeIsDone)),
            reinterpret_cast<const void*>(&WallRecordIsDone));
        oracle_test::EntryPatch dismissPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDismissPopup)),
            reinterpret_cast<const void*>(&WallRecordDismissPopupOurs));
        oracle_test::EntryPatch checkPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCheckSummonPopup)),
            reinterpret_cast<const void*>(&WallRecordCheckSummonPopup));
        oracle_test::EntryPatch summonPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSummonPopup)),
            reinterpret_cast<const void*>(&WallRecordSummonPopup));
        oracle_test::EntryPatch nextPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSummonNext)),
            reinterpret_cast<const void*>(&WallRecordSummonNext));
        oracle_test::EntryPatch scriptReadPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeScriptRead)),
            reinterpret_cast<const void*>(&WallRecordScriptRead));
        oracle_test::EntryPatch unexportablePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeHaveUnexportable)),
            reinterpret_cast<const void*>(&WallRecordHaveUnexportable));
        oracle_test::EntryPatch extraFeatsPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeExtraFeats)),
            reinterpret_cast<const void*>(&WallRecordExtraFeats));
        oracle_test::EntryPatch extraSkillsPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeExtraSkillPoints)),
            reinterpret_cast<const void*>(&WallRecordExtraSkillPoints));
        oracle_test::EntryPatch broadcastPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeBroadcastSlot)),
            reinterpret_cast<const void*>(&WallRecordBroadcastSlot));
        oracle_test::EntryPatch slotPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeCharacterSlotFromId)),
            reinterpret_cast<const void*>(&WallRecordCharacterSlotFromId));
        oracle_test::EntryPatch levelStartPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeLevelUpStart)),
            reinterpret_cast<const void*>(&WallRecordLevelUpStart));
        oracle_test::EntryPatch aiPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeAITypeSet)),
            reinterpret_cast<const void*>(&WallRecordAITypeSet));
        oracle_test::EntryPatch errorPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeOnErrorClick)),
            reinterpret_cast<const void*>(&WallRecordOnErrorClick));
        oracle_test::EntryPatch invalidatePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeManagerInvalidate)),
            reinterpret_cast<const void*>(&WallRecordManagerInvalidate));
        our.Screen()->OnDoneButtonClick();
        const std::vector<std::string> oursLog = g_wallLog;
        Snapshot ours;
        std::memcpy(ours.baseSpec, base + 0x268, 4);
        ours.screen77C = our.Screen()->field_77C;
        ours.screenSpec = our.Screen()->m_nSpecialization;
        ours.levelUpFeats = our.Screen()->m_nLevelUpFeats;
        ours.levelUpSkillPoints = our.Screen()->m_nLevelUpSkillPoints;
        ours.field1840 = our.Screen()->field_1840;
        ours.errorState = our.Screen()->m_nErrorState;
        ours.errorText = our.Screen()->m_dwErrorTextId;
        std::memcpy(ours.errorButtons, our.Screen()->m_strErrorButtonText, 8);
        ours.errorName = std::string(static_cast<const char*>(our.Screen()->field_176E));
        std::memcpy(ours.tempSmall, &our.Screen()->m_cResPortraitSmallTemp, 8);
        std::memcpy(ours.tempLarge, &our.Screen()->m_cResPortraitLargeTemp, 8);
        std::memcpy(ours.baseSmall, base + 0x2C, 8);
        std::memcpy(ours.baseLarge, base + 0x34, 8);
        std::memcpy(ours.secondarySounds, &sprite->m_secondarySounds, 8);
        std::memcpy(ours.soundSetName, sprite->field_725A, 32);
        ours.scriptsNull = our.Screen()->m_pScripts == nullptr;
        ours.portraitsNull = our.Screen()->m_pPortraits == nullptr;
        ours.spriteLevel = sprite->m_derivedStats.m_nLevel;
        ours.spriteClassLevel = (arm.nClass >= 1 && arm.nClass <= 11)
            ? sprite->m_derivedStats.m_nClassLevels[arm.nClass - 1]
            : 0;
        ours.spellLevel = our.Screen()->m_nSpellLevel;
        ours.aiRace = our.Screen()->m_typeAI.m_nRace;
        ours.aiMask = our.Screen()->m_typeAI.m_nClassMask;
        std::memcpy(&ours.baseSpecWord, base + 0x268, 4);
        ctx.CountInputs(1);
        for (int i = 0; i < 8; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.baseSpec[i]), static_cast<int32_t>(ours.baseSpec[i]));
        }
        oracle::Compare(ctx, original.screen77C, ours.screen77C);
        oracle::Compare(ctx, original.screenSpec, ours.screenSpec);
        oracle::Compare(ctx, original.levelUpFeats, ours.levelUpFeats);
        oracle::Compare(ctx, original.levelUpSkillPoints, ours.levelUpSkillPoints);
        oracle::Compare(ctx, original.field1840, ours.field1840);
        oracle::Compare(ctx, original.errorState, ours.errorState);
        oracle::Compare(ctx, original.errorText, ours.errorText);
        oracle::Compare(ctx, original.errorButtons[0], ours.errorButtons[0]);
        oracle::Compare(ctx, original.errorButtons[1], ours.errorButtons[1]);
        oracle::Compare(ctx, original.errorName, ours.errorName);
        for (int i = 0; i < 8; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.tempSmall[i]), static_cast<int32_t>(ours.tempSmall[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.tempLarge[i]), static_cast<int32_t>(ours.tempLarge[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.baseSmall[i]), static_cast<int32_t>(ours.baseSmall[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.baseLarge[i]), static_cast<int32_t>(ours.baseLarge[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.secondarySounds[i]),
                static_cast<int32_t>(ours.secondarySounds[i]));
        }
        for (int i = 0; i < 32; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.soundSetName[i]),
                static_cast<int32_t>(ours.soundSetName[i]));
        }
        oracle::Compare(ctx, original.scriptsNull, ours.scriptsNull);
        oracle::Compare(ctx, original.portraitsNull, ours.portraitsNull);
        oracle::Compare(ctx, static_cast<int32_t>(original.spriteLevel), static_cast<int32_t>(ours.spriteLevel));
        oracle::Compare(ctx, static_cast<int32_t>(original.spriteClassLevel), static_cast<int32_t>(ours.spriteClassLevel));
        oracle::Compare(ctx, static_cast<int32_t>(original.spellLevel), static_cast<int32_t>(ours.spellLevel));
        oracle::Compare(ctx, original.aiRace, ours.aiRace);
        oracle::Compare(ctx, original.aiMask, ours.aiMask);
        oracle::Compare(ctx, original.baseSpecWord, ours.baseSpecWord);
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

void WallOnCancelButtonClickCase(CaseContext& ctx)
{
    struct CancelArm {
        DWORD popup;
        BYTE nClass = 5;
        BYTE baseSkillPoints = 0;
        BYTE abilities[6] = { 10, 11, 12, 13, 14, 15 };
        int tempAbilities[6] = { 16, 17, 18, 19, 20, 21 };
        BYTE tempFavored[8] = { 1, 2, 3, 4, 5, 6, 7, 8 };
        int deadState = 0;
        int beforeClassLevel = 2;
        int extraFeats = 23;
        int extraSkills = 29;
        BYTE storedSkills[16] = {};
        int32_t storedFeats[75] = {};
    };
    std::vector<CancelArm> arms;
    for (DWORD id : { 4u, 9u, 10u, 12u, 50u, 51u, 52u, 53u, 57u, 11u, 13u, 19u, 20u }) {
        CancelArm a;
        a.popup = id;
        arms.push_back(a);
    }
    {
        CancelArm a;
        a.popup = 6;
        arms.push_back(a);
    }
    {
        CancelArm a;
        a.popup = 7;
        arms.push_back(a);
    }
    {
        CancelArm a;
        a.popup = 16;
        arms.push_back(a);
    }
    {
        CancelArm a;
        a.popup = 17;
        arms.push_back(a);
    }
    {
        CancelArm a;
        a.popup = 18;
        arms.push_back(a);
    }
    {
        CancelArm a;
        a.popup = 54;
        a.nClass = 5;
        a.deadState = 0x800;
        arms.push_back(a);
    }
    const BYTE classes[] = { CAIOBJECTTYPE_C_BARD, CAIOBJECTTYPE_C_SORCERER, CAIOBJECTTYPE_C_BARBARIAN,
        CAIOBJECTTYPE_C_CLERIC, CAIOBJECTTYPE_C_DRUID, CAIOBJECTTYPE_C_FIGHTER, CAIOBJECTTYPE_C_MONK,
        CAIOBJECTTYPE_C_PALADIN, CAIOBJECTTYPE_C_RANGER, CAIOBJECTTYPE_C_ROGUE, CAIOBJECTTYPE_C_WIZARD };
    for (DWORD popup : { 55u, 56u }) {
        for (BYTE nClass : classes) {
            CancelArm a;
            a.popup = popup;
            a.nClass = nClass;
            arms.push_back(a);
        }
    }
    for (CancelArm& a : arms) {
        for (int i = 0; i < 16; i++) {
            a.storedSkills[i] = static_cast<BYTE>(i + 3);
        }
        for (int i = 0; i < 75; i++) {
            a.storedFeats[i] = i * 2 + 7;
        }
    }
    for (const CancelArm& arm : arms) {
        ctx.SetInputs("popup " + Num(arm.popup) + ", class " + Num(arm.nClass));
        std::vector<std::string> originalLog;
        struct Snapshot {
            BYTE baseSpec[8] = {};
            DWORD screenSpec = 0;
            BYTE baseAbilities[6] = {};
            BYTE baseFavored[8] = {};
            BYTE tempSmall[8] = {};
            BYTE tempLarge[8] = {};
            BYTE baseSmall[8] = {};
            BYTE baseLarge[8] = {};
            BYTE secondarySounds[8] = {};
            BYTE soundSetName[32] = {};
            bool scriptsNull = false;
            bool charactersNull = false;
            bool portraitsNull = false;
            bool soundsNull = false;
            bool tempBaseNull = true;
            bool tempDerivedNull = true;
            bool beforeDerivedNull = true;
            int32_t field866 = 0;
            int32_t topSkill = 0;
            BYTE derivedLevel = 0;
            BYTE derivedGeneralState = 0;
            BYTE baseGeneralState = 0;
            int32_t derivedLayOnHands = 0;
            int32_t derivedClassLevel = 0;
            int32_t storedSkillOk = 0;
            int32_t storedFeatOk = 0;
            int32_t hpOld = 0;
            int32_t spellLevel = 0;
        };
        Snapshot original;
        ctx.CallOriginal([&] {
            const OriginalEngine engine = BuildOriginalEngine();
            InitVtables();
            g_oursVtable[27] = reinterpret_cast<void*>(&B2OursGetText);
            g_originalVtable[27] = reinterpret_cast<void*>(&B2OriginalGetText);
            g_wallEditText = "";
            uint8_t* sprite = OriginalBlock(kOriginalSpriteSize);
            Put<uint32_t>(sprite, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
            Put<int32_t>(sprite + 0x5C, 42);
            uint8_t* base = sprite + kSpriteBaseStats;
            for (int i = 0; i < 0x37C; i++) {
                base[i] = static_cast<uint8_t>((i * 3 + 9) & 0xFF);
            }
            Put<uint32_t>(base + 0x08, 0x800);
            Put<uint32_t>(base + 0x268, 0x700);
            for (int i = 0; i < 6; i++) {
                base[0x25E + i] = arm.abilities[i];
            }
            Put<uint8_t>(sprite + 0x3E36 + 6, 3);
            Put<uint8_t>(sprite + 0x3E36 + 7, 4);
            Put<uint8_t>(sprite + 0x3E36 + 8, arm.nClass);
            Put<uint8_t>(sprite + 0x3E36 + 0x14, 1);
            Put<uint8_t>(sprite + 0x3E36 + 0x15, 0x11);
            Put<int32_t>(sprite + 0x3E36 + 0x18, 0);
            uint8_t* derived = sprite + kSpriteDerivedStatsOffset;
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(derived, nullptr);
            Put<uint8_t>(derived + 0x46, 5);
            Put<uint8_t>(derived + 0x47 + (arm.nClass >= 1 && arm.nClass <= 11 ? arm.nClass - 1 : 0), 2);
            Put<uint16_t>(derived + 4, 50);
            Put<uint32_t>(derived + 0, arm.deadState);
            Put<SHORT>(derived + 0x94, 7);
            Put<int32_t>(sprite + 0x7234, 0x555);
            Put<uint64_t>(sprite + 0x7252, 0);
            std::memset(sprite + 0x725A, 0, 32);
            uint8_t* tempBase = OriginalBlock(0x37C);
            for (int i = 0; i < 0x37C; i++) {
                tempBase[i] = static_cast<uint8_t>((i * 7 + 2) & 0xFF);
            }
            for (int i = 0; i < 6; i++) {
                tempBase[0x25E + i] = static_cast<uint8_t>(arm.tempAbilities[i]);
            }
            std::memcpy(tempBase + 0x253, arm.tempFavored, 8);
            Put<uint32_t>(tempBase + 0x268, 0x333);
            uint8_t* tempDerived = OriginalBlock(0xE58);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(tempDerived, nullptr);
            Put<uint8_t>(tempDerived + 0x46, 4);
            Put<uint8_t>(tempDerived + 0x47 + (arm.nClass >= 1 && arm.nClass <= 11 ? arm.nClass - 1 : 0), 2);
            Put<uint32_t>(tempDerived + 0, arm.deadState);
            Put<int32_t>(tempDerived + 0x64, 7777);
            uint8_t* beforeDerived = OriginalBlock(0xE58);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x443B30)(beforeDerived, nullptr);
            Put<uint32_t>(engine.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
            g_wallScreen = engine.screen;
            Put<uint32_t>(engine.screen + 0x66, 0x848218u);
            InitializeOriginalCriticalSection(engine.screen + 0x6E);
            Put<int32_t>(engine.screen + kSelectedCharacterOffset, 0);
            Put<uint8_t>(engine.screen + kClassOffset, arm.nClass);
            Put<uint32_t>(engine.screen + 0x77C, 0x321);
            Put<uint32_t>(engine.screen + 0x846, 0xBEEF);
            Put<uint32_t>(engine.screen + 0x85A, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempBase)));
            Put<uint32_t>(engine.screen + 0x85E, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(tempDerived)));
            Put<uint32_t>(engine.screen + 0x862, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(beforeDerived)));
            Put<int32_t>(engine.screen + 0x866, 0x4321);
            Put<uint8_t>(engine.screen + 0x1776, 3);
            Put<uint8_t>(engine.screen + 0x12C + 6, 9);
            for (int i = 0; i < 16; i++) {
                Put<int32_t>(engine.screen + 0x2C0 + i * 4, static_cast<int32_t>(arm.storedSkills[i]));
            }
            for (int i = 0; i < 75; i++) {
                Put<int32_t>(engine.screen + 0x650 + i * 4, arm.storedFeats[i]);
            }
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(engine.screen + 0x856, nullptr, "SOUNDSET ");
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(engine.screen + 0x832, nullptr, "MYSCRIPT");
            std::memcpy(engine.screen + 0x81B, "SMALL001", 8);
            std::memcpy(engine.screen + 0x823, "LARGE001", 8);
            std::memset(engine.screen + 0x836, 0, 8);
            std::memset(engine.screen + 0x83E, 0, 8);
            std::memcpy(engine.screen + 0x84E, "SNDSET01", 8);
            uint8_t* entries = OriginalBlock(0x0C);
            WallInitOriginalArray(engine.game, entries, sprite, 42);
            uint8_t* panel = MakePanelBlock(arm.popup);
            WallSetOriginalPopup(engine.screen, panel);
            if (arm.popup == 11) {
                Put<uint32_t>(engine.screen + 0x7BE,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallMakeOriginalStringList({ "STD_A" }))));
            }
            if (arm.popup == 13) {
                Put<uint32_t>(engine.screen + 0x7E2,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallMakeOriginalStringList({ "X" }))));
            }
            if (arm.popup == 19) {
                Put<uint32_t>(engine.screen + 0x80E,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallMakeOriginalStringList({ "P1" }))));
            }
            if (arm.popup == 20) {
                Put<uint32_t>(engine.screen + 0x84A,
                    static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallMakeOriginalStringList({ "S1" }))));
            }
            g_wallSprite = sprite;
            g_wallScreenTypeAI = engine.screen + 0x12C;
            g_wallSummonPreviousResult = 1;
            g_wallExtraFeats = arm.extraFeats;
            g_wallExtraSkillPoints = arm.extraSkills;
            g_wallLog.clear();
            oracle_test::EntryPatch dismissPatch(kOrigDismissPopup, reinterpret_cast<const void*>(&WallRecordDismissPopupOriginal));
            oracle_test::EntryPatch prevPatch(kOrigSummonPrevious, reinterpret_cast<const void*>(&WallRecordSummonPrevious));
            oracle_test::EntryPatch effectPatch(kOrigProcessEffectList, reinterpret_cast<const void*>(&WallRecordProcessEffectList));
            oracle_test::EntryPatch scriptReadPatch(kOrigScriptRead, reinterpret_cast<const void*>(&WallRecordScriptRead));
            oracle_test::EntryPatch skillPatch(kOrigSetSkillValue, reinterpret_cast<const void*>(&WallRecordSetSkillValue));
            oracle_test::EntryPatch featPatch(kOrigSetFeatValue, reinterpret_cast<const void*>(&WallRecordSetFeatValue));
            oracle_test::EntryPatch featIdPatch(kOrigGetFeatId, reinterpret_cast<const void*>(&WallRecordGetFeatId));
            oracle_test::EntryPatch aiPatch(kOrigAITypeSet, reinterpret_cast<const void*>(&WallRecordAITypeSet));
            oracle_test::EntryPatch invalidatePatch(kOrigManagerInvalidate, reinterpret_cast<const void*>(&WallRecordManagerInvalidate));
            reinterpret_cast<int32_t(__fastcall*)(void*, void*)>(0x5E3B80)(engine.screen, nullptr);
            originalLog = g_wallLog;
            std::memcpy(original.baseSpec, base + 0x268, 4);
            std::memcpy(&original.screenSpec, engine.screen + 0x846, 4);
            for (int i = 0; i < 6; i++) {
                original.baseAbilities[i] = base[0x25E + i];
            }
            std::memcpy(original.baseFavored, base + 0x253, 8);
            std::memcpy(original.tempSmall, engine.screen + 0x836, 8);
            std::memcpy(original.tempLarge, engine.screen + 0x83E, 8);
            std::memcpy(original.baseSmall, base + 0x2C, 8);
            std::memcpy(original.baseLarge, base + 0x34, 8);
            std::memcpy(original.secondarySounds, sprite + 0x7252, 8);
            std::memcpy(original.soundSetName, sprite + 0x725A, 32);
            uint8_t* scriptsPtr = nullptr;
            uint8_t* charsPtr = nullptr;
            uint8_t* portraitsPtr = nullptr;
            uint8_t* soundsPtr = nullptr;
            std::memcpy(&scriptsPtr, engine.screen + 0x7BE, 4);
            std::memcpy(&charsPtr, engine.screen + 0x7E2, 4);
            std::memcpy(&portraitsPtr, engine.screen + 0x80E, 4);
            std::memcpy(&soundsPtr, engine.screen + 0x84A, 4);
            original.scriptsNull = scriptsPtr == nullptr;
            original.charactersNull = charsPtr == nullptr;
            original.portraitsNull = portraitsPtr == nullptr;
            original.soundsNull = soundsPtr == nullptr;
            uint32_t tempBasePtr = 0, tempDerivedPtr = 0, beforePtr = 0;
            std::memcpy(&tempBasePtr, engine.screen + 0x85A, 4);
            std::memcpy(&tempDerivedPtr, engine.screen + 0x85E, 4);
            std::memcpy(&beforePtr, engine.screen + 0x862, 4);
            original.tempBaseNull = tempBasePtr == 0;
            original.tempDerivedNull = tempDerivedPtr == 0;
            original.beforeDerivedNull = beforePtr == 0;
            std::memcpy(&original.field866, engine.screen + 0x866, 4);
            int16_t topSkill = 0;
            std::memcpy(&topSkill, engine.screen + 0x2BA, 2);
            original.topSkill = topSkill;
            original.derivedLevel = derived[0x46];
            original.derivedGeneralState = derived[0];
            original.baseGeneralState = base[0x18];
            int16_t lay = 0;
            std::memcpy(&lay, derived + 0x94, 2);
            original.derivedLayOnHands = lay;
            original.derivedClassLevel = derived[0x47 + (arm.nClass >= 1 && arm.nClass <= 11 ? arm.nClass - 1 : 0)];
            int32_t okSkill = 1;
            for (int i = 0; i < 16; i++) {
                if (base[0x210 + i] != arm.storedSkills[i]) {
                    okSkill = 0;
                }
            }
            original.storedSkillOk = okSkill;
            original.spellLevel = engine.screen[kSpellLevelOffset];
        });

        const OurEngine our = BuildOurEngine();
        g_pChitin = reinterpret_cast<CChitin*>(our.Chitin());
        InitVtables();
        g_oursVtable[27] = reinterpret_cast<void*>(&B2OursGetText);
        g_originalVtable[27] = reinterpret_cast<void*>(&B2OriginalGetText);
        auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
        Put<uint32_t>(reinterpret_cast<uint8_t*>(sprite),
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallFullSpriteVtable())));
        sprite->m_id = 42;
        uint8_t* base = reinterpret_cast<uint8_t*>(&sprite->m_baseStats);
        for (int i = 0; i < 0x37C; i++) {
            base[i] = static_cast<uint8_t>((i * 3 + 9) & 0xFF);
        }
        sprite->m_baseStats.m_flags = 0x800;
        sprite->m_baseStats.m_specialization = 0x700;
        BYTE* baseAbilityFields[6] = { &sprite->m_baseStats.m_STRBase, &sprite->m_baseStats.m_INTBase,
            &sprite->m_baseStats.m_WISBase, &sprite->m_baseStats.m_DEXBase, &sprite->m_baseStats.m_CONBase,
            &sprite->m_baseStats.m_CHRBase };
        for (int i = 0; i < 6; i++) {
            *baseAbilityFields[i] = arm.abilities[i];
        }
        sprite->m_startTypeAI.m_nRace = 3;
        sprite->m_startTypeAI.m_nSubRace = 4;
        sprite->m_startTypeAI.m_nClass = arm.nClass;
        sprite->m_startTypeAI.m_nGender = 1;
        sprite->m_startTypeAI.m_nAlignment = 0x11;
        sprite->m_startTypeAI.m_nClassMask = 0;
        new (&sprite->m_derivedStats) CDerivedStats();
        sprite->m_derivedStats.m_nLevel = 5;
        if (arm.nClass >= 1 && arm.nClass <= 11) {
            sprite->m_derivedStats.m_nClassLevels[arm.nClass - 1] = 2;
        }
        sprite->m_derivedStats.m_nMaxHitPoints = 50;
        sprite->m_derivedStats.m_generalState = arm.deadState;
        sprite->m_derivedStats.m_nLayOnHandsAmount = 7;
        sprite->m_nHPCONBonusTotalOld = 0x555;
        std::memset(&sprite->m_secondarySounds, 0, 8);
        std::memset(sprite->field_725A, 0, 32);
        auto* tempBase = new CCreatureFileHeader();
        uint8_t* tempBaseBytes = reinterpret_cast<uint8_t*>(tempBase);
        for (int i = 0; i < 0x37C; i++) {
            tempBaseBytes[i] = static_cast<uint8_t>((i * 7 + 2) & 0xFF);
        }
        BYTE* tempAbilityFields[6] = { &tempBase->m_STRBase, &tempBase->m_INTBase, &tempBase->m_WISBase,
            &tempBase->m_DEXBase, &tempBase->m_CONBase, &tempBase->m_CHRBase };
        for (int i = 0; i < 6; i++) {
            *tempAbilityFields[i] = static_cast<BYTE>(arm.tempAbilities[i]);
        }
        std::memcpy(tempBase->m_favoredEnemies, arm.tempFavored, 8);
        tempBase->m_specialization = 0x333;
        auto* tempDerived = new CDerivedStats();
        tempDerived->m_nLevel = 4;
        if (arm.nClass >= 1 && arm.nClass <= 11) {
            tempDerived->m_nClassLevels[arm.nClass - 1] = 2;
        }
        tempDerived->m_generalState = arm.deadState;
        tempDerived->m_nXP = 7777;
        auto* beforeDerived = new CDerivedStats();
        Put<uint32_t>(our.screen, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(WallScreenVtable())));
        g_wallScreen = our.screen;
        new (&our.Screen()->m_cUIManager.field_36) CCriticalSection();
        our.Screen()->m_nSelectedCharacter = 0;
        our.Screen()->m_nClass = arm.nClass;
        our.Screen()->field_77C = 0x321;
        our.Screen()->m_nSpecialization = 0xBEEF;
        our.Screen()->m_pTempBaseStats = tempBase;
        our.Screen()->m_pTempDerivedStats = tempDerived;
        our.Screen()->m_pBeforeLevelUpDerivedStats = beforeDerived;
        our.Screen()->field_866 = 0x4321;
        our.Screen()->m_nSpellLevel = 3;
        our.Screen()->m_typeAI.m_nRace = 9;
        for (int i = 0; i < 16; i++) {
            our.Screen()->m_storedSkills[i] = arm.storedSkills[i];
        }
        for (int i = 0; i < 75; i++) {
            our.Screen()->m_storedFeats[i] = arm.storedFeats[i];
        }
        new (&our.Screen()->field_856) CString("SOUNDSET ");
        new (&our.Screen()->field_832) CString("MYSCRIPT");
        std::memcpy(&our.Screen()->m_cResPortraitSmall, "SMALL001", 8);
        std::memcpy(&our.Screen()->m_cResPortraitLarge, "LARGE001", 8);
        std::memset(&our.Screen()->m_cResPortraitSmallTemp, 0, 8);
        std::memset(&our.Screen()->m_cResPortraitLargeTemp, 0, 8);
        std::memcpy(&our.Screen()->m_cResSoundSet, "SNDSET01", 8);
        WallInitOursArray(our.Game(), sprite, 42);
        uint8_t* panel = MakePanelBlock(arm.popup);
        our.Screen()->m_lPopupStack.AddTail(reinterpret_cast<CUIPanel*>(panel));
        if (arm.popup == 11) {
            auto* list = new CStringList();
            list->AddTail("STD_A");
            our.Screen()->m_pScripts = list;
        }
        if (arm.popup == 13) {
            auto* list = new CStringList();
            list->AddTail("X");
            our.Screen()->m_pCharacters = list;
        }
        if (arm.popup == 19) {
            auto* list = new CStringList();
            list->AddTail("P1");
            our.Screen()->m_pPortraits = list;
        }
        if (arm.popup == 20) {
            auto* list = new CStringList();
            list->AddTail("S1");
            our.Screen()->m_pSounds = list;
        }
        g_wallSprite = sprite;
        g_wallScreenTypeAI = &our.Screen()->m_typeAI;
        g_wallSummonPreviousResult = 1;
        g_wallExtraFeats = arm.extraFeats;
        g_wallExtraSkillPoints = arm.extraSkills;
        g_wallLog.clear();
        oracle_test::EntryPatch dismissPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeDismissPopup)),
            reinterpret_cast<const void*>(&WallRecordDismissPopupOurs));
        oracle_test::EntryPatch prevPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSummonPrevious)),
            reinterpret_cast<const void*>(&WallRecordSummonPrevious));
        oracle_test::EntryPatch effectPatch(WallOurAddress(reinterpret_cast<const void*>(&ProbeWallProcessEffectList)),
            reinterpret_cast<const void*>(&WallRecordProcessEffectList));
        oracle_test::EntryPatch scriptReadPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeScriptRead)),
            reinterpret_cast<const void*>(&WallRecordScriptRead));
        oracle_test::EntryPatch skillPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSetSkillValue)),
            reinterpret_cast<const void*>(&WallRecordSetSkillValue));
        oracle_test::EntryPatch featPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeSetFeatValue)),
            reinterpret_cast<const void*>(&WallRecordSetFeatValue));
        oracle_test::EntryPatch featIdPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeGetFeatId)),
            reinterpret_cast<const void*>(&WallRecordGetFeatId));
        oracle_test::EntryPatch aiPatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeAITypeSet)),
            reinterpret_cast<const void*>(&WallRecordAITypeSet));
        oracle_test::EntryPatch invalidatePatch(WallOurAddress(reinterpret_cast<const void*>(&B2ProbeManagerInvalidate)),
            reinterpret_cast<const void*>(&WallRecordManagerInvalidate));
        our.Screen()->OnCancelButtonClick();
        const std::vector<std::string> oursLog = g_wallLog;
        Snapshot ours;
        std::memcpy(ours.baseSpec, base + 0x268, 4);
        ours.screenSpec = our.Screen()->m_nSpecialization;
        for (int i = 0; i < 6; i++) {
            ours.baseAbilities[i] = base[0x25E + i];
        }
        std::memcpy(ours.baseFavored, base + 0x253, 8);
        std::memcpy(ours.tempSmall, &our.Screen()->m_cResPortraitSmallTemp, 8);
        std::memcpy(ours.tempLarge, &our.Screen()->m_cResPortraitLargeTemp, 8);
        std::memcpy(ours.baseSmall, base + 0x2C, 8);
        std::memcpy(ours.baseLarge, base + 0x34, 8);
        std::memcpy(ours.secondarySounds, &sprite->m_secondarySounds, 8);
        std::memcpy(ours.soundSetName, sprite->field_725A, 32);
        ours.scriptsNull = our.Screen()->m_pScripts == nullptr;
        ours.charactersNull = our.Screen()->m_pCharacters == nullptr;
        ours.portraitsNull = our.Screen()->m_pPortraits == nullptr;
        ours.soundsNull = our.Screen()->m_pSounds == nullptr;
        ours.tempBaseNull = our.Screen()->m_pTempBaseStats == nullptr;
        ours.tempDerivedNull = our.Screen()->m_pTempDerivedStats == nullptr;
        ours.beforeDerivedNull = our.Screen()->m_pBeforeLevelUpDerivedStats == nullptr;
        ours.field866 = our.Screen()->field_866;
        ours.topSkill = our.Screen()->m_nTopSkill;
        ours.derivedLevel = sprite->m_derivedStats.m_nLevel;
        ours.derivedGeneralState = static_cast<BYTE>(sprite->m_derivedStats.m_generalState);
        ours.baseGeneralState = base[0x18];
        ours.derivedLayOnHands = sprite->m_derivedStats.m_nLayOnHandsAmount;
        ours.derivedClassLevel = (arm.nClass >= 1 && arm.nClass <= 11)
            ? sprite->m_derivedStats.m_nClassLevels[arm.nClass - 1]
            : 0;
        int32_t okSkill = 1;
        for (int i = 0; i < 16; i++) {
            if (base[0x210 + i] != arm.storedSkills[i]) {
                okSkill = 0;
            }
        }
        ours.storedSkillOk = okSkill;
        ours.spellLevel = our.Screen()->m_nSpellLevel;
        ctx.CountInputs(1);
        for (int i = 0; i < 8; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.baseSpec[i]), static_cast<int32_t>(ours.baseSpec[i]));
        }
        oracle::Compare(ctx, original.screenSpec, ours.screenSpec);
        for (int i = 0; i < 6; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.baseAbilities[i]),
                static_cast<int32_t>(ours.baseAbilities[i]));
        }
        for (int i = 0; i < 8; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.baseFavored[i]),
                static_cast<int32_t>(ours.baseFavored[i]));
        }
        oracle::Compare(ctx, original.charactersNull, ours.charactersNull);
        oracle::Compare(ctx, original.soundsNull, ours.soundsNull);
        oracle::Compare(ctx, original.scriptsNull, ours.scriptsNull);
        oracle::Compare(ctx, original.portraitsNull, ours.portraitsNull);
        oracle::Compare(ctx, original.tempBaseNull, ours.tempBaseNull);
        oracle::Compare(ctx, original.tempDerivedNull, ours.tempDerivedNull);
        oracle::Compare(ctx, original.beforeDerivedNull, ours.beforeDerivedNull);
        oracle::Compare(ctx, original.field866, ours.field866);
        oracle::Compare(ctx, original.topSkill, ours.topSkill);
        oracle::Compare(ctx, static_cast<int32_t>(original.derivedLevel), static_cast<int32_t>(ours.derivedLevel));
        oracle::Compare(ctx, static_cast<int32_t>(original.derivedGeneralState),
            static_cast<int32_t>(ours.derivedGeneralState));
        oracle::Compare(ctx, static_cast<int32_t>(original.baseGeneralState),
            static_cast<int32_t>(ours.baseGeneralState));
        oracle::Compare(ctx, original.derivedLayOnHands, ours.derivedLayOnHands);
        oracle::Compare(ctx, original.derivedClassLevel, ours.derivedClassLevel);
        oracle::Compare(ctx, original.storedSkillOk, ours.storedSkillOk);
        oracle::Compare(ctx, original.spellLevel, ours.spellLevel);
        for (int i = 0; i < 8; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.tempSmall[i]),
                static_cast<int32_t>(ours.tempSmall[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.tempLarge[i]),
                static_cast<int32_t>(ours.tempLarge[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.baseSmall[i]),
                static_cast<int32_t>(ours.baseSmall[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.baseLarge[i]),
                static_cast<int32_t>(ours.baseLarge[i]));
            oracle::Compare(ctx, static_cast<int32_t>(original.secondarySounds[i]),
                static_cast<int32_t>(ours.secondarySounds[i]));
        }
        for (int i = 0; i < 32; i++) {
            oracle::Compare(ctx, static_cast<int32_t>(original.soundSetName[i]),
                static_cast<int32_t>(ours.soundSetName[i]));
        }
        WallCompareLog(ctx, originalLog, oursLog);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
}

} // namespace

ORACLE_CASE("ui_character/ctor", ScreenCtorCase);
ORACLE_CASE("ui_character/update_popup_panel", UpdatePopupPanelCase);
ORACLE_CASE("ui_character/skills_adjust_value", SkillsAdjustCase);
ORACLE_CASE("ui_character/enable_main_panel", EnableMainPanelCase);
ORACLE_CASE("ui_character/on_key_down", OnKeyDownCase);
ORACLE_CASE("ui_character/abilities_adjust_value", AbilitiesAdjustCase);
ORACLE_CASE("ui_character/feats_adjust_value", FeatsAdjustCase);
ORACLE_CASE("ui_character/specialization_click", WallSpecializationClickCase);
ORACLE_CASE("ui_character/hated_race_click", WallHatedRaceClickCase);
ORACLE_CASE("ui_character/information_hot_area", WallInformationHotAreaCase);
ORACLE_CASE("ui_character/feats_hot_area", WallFeatsHotAreaCase);
ORACLE_CASE("ui_character/skills_hot_area", WallSkillsHotAreaCase);
ORACLE_CASE("ui_character/feats_plus_minus_down", WallFeatsPlusMinusDownCase);
ORACLE_CASE("ui_character/skills_plus_minus_down", WallSkillsPlusMinusDownCase);
ORACLE_CASE("ui_character/reset_abilities_panel", WallResetAbilitiesPanelCase);
ORACLE_CASE("ui_character/reset_feats_panel", WallResetFeatsPanelCase);
ORACLE_CASE("ui_character/reset_skills_panel", WallResetSkillsPanelCase);
ORACLE_CASE("ui_character/update_abilities_panel", WallUpdateAbilitiesPanelCase);
ORACLE_CASE("ui_character/information_folder_click", WallInformationFolderClickCase);
ORACLE_CASE("ui_character/reset_error_panel", WallResetErrorPanelCase);
ORACLE_CASE("ui_character/class_selection_click", WallClassSelectionClickCase);
ORACLE_CASE("ui_character/info_list_refresh", WallInfoListRefreshCase);
ORACLE_CASE("ui_character/info_help_refresh", WallInfoHelpRefreshCase);
ORACLE_CASE("ui_character/update_feats_panel", WallUpdateFeatsPanelCase);
ORACLE_CASE("ui_character/update_skills_panel", WallUpdateSkillsPanelCase);
ORACLE_CASE("ui_character/update_class_selection_panel", WallUpdateClassSelectionPanelCase);
ORACLE_CASE("ui_character/summon_next_popup", WallSummonNextPopupCase);
ORACLE_CASE("ui_character/text_character_sheet", WallTextCharacterSheetCase);
ORACLE_CASE("ui_character/character_spell_render", WallCharacterSpellRenderCase);
ORACLE_CASE("ui_character/sub_5d8b50", WallSub5D8B50Case);
ORACLE_CASE("ui_character/levelup_start_abilities", WallLevelUpStartAbilitiesCase);
ORACLE_CASE("ui_character/on_level_up_button_click", WallOnLevelUpButtonClickCase);
ORACLE_CASE("ui_character/refresh_scripts", WallRefreshScriptsCase);
ORACLE_CASE("ui_character/on_script_item_select", WallOnScriptItemSelectCase);
ORACLE_CASE("ui_character/feats_circle_render", WallFeatsCircleRenderCase);
ORACLE_CASE("ui_character/known_spell_click", WallKnownSpellClickCase);
ORACLE_CASE("ui_character/update_main_panel", WallUpdateMainPanelCase);
ORACLE_CASE("ui_character/update_general_information", WallUpdateGeneralInformationCase);
ORACLE_CASE("ui_character/on_done_button_click", WallOnDoneButtonClickCase);
ORACLE_CASE("ui_character/on_cancel_button_click", WallOnCancelButtonClickCase);

ORACLE_CASE("ui_character/get_current_portrait", GetCurrentPortrait);
ORACLE_CASE("ui_character/get_specialization", Specialization);
ORACLE_CASE("ui_character/is_done_button_clickable", DoneButtonClickable);
ORACLE_CASE("ui_character/check_summon_popup", SummonPopup);
ORACLE_CASE("ui_character/check_multi_player_viewable", Viewable);
