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
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDerivedStats.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGamePermission.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CRuleTables.h"
#include "CScreenCharacter.h"
#include "CScreenCreateChar.h"
#include "CUIControlBase.h"
#include "CUIControlButton.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidMode.h"
#include "CWarp.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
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
    // one-past-the-table VK_PROCESSKEY write into the flags bytes).
    const size_t keyBytes = 91 * 8;
    oracle::Compare(ctx, std::string(reinterpret_cast<char*>(original + 0x300), keyBytes),
        std::string(reinterpret_cast<char*>(ours->m_pVirtualKeys), keyBytes));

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

} // namespace

ORACLE_CASE("ui_character/ctor", ScreenCtorCase);
ORACLE_CASE("ui_character/update_popup_panel", UpdatePopupPanelCase);
ORACLE_CASE("ui_character/skills_adjust_value", SkillsAdjustCase);
ORACLE_CASE("ui_character/enable_main_panel", EnableMainPanelCase);
ORACLE_CASE("ui_character/on_key_down", OnKeyDownCase);
ORACLE_CASE("ui_character/abilities_adjust_value", AbilitiesAdjustCase);
ORACLE_CASE("ui_character/feats_adjust_value", FeatsAdjustCase);

ORACLE_CASE_PENDING("ui_character/sub_5d8b50", nullptr,
    "0x5D8B50 DisplayString -> ParseAndInsertStringAfter demands CVidFont resources (CRes::Demand -> CDimm) and the SRTABLE/SRLIST tables, neither in a fixture");
ORACLE_CASE_PENDING("ui_character/levelup_start_abilities", nullptr,
    "0x5D8EA0 ProcessEffectList plus GetNextLevel/GetSavingThrow/GetStartingHitPoints/sub_546B60/GetLayOnHandsAmount rule tables (absent from the runner's data) and sprite effect machinery");
ORACLE_CASE_PENDING("ui_character/reset_abilities_panel", nullptr,
    "0x5D97B0 ResetAbility reads ABRACERQ/ABRACEAD/ABCLASRQ (not in runner data) and the tail is UpdateHelp -> text display font Demand");
ORACLE_CASE_PENDING("ui_character/reset_feats_panel", nullptr,
    "0x5DA200 ProcessEffectList and UpdateHelp (TLK + text display font Demand) with the FEATS table absent from runner data");
ORACLE_CASE_PENDING("ui_character/update_abilities_panel", nullptr,
    "0x5DAA40 UpdateLabel/HighlightLabel -> CUIControlLabel::SetText -> CUtil::SplitString/CVidFont::GetStringLength -> pRes->Demand (CDimm)");
ORACLE_CASE_PENDING("ui_character/update_main_panel", nullptr,
    "0x5DBDE0 dozens of CUIControlLabel writes through UpdateLabel/HighlightLabel (font Demand) and the panel's CUIControlTextDisplay");
ORACLE_CASE_PENDING("ui_character/update_general_information", nullptr,
    "0x5DC9D0 every line uses CUIControlTextDisplay::DisplayString -> ParseAndInsertStringAfter demands the text display's CVidFont resource");
ORACLE_CASE_PENDING("ui_character/summon_next_popup", nullptr,
    "0x5E1910 the first allowed popup (54) enters SummonPopup -> ResetPopupPanel(54) -> UpdateClassSelectionPanel labels/fonts");
ORACLE_CASE_PENDING("ui_character/on_done_button_click", nullptr,
    "0x5E2210 the 19 arms enter DismissPopup/SummonPopup/SummonNextPopup/LevelUp/CAIScript::Read and the export find-file path, reaching label/text-display/DIMM or file state");
ORACLE_CASE_PENDING("ui_character/on_cancel_button_click", nullptr,
    "0x5E3B80 the 22 arms call DismissPopup/SummonPreviousPopup over panels/labels and CAIScript lists");
ORACLE_CASE_PENDING("ui_character/text_character_sheet", nullptr,
    "0x5E4560 non-virtual CScreenWorld::DisplayText (0x692290) cannot be intercepted on the original; m_bGameLoaded true needs the dialog text display's fonts");
ORACLE_CASE_PENDING("ui_character/on_level_up_button_click", nullptr,
    "0x5E5330 the CanLevelUp path needs CMessageStopActions, ProcessEffectList, the kept stat copies and SummonNextPopup(2) -> popup 54 labels/fonts");
ORACLE_CASE_PENDING("ui_character/reset_error_panel", nullptr,
    "0x5E71A0 CTlkTable::Fetch, CSound and UpdateText -> CUIControlTextDisplay::DisplayString's font Demand on a hand-built panel");
ORACLE_CASE_PENDING("ui_character/refresh_scripts", nullptr,
    "0x5E7790 GetScriptDescription (TLK over the script table, absent) and DisplayString (font Demand)");
ORACLE_CASE_PENDING("ui_character/on_script_item_select", nullptr,
    "0x5E7C50 text-display list colouring and description through DisplayString (font Demand) + GetScriptDescription's TLK lookup");
ORACLE_CASE_PENDING("ui_character/update_feats_panel", nullptr,
    "0x5E87E0 UpdateLabel/HighlightLabel (font Demand) and the FEATS table absent from runner data");
ORACLE_CASE_PENDING("ui_character/update_class_selection_panel", nullptr,
    "0x5E8B70 UpdateLabel/HighlightLabel (font Demand) over class tables");
ORACLE_CASE_PENDING("ui_character/class_selection_click", nullptr,
    "0x5EB5E0 manager CCriticalSection lock then UpdateHelp (TLK + text display font Demand) and UpdatePopupPanel");
ORACLE_CASE_PENDING("ui_character/known_spell_click", nullptr,
    "0x5EBFA0 Demands SPL-backed CSpell objects and reads KNOWN_SPELLS tables the runner lacks");
ORACLE_CASE_PENDING("ui_character/character_spell_render", nullptr,
    "0x5EC420 base CUIControlButton3State::Render's CVidCell/CIcon::RenderIcon path needs DIMM-backed cells and a video surface");
ORACLE_CASE_PENDING("ui_character/specialization_click", nullptr,
    "0x5ED6F0 UpdateHelp (TLK + CUIControlTextDisplay font Demand) before UpdatePopupPanel");
ORACLE_CASE_PENDING("ui_character/hated_race_click", nullptr,
    "0x5EE930 UpdateHelp (TLK + text display font Demand) and UpdatePopupPanel(16) -> UpdateHatedRacePanel labels");
ORACLE_CASE_PENDING("ui_character/feats_hot_area", nullptr,
    "0x5F6830 UpdateHelp (TLK + CUIControlTextDisplay font Demand) after the FEATS lookup");
ORACLE_CASE_PENDING("ui_character/feats_plus_minus_down", nullptr,
    "0x5F6EA0 UpdateHelp (TLK + text display font Demand) then CUIControlButtonPlusMinus::OnLButtonDown");
ORACLE_CASE_PENDING("ui_character/feats_circle_render", nullptr,
    "0x5F7340 DIMM CResBAH block + CVidCell::Render recording, unavailable without a live resource manager/video mode");
ORACLE_CASE_PENDING("ui_character/reset_skills_panel", nullptr,
    "0x5F7850 ProcessEffectList and UpdateHelp (TLK + text display font Demand) with the SKILLS tables absent");
ORACLE_CASE_PENDING("ui_character/update_skills_panel", nullptr,
    "0x5F7B00 UpdateLabel/HighlightLabel (font Demand) over SKILLS tables");
ORACLE_CASE_PENDING("ui_character/skills_plus_minus_down", nullptr,
    "0x5F84E0 UpdateHelp (TLK + text display font Demand) then CUIControlButtonPlusMinus::OnLButtonDown");
ORACLE_CASE_PENDING("ui_character/skills_hot_area", nullptr,
    "0x5F88D0 UpdateHelp (TLK + text display font Demand) after the SKILLS lookup");
ORACLE_CASE_PENDING("ui_character/information_folder_click", nullptr,
    "0x5F8B50 panel 2 text display list plus UpdateMainPanel (every label's font Demand)");
ORACLE_CASE_PENDING("ui_character/information_hot_area", nullptr,
    "0x5F8C10 sub_5F8C90/sub_5F91F0 UpdateLabel paths and UpdatePopupPanel(57) -> UpdateInformationPanel");
ORACLE_CASE_PENDING("ui_character/info_list_refresh", nullptr,
    "0x5F8C90 UpdateLabel (CVidFont::GetStringLength -> CDimm) from HELP01-04/FEATS/SKILLS tables absent from runner data");
ORACLE_CASE_PENDING("ui_character/info_help_refresh", nullptr,
    "0x5F91F0 text display DisplayString (font Demand) and panel 57 label/button UpdateLabel (font Demand)");
ORACLE_CASE("ui_character/get_current_portrait", GetCurrentPortrait);
ORACLE_CASE("ui_character/get_specialization", Specialization);
ORACLE_CASE("ui_character/is_done_button_clickable", DoneButtonClickable);
ORACLE_CASE("ui_character/check_summon_popup", SummonPopup);
ORACLE_CASE("ui_character/check_multi_player_viewable", Viewable);
