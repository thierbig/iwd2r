// CScreenOptions's caseable rows, the original's against ours: the three
// panel refreshers (0x656090 UpdateSoundPanel, 0x6565B0 UpdateGamePlayPanel,
// 0x656B00 UpdateFeedbackPanel) and OnKeyDown (0x6543A0) — #219 survey batch
// 3 — and the wall-attack batch's five rows (0x6551F0 ResetErrorPanel,
// 0x6575A0 Selection::OnLButtonClick, 0x657D80 Radio::OnLButtonClick,
// 0x6580B0 OptionsSlider::OnThumbFinalChange, 0x658760 the game-command
// button constructor). The wall-attack rows patch UpdateHelp/UpdatePopupPanel,
// the 3-state base click, TLK fetch, the text display and the sound/font/
// volume/message/button-ctor callees to recording stubs on both sides; the
// unit tests in tests/test_options_screen.cpp remain.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Both sides' layouts are the exe's own, so the fixture addresses controls by
// raw offset on both: CUIControl m_pPanel +6, m_nID +0xA, m_bActive +0x1E,
// m_bInactiveRender +0x32; CUIControlButton m_cVidCell 0x52, m_bPressed
// 0x134, m_bEnabled 0x646; CUIControlButton3State m_bSelected 0x66A;
// CUIControlSlider m_nKnobJumpCount 0x1F2, m_bKnobEnabled 0x204, m_nValue
// 0x208; CUIPanel m_pManager 0, m_lControls based at 4, m_nID 0x20,
// m_bActive 0xF4, m_bInactiveRender 0x10A, m_bEnabled 0x10E; CUIManager
// (packed to 2, pinned in CUIManager.h) m_bInitialized +4, m_bDoubleSize
// +0xAA, m_lPanels +0xAE; CBaldurEngine m_cUIManager +0x30,
// m_pCurrentScrollBar +0xFA; CGameOptions inside CInfGame at +0x43EA (the
// same offsets in both headers' comments); CInfGame m_nDifficultyLevel 0x4BD8.
// CScreenOptions (the exe's): m_pVirtualKeysFlags +0x3D6, m_lPopupStack +0x43C,
// m_bCtrlKeyDown +0x48E.
//
// The panels' controls carry a case vtable, so SetSelected/SetEnabled (real,
// non-virtual bodies) write the control's fields and their InvalidateRect /
// SetActive / SetInactiveRender calls are recorded: the compared contract is
// each control's fields plus the call log. The screen's SelectEngine (virtual
// 0x2C) is recorded the same way for OnKeyDown.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CGameArea.h"
#include "CGameObjectArray.h"
#include "CInfGame.h"
#include "CMessage.h"
#include "CNetwork.h"
#include "CScreenOptions.h"
#include "CScreenWorld.h"
#include "CSound.h"
#include "CStrRes.h"
#include "CTlkTable.h"
#include "CUIControlBase.h"
#include "CUIControlButton.h"
#include "CUIControlButton3State.h"
#include "CUIControlSlider.h"
#include "CUIControlTextDisplay.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidCell.h"
#include "CVidFont.h"
#include "CVidMode.h"
#include "CWarp.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif
#include "oracle/cases/oracle_hooks.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdarg>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr size_t kChitinSize = sizeof(CBaldurChitin) + 0x10;
constexpr size_t kGameSize = 0x5200;
constexpr size_t kChitinGame = 0x1C54;
constexpr size_t kChitinWorld = 0x1C88;
constexpr size_t kChitinActive = 0x3C4;
constexpr size_t kGameOptions = 0x43EA;
constexpr size_t kGameDifficultyLevel = 0x4BD8;
constexpr size_t kChitinNetwork = 0x952;
// CNetwork: m_nServiceProvider +0x1C, m_bConnectionEstablished +0x6E0,
// m_bIsHost +0x6E1.
constexpr size_t kNetworkProvider = 0x1C;
constexpr size_t kNetworkConnected = 0x6E0;
constexpr size_t kNetworkHosting = 0x6E1;
// CScreenOptions/CBaldurEngine/CUIManager.
constexpr size_t kScreenSize = sizeof(CScreenOptions) + 0x10;
constexpr size_t kScreenUIManager = 0x30;
constexpr size_t kScreenScrollBar = 0xFA;
constexpr size_t kScreenVirtualKeys = 0x3D6;
constexpr size_t kScreenPopupStack = 0x43C;
constexpr size_t kScreenCtrlKey = 0x48E;
constexpr size_t kManagerInitialized = 0x4;
constexpr size_t kManagerDoubleSize = 0xAA;
constexpr size_t kManagerPanels = 0xAE;
constexpr size_t kPanelManager = 0;
constexpr size_t kPanelControls = 0x4;
constexpr size_t kPanelId = 0x20;
constexpr size_t kPanelActive = 0xF4;
constexpr size_t kPanelInactiveRender = 0x10A;
constexpr size_t kPanelEnabled = 0x10E;
constexpr size_t kControlPanel = 0x6;
constexpr size_t kControlId = 0xA;
constexpr size_t kControlActive = 0x1E;
constexpr size_t kControlInactiveRender = 0x32;
constexpr size_t kButtonEnabled = 0x646;
constexpr size_t kButton3Selected = 0x66A;
constexpr size_t kSliderJumpCount = 0x1F2;
constexpr size_t kSliderKnobEnabled = 0x204;
constexpr size_t kSliderValue = 0x208;
constexpr size_t kControlSize = 0x700;
// CGameOptions inside the game block.
constexpr size_t kOptGore = 0x0;
constexpr size_t kOptGoreOption = 0x4;
constexpr size_t kOptMouseScroll = 0x8;
constexpr size_t kOptGuiFeedback = 0x10;
constexpr size_t kOptLocatorFeedback = 0x14;
constexpr size_t kOptVolumeMusic = 0x18;
constexpr size_t kOptVolumeSFX = 0x1C;
constexpr size_t kOptVolumeVoices = 0x20;
constexpr size_t kOptVolumeAmbients = 0x24;
constexpr size_t kOptVolumeMovie = 0x28;
constexpr size_t kOptTooltips = 0x40;
constexpr size_t kOptAlwaysDither = 0x50;
constexpr size_t kOptKeyboardScroll = 0x54;
constexpr size_t kOptEffectText = 0x58;
constexpr size_t kOptDifficultyLevel = 0x6C;
constexpr size_t kOptDifficultyMultiplier = 0x70;
constexpr size_t kOptMPDifficultyMultiplier = 0x74;
constexpr size_t kOptDarkvision = 0x78;
constexpr size_t kOptWeather = 0x80;
constexpr size_t kOptEnvironmentalAudio = 0x88;
constexpr size_t kOptMaxHP = 0xA0;
constexpr size_t kOptNightmare = 0xC2;

using ListCtorFn = void*(__fastcall*)(void* self, void* edx, uint32_t blockSize);
constexpr uintptr_t kListCtor = 0x7FB239;
using AddTailFn = void*(__fastcall*)(void* self, void* edx, void* element);
constexpr uintptr_t kAddTail = 0x7FBE4E;
using UpdatePanelFn = void(__fastcall*)(void* self, void* edx, int32_t initialUpdate);
constexpr uintptr_t kUpdateSoundPanel = 0x656090;
constexpr uintptr_t kUpdateGamePlayPanel = 0x6565B0;
constexpr uintptr_t kUpdateFeedbackPanel = 0x656B00;
using OnKeyDownFn = void(__fastcall*)(void* self, void* edx, int16_t keysFlags);
constexpr uintptr_t kOnKeyDown = 0x6543A0;
constexpr uintptr_t kOriginalMultiplayerStore = 0x8F85B8;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Address(const void* p) { return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p)); }
void Write32(uint8_t* at, size_t offset, uint32_t value) { std::memcpy(at + offset, &value, 4); }
uint32_t Read32(const uint8_t* at, size_t offset)
{
    uint32_t value;
    std::memcpy(&value, at + offset, 4);
    return value;
}

// ---------------------------------------------------------------------------
// A call the fixture's stubs saw.

struct CallEntry {
    uint32_t panel = 0;
    uint32_t control = 0;
    const char* call = "";
    int32_t argument = 0;
};

std::vector<CallEntry> g_calls;
std::vector<CallEntry> g_oursCalls;
void* g_controlVtable[64];
void* g_screenVtable[64];
const void* g_selectedEngine = nullptr;

uint32_t Field(const void* object, size_t offset)
{
    uint32_t value = 0;
    if (object != nullptr) {
        std::memcpy(&value, static_cast<const uint8_t*>(object) + offset, 4);
    }
    return value;
}

uint32_t ControlPanelId(const void* control) { return Field(reinterpret_cast<const void*>(static_cast<uintptr_t>(Field(control, kControlPanel))), kPanelId); }
uint32_t ControlId(const void* control) { return Field(control, kControlId); }

void __fastcall ControlSetActive(void* self, void* edx, int32_t active)
{
    (void)edx;
    g_calls.push_back(CallEntry { ControlPanelId(self), ControlId(self), "active", active });
}

void __fastcall ControlSetInactiveRender(void* self, void* edx, int32_t value)
{
    (void)edx;
    g_calls.push_back(CallEntry { ControlPanelId(self), ControlId(self), "inactive", value });
}

void __fastcall ControlInvalidate(void* self, void* edx)
{
    (void)edx;
    g_calls.push_back(CallEntry { ControlPanelId(self), ControlId(self), "invalidate", 0 });
}

uintptr_t __fastcall NoopOneArg(void* self, void* edx, uintptr_t argument)
{
    (void)self;
    (void)edx;
    return argument;
}

void __fastcall SelectEngineStub(void* self, void* edx, void* target)
{
    (void)self;
    (void)edx;
    g_selectedEngine = target;
}

void InitVtables()
{
    static bool done = false;
    if (done) {
        return;
    }
    done = true;
    for (void*& slot : g_controlVtable) {
        slot = reinterpret_cast<void*>(&ControlSetActive);
    }
    g_controlVtable[20] = reinterpret_cast<void*>(&ControlInvalidate); // 0x50
    g_controlVtable[24] = reinterpret_cast<void*>(&ControlSetInactiveRender); // 0x60
    for (void*& slot : g_screenVtable) {
        slot = reinterpret_cast<void*>(&NoopOneArg);
    }
    g_screenVtable[11] = reinterpret_cast<void*>(&SelectEngineStub); // 0x2C
}

// ---------------------------------------------------------------------------
// The options the fixtures set, in CGameOptions offsets.

struct OptionsSpec {
    uint32_t gore = 1;
    uint32_t goreOption = 1;
    uint32_t mouseScroll = 28;
    uint32_t guiFeedback = 2;
    uint32_t locatorFeedback = 3;
    uint32_t volumeMusic = 50;
    uint32_t volumeSFX = 50;
    uint32_t volumeVoices = 50;
    uint32_t volumeAmbients = 50;
    uint32_t volumeMovie = 50;
    uint32_t tooltips = 50;
    uint32_t alwaysDither = 0;
    uint32_t keyboardScroll = 84;
    uint32_t effectText = 0x2B;
    uint32_t difficultyLevel = 3;
    uint32_t difficultyMultiplier = 0;
    uint32_t mpDifficultyMultiplier = 0;
    uint32_t darkvision = 0;
    uint32_t weather = 1;
    uint32_t environmentalAudio = 0;
    uint32_t maxHP = 0;
    uint32_t nightmare = 0;
    uint32_t eaxProperties = 0;
    uint32_t gameDifficultyLevel = 0xFFFFFFFF;
    uint32_t jumpCountMusic = 7;
    uint32_t jumpCountVoices = 7;
    uint32_t jumpCountAmbients = 7;
    uint32_t jumpCountSFX = 7;
    uint32_t jumpCountMovie = 7;
    uint32_t jumpCountTooltips = 7;
    uint32_t jumpCountMouse = 7;
    uint32_t jumpCountKeyboard = 7;
    uint32_t jumpCountDifficulty = 5;
    uint32_t jumpCountGui = 4;
    uint32_t jumpCountLocator = 4;
    bool sessionOpen = false;
    bool sessionHosting = false;
};

enum class ControlKind { slider,
    button3,
    button,
    other };

struct ControlPlan {
    uint32_t id;
    uint32_t jumpCount = 0;
    ControlKind kind = ControlKind::other;
};

struct PanelPlan {
    uint32_t id;
    std::vector<ControlPlan> controls;
};

// Writes CGameOptions into the game block (both sides use the same offsets).
void FillOptions(uint8_t* game, const OptionsSpec& spec)
{
    uint8_t* at = game + kGameOptions;
    Write32(at, kOptGore, spec.gore);
    Write32(at, kOptGoreOption, spec.goreOption);
    Write32(at, kOptMouseScroll, spec.mouseScroll);
    Write32(at, kOptGuiFeedback, spec.guiFeedback);
    Write32(at, kOptLocatorFeedback, spec.locatorFeedback);
    Write32(at, kOptVolumeMusic, spec.volumeMusic);
    Write32(at, kOptVolumeSFX, spec.volumeSFX);
    Write32(at, kOptVolumeVoices, spec.volumeVoices);
    Write32(at, kOptVolumeAmbients, spec.volumeAmbients);
    Write32(at, kOptVolumeMovie, spec.volumeMovie);
    Write32(at, kOptTooltips, spec.tooltips);
    Write32(at, kOptAlwaysDither, spec.alwaysDither);
    Write32(at, kOptKeyboardScroll, spec.keyboardScroll);
    Write32(at, kOptEffectText, spec.effectText);
    Write32(at, kOptDifficultyLevel, spec.difficultyLevel);
    Write32(at, kOptDifficultyMultiplier, spec.difficultyMultiplier);
    Write32(at, kOptMPDifficultyMultiplier, spec.mpDifficultyMultiplier);
    Write32(at, kOptDarkvision, spec.darkvision);
    Write32(at, kOptWeather, spec.weather);
    Write32(at, kOptEnvironmentalAudio, spec.environmentalAudio);
    Write32(at, kOptMaxHP, spec.maxHP);
    Write32(at, kOptNightmare, spec.nightmare);
    Write32(game, kGameDifficultyLevel, spec.gameDifficultyLevel);
}

// Our CInfGame is not packed to the exe's layout, so the options go in through
// the member; the original's block takes the offsets its own code reads.
void FillOptionsOurs(CInfGame* game, const OptionsSpec& spec)
{
    CGameOptions& at = game->m_cOptions;
    at.m_nGore = spec.gore;
    at.m_nGoreOption = spec.goreOption;
    at.m_nMouseScrollSpeed = spec.mouseScroll;
    at.m_nGuiFeedbackLevel = spec.guiFeedback;
    at.m_nLocatorFeedbackLevel = spec.locatorFeedback;
    at.m_nVolumeMusic = spec.volumeMusic;
    at.m_nVolumeSFX = spec.volumeSFX;
    at.m_nVolumeVoices = spec.volumeVoices;
    at.m_nVolumeAmbients = spec.volumeAmbients;
    at.m_nVolumeMovie = spec.volumeMovie;
    at.m_nTooltips = spec.tooltips;
    at.m_bAlwaysDither = spec.alwaysDither != 0;
    at.m_nKeyboardScrollSpeed = spec.keyboardScroll;
    at.m_nEffectTextLevel = spec.effectText;
    at.m_nDifficultyLevel = spec.difficultyLevel;
    at.m_nDifficultyMultiplier = static_cast<LONG>(spec.difficultyMultiplier);
    at.m_nMPDifficultyMultiplier = static_cast<LONG>(spec.mpDifficultyMultiplier);
    at.m_bDarkvision = spec.darkvision != 0;
    at.m_bWeatherEnabled = static_cast<int>(spec.weather);
    at.m_bEnvironmentalAudio = spec.environmentalAudio != 0;
    at.m_bMaxHP = spec.maxHP != 0;
    at.m_nNightmareMode = static_cast<int>(spec.nightmare);
    game->m_nDifficultyLevel = spec.gameDifficultyLevel;
}

void AddControlsToPanel(uint8_t* panel, const std::vector<ControlPlan>& controls, bool originalSide)
{
    for (const ControlPlan& plan : controls) {
        auto* control = originalSide ? OriginalBlock(kControlSize) : new uint8_t[kControlSize]();
        *reinterpret_cast<void***>(control) = g_controlVtable;
        Write32(control, kControlPanel, Address(panel));
        Write32(control, kControlId, plan.id);
        if (!originalSide && plan.jumpCount != 0) {
            reinterpret_cast<CUIControlSlider*>(control)->m_nKnobJumpCount = static_cast<SHORT>(plan.jumpCount);
        } else if (plan.jumpCount != 0) {
            std::memcpy(control + kSliderJumpCount, &plan.jumpCount, 2);
        }
        if (originalSide) {
            reinterpret_cast<AddTailFn>(kAddTail)(panel + kPanelControls, nullptr, control);
        } else {
            auto* list = reinterpret_cast<CTypedPtrList<CPtrList, CUIControlBase*>*>(panel + kPanelControls);
            list->AddTail(reinterpret_cast<CUIControlBase*>(control));
        }
    }
}

// ---------------------------------------------------------------------------
// Running a panel refresher on both sides.

struct PanelState {
    uint32_t id = 0;
    uint32_t value = 0;
    uint32_t knobEnabled = 0;
    uint32_t selected = 0;
    uint32_t enabled = 0;
    const void* panel = nullptr;
};

std::string ShowCalls(const std::vector<CallEntry>& calls)
{
    std::string text;
    for (const CallEntry& call : calls) {
        char line[96];
        std::snprintf(line, sizeof(line), "panel %u control %u %s %d; ", call.panel, call.control, call.call,
            call.argument);
        text += line;
    }
    return text;
}

std::string ShowPanels(const std::vector<PanelState>& panels)
{
    std::string text;
    for (const PanelState& panel : panels) {
        char line[128];
        std::snprintf(line, sizeof(line), "control %u value %u knob %u selected %u enabled %u; ", panel.id, panel.value,
            panel.knobEnabled, panel.selected, panel.enabled);
        text += line;
    }
    return text;
}

PanelState ReadStateOriginal(const void* control, uint32_t id)
{
    PanelState state;
    state.id = id;
    state.value = Field(control, kSliderValue) & 0xFFFF;
    state.knobEnabled = Field(control, kSliderKnobEnabled);
    state.selected = Field(control, kButton3Selected);
    state.enabled = Field(control, kButtonEnabled);
    return state;
}

PanelState ReadStateOurs(CUIControlBase* control, const ControlPlan& plan)
{
    PanelState state;
    state.id = plan.id;
    auto* slider = reinterpret_cast<CUIControlSlider*>(control);
    auto* button = reinterpret_cast<CUIControlButton3State*>(control);
    if (plan.kind == ControlKind::slider) {
        state.value = static_cast<uint16_t>(slider->m_nValue);
        state.knobEnabled = slider->m_bKnobEnabled;
    }
    if (plan.kind == ControlKind::button3) {
        state.selected = button->m_bSelected;
        state.enabled = button->m_bEnabled;
    }
    return state;
}

struct PanelRun {
    std::vector<CallEntry> calls;
    std::vector<PanelState> states;
    const void* scrollBar = nullptr;
};

PanelRun RunOurs(uintptr_t which, const OptionsSpec& options, const PanelPlan& plan)
{
    InitVtables();
    static std::unique_ptr<unsigned char[]> chitinStorage;
    static std::unique_ptr<unsigned char[]> gameStorage;
    static std::unique_ptr<unsigned char[]> screenStorage;
    chitinStorage.reset(new unsigned char[sizeof(CBaldurChitin)]());
    gameStorage.reset(new unsigned char[sizeof(CInfGame)]());
    screenStorage.reset(new unsigned char[sizeof(CScreenOptions)]());
    auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.get());
    auto* game = reinterpret_cast<CInfGame*>(gameStorage.get());
    auto* screen = reinterpret_cast<CScreenOptions*>(screenStorage.get());
    chitin->m_pObjectGame = game;
    chitin->cNetwork.m_nServiceProvider = CNetwork::SERV_PROV_NULL;
    chitin->cNetwork.m_bConnectionEstablished = options.sessionOpen ? TRUE : FALSE;
    chitin->cNetwork.m_bIsHost = options.sessionHosting ? TRUE : FALSE;
    chitin->cSoundMixer.m_dwEAXProperties = options.eaxProperties;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    g_pBaldurChitin = chitin;
    auto* manager = &screen->m_cUIManager;
    new (&manager->m_lPanels) CTypedPtrList<CPtrList, CUIPanel*>();
    manager->m_bInitialized = TRUE;
    FillOptionsOurs(game, options);

    auto* panelStorage = new uint8_t[sizeof(CUIPanel)]();
    auto* panel = reinterpret_cast<CUIPanel*>(panelStorage);
    new (&panel->m_lControls) CTypedPtrList<CPtrList, CUIControlBase*>();
    panel->m_pManager = manager;
    panel->m_nID = plan.id;
    AddControlsToPanel(panelStorage, plan.controls, false);
    manager->m_lPanels.AddTail(panel);
    PanelRun run;
    g_calls.clear();
    if (which == kUpdateSoundPanel) {
        screen->UpdateSoundPanel(FALSE);
    } else if (which == kUpdateGamePlayPanel) {
        screen->UpdateGamePlayPanel(FALSE);
    } else {
        screen->UpdateFeedbackPanel(FALSE);
    }
    run.calls = g_calls;
    for (const ControlPlan& control : plan.controls) {
        POSITION pos = panel->m_lControls.GetHeadPosition();
        while (pos != nullptr) {
            CUIControlBase* found = panel->m_lControls.GetNext(pos);
            if (found != nullptr && found->m_nID == control.id) {
                run.states.push_back(ReadStateOurs(found, control));
            }
        }
    }
    run.scrollBar = screen->m_pCurrentScrollBar;
    return run;
}

PanelRun RunOriginal(CaseContext& ctx, uintptr_t which, const OptionsSpec& options, const PanelPlan& plan)
{
    InitVtables();
    PanelRun run;
    ctx.CallOriginal([&] {
        auto* chitin = OriginalBlock(kChitinSize);
        auto* game = OriginalBlock(kGameSize);
        auto* screen = OriginalBlock(kScreenSize);
        Write32(chitin, kChitinGame, Address(game));
        auto* network = chitin + kChitinNetwork;
        Write32(network, kNetworkProvider, static_cast<uint32_t>(CNetwork::SERV_PROV_NULL));
        network[kNetworkConnected] = options.sessionOpen ? 1 : 0;
        network[kNetworkHosting] = options.sessionHosting ? 1 : 0;
        // The EAX property the environmental-audio button is gated on lives in
        // the chitin's sound mixer; the exe's field_508, read at 0x6563a5.
        Write32(chitin, 0x508, options.eaxProperties);
        FillOptions(game, options);
        const uint32_t chitinAddress = Address(chitin);
        std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
        std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
        uint8_t* manager = screen + kScreenUIManager;
        reinterpret_cast<ListCtorFn>(kListCtor)(manager + kManagerPanels, nullptr, 10);
        Write32(manager, kManagerInitialized, 1);
        auto* panel = OriginalBlock(0x200);
        reinterpret_cast<ListCtorFn>(kListCtor)(panel + kPanelControls, nullptr, 10);
        Write32(panel, kPanelManager, Address(manager));
        Write32(panel, kPanelId, plan.id);
        AddControlsToPanel(panel, plan.controls, true);
        reinterpret_cast<AddTailFn>(kAddTail)(manager + kManagerPanels, nullptr, panel);
        g_calls.clear();
        reinterpret_cast<UpdatePanelFn>(which)(screen, nullptr, FALSE);
        run.calls = g_calls;
        auto* node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(panel + kPanelControls, 0x4)));
        while (node != nullptr) {
            auto* control = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(node, 0x8)));
            if (control != nullptr) {
                run.states.push_back(ReadStateOriginal(control, Field(control, kControlId)));
            }
            node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(node, 0x0)));
        }
        run.scrollBar = reinterpret_cast<const void*>(static_cast<uintptr_t>(Read32(screen, kScreenScrollBar)));
    });
    return run;
}

void CompareRuns(CaseContext& ctx, const PanelRun& original, const PanelRun& ours)
{
    oracle::Compare(ctx, ShowCalls(original.calls), ShowCalls(ours.calls));
    oracle::Compare(ctx, original.states.size(), ours.states.size());
    const size_t count = original.states.size() < ours.states.size() ? original.states.size() : ours.states.size();
    for (size_t i = 0; i < count; ++i) {
        oracle::Compare(ctx, ShowPanels({ original.states[i] }), ShowPanels({ ours.states[i] }));
    }
}

// ---------------------------------------------------------------------------
// UpdateSoundPanel: controls 4/3/1/2/22 are the music/voices/ambients/SFX/
// movie sliders, 26 the environmental-audio button, 15 the scrollbar.

std::vector<ControlPlan> SoundControls()
{
    return { { 4, 0, ControlKind::slider }, { 3, 0, ControlKind::slider }, { 1, 0, ControlKind::slider },
        { 2, 0, ControlKind::slider }, { 22, 0, ControlKind::slider }, { 26, 0, ControlKind::button3 },
        { 15, 0, ControlKind::other } };
}

void UpdateSoundPanelCase(CaseContext& ctx)
{
    // Five fixtures: the default volumes, silence, full, out-of-range values
    // (the clamps), odd knob counts, and the environmental-audio button set.
    for (int fixture = 0; fixture < 6; ++fixture) {
        OptionsSpec options;
        PanelPlan plan;
        plan.id = 7;
        plan.controls = SoundControls();
        switch (fixture) {
        case 1:
            options.volumeMusic = options.volumeSFX = options.volumeVoices = options.volumeAmbients
                = options.volumeMovie = 0;
            break;
        case 2:
            options.volumeMusic = options.volumeSFX = options.volumeVoices = options.volumeAmbients
                = options.volumeMovie = 100;
            break;
        case 3:
            options.volumeMusic = 101;
            options.volumeSFX = 255;
            options.volumeVoices = 99;
            options.volumeAmbients = 1;
            options.volumeMovie = 150;
            plan.controls[0].jumpCount = 2;
            plan.controls[1].jumpCount = 3;
            plan.controls[2].jumpCount = 13;
            plan.controls[3].jumpCount = 5;
            plan.controls[4].jumpCount = 9;
            break;
        case 4:
            options.volumeMusic = 17;
            options.volumeSFX = 33;
            options.volumeVoices = 66;
            options.volumeAmbients = 83;
            options.volumeMovie = 5;
            plan.controls[0].jumpCount = 4;
            plan.controls[1].jumpCount = 17;
            plan.controls[2].jumpCount = 2;
            plan.controls[3].jumpCount = 64;
            plan.controls[4].jumpCount = 33;
            break;
        case 5:
            options.environmentalAudio = 1;
            options.eaxProperties = 1;
            break;
        default:
            plan.controls[0].jumpCount = options.jumpCountMusic;
            plan.controls[1].jumpCount = options.jumpCountVoices;
            plan.controls[2].jumpCount = options.jumpCountAmbients;
            plan.controls[3].jumpCount = options.jumpCountSFX;
            plan.controls[4].jumpCount = options.jumpCountMovie;
            break;
        }
        ctx.SetInputs("sound fixture " + std::to_string(fixture));
        PanelRun original = RunOriginal(ctx, kUpdateSoundPanel, options, plan);
        PanelRun ours = RunOurs(kUpdateSoundPanel, options, plan);
        ctx.CountInputs(1);
        CompareRuns(ctx, original, ours);
    }
}

// ---------------------------------------------------------------------------
// UpdateGamePlayPanel: controls 1/2/3 tooltips/mouse/keyboard sliders, 12 the
// difficulty slider, 14/19/42/47/50 the buttons, 41 the scrollbar, and the
// gore-off arm's 27/0x10000011.

std::vector<ControlPlan> GamePlayControls()
{
    return { { 1, 0, ControlKind::slider }, { 2, 0, ControlKind::slider }, { 3, 0, ControlKind::slider },
        { 12, 0, ControlKind::slider }, { 14, 0, ControlKind::button3 }, { 19, 0, ControlKind::button3 },
        { 27, 0, ControlKind::button3 }, { 0x10000011, 0, ControlKind::button3 }, { 42, 0, ControlKind::button3 },
        { 47, 0, ControlKind::button3 }, { 50, 0, ControlKind::button3 }, { 41, 0, ControlKind::other } };
}

void UpdateGamePlayPanelCase(CaseContext& ctx)
{
    // The tooltips slider (0x7FFFFFFF is its own arm), the scroll speeds, the
    // difficulty slider in and out of a hosted session, the nightmare clamp,
    // and the gore-off arm that deactivates controls 19/27/0x10000011.
    for (int fixture = 0; fixture < 7; ++fixture) {
        OptionsSpec options;
        PanelPlan plan;
        plan.id = 8;
        plan.controls = GamePlayControls();
        plan.controls[0].jumpCount = options.jumpCountTooltips;
        plan.controls[1].jumpCount = options.jumpCountMouse;
        plan.controls[2].jumpCount = options.jumpCountKeyboard;
        plan.controls[3].jumpCount = options.jumpCountDifficulty;
        switch (fixture) {
        case 1:
            options.tooltips = 0x7FFFFFFF; // the slider parks at its top
            break;
        case 2:
            options.gore = 0; // the gore-off arm
            options.mouseScroll = 6;
            options.keyboardScroll = 18;
            break;
        case 3:
            options.mouseScroll = 50;
            options.keyboardScroll = 150;
            options.difficultyLevel = 5;
            options.difficultyMultiplier = 100;
            break;
        case 4:
            // A hosted session: the multiplayer multiplier picks the level and
            // disables the knob.
            options.sessionOpen = true;
            options.sessionHosting = false;
            options.mpDifficultyMultiplier = 0xFFFFFFE7; // -25
            options.difficultyLevel = 1;
            break;
        case 5:
            options.sessionOpen = true;
            options.sessionHosting = true;
            options.nightmare = 1;
            options.difficultyLevel = 5;
            options.gameDifficultyLevel = 2;
            break;
        case 6:
            options.nightmare = 1;
            options.alwaysDither = 1;
            options.darkvision = 1;
            options.weather = 0;
            options.maxHP = 1;
            options.gameDifficultyLevel = 0xFFFFFFFF;
            break;
        default:
            break;
        }
        ctx.SetInputs("game play fixture " + std::to_string(fixture));
        PanelRun original = RunOriginal(ctx, kUpdateGamePlayPanel, options, plan);
        PanelRun ours = RunOurs(kUpdateGamePlayPanel, options, plan);
        ctx.CountInputs(1);
        CompareRuns(ctx, original, ours);
    }
}

// ---------------------------------------------------------------------------
// UpdateFeedbackPanel: controls 8/9 the feedback sliders, 10..15 the effect
// text buttons, 29 the scrollbar.

std::vector<ControlPlan> FeedbackControls()
{
    return { { 8, 0, ControlKind::slider }, { 9, 0, ControlKind::slider }, { 10, 0, ControlKind::button3 },
        { 11, 0, ControlKind::button3 }, { 12, 0, ControlKind::button3 }, { 13, 0, ControlKind::button3 },
        { 14, 0, ControlKind::button3 }, { 15, 0, ControlKind::button3 }, { 29, 0, ControlKind::other } };
}

void UpdateFeedbackPanelCase(CaseContext& ctx)
{
    // The two feedback sliders and the effect-text bit mask, including the
    // levels past each slider's knob count.
    for (int fixture = 0; fixture < 5; ++fixture) {
        OptionsSpec options;
        PanelPlan plan;
        plan.id = 9;
        plan.controls = FeedbackControls();
        plan.controls[0].jumpCount = options.jumpCountGui;
        plan.controls[1].jumpCount = options.jumpCountLocator;
        switch (fixture) {
        case 1:
            options.guiFeedback = 1;
            options.locatorFeedback = 1;
            options.effectText = 0;
            break;
        case 2:
            options.guiFeedback = 4;
            options.locatorFeedback = 4;
            options.effectText = 0x7F;
            break;
        case 3:
            options.guiFeedback = 0;
            options.locatorFeedback = 9;
            options.effectText = 0xFF;
            break;
        case 4:
            options.effectText = 0x10;
            plan.controls[0].jumpCount = 5;
            plan.controls[1].jumpCount = 0;
            break;
        default:
            break;
        }
        ctx.SetInputs("feedback fixture " + std::to_string(fixture));
        PanelRun original = RunOriginal(ctx, kUpdateFeedbackPanel, options, plan);
        PanelRun ours = RunOurs(kUpdateFeedbackPanel, options, plan);
        ctx.CountInputs(1);
        CompareRuns(ctx, original, ours);
    }
}

// ---------------------------------------------------------------------------
// OnKeyDown: the keymap loop's advance (an unbound key returns), TAB's
// ForceToolTip, and ESCAPE's handoff to the world.

struct KeyPlan {
    int16_t key;
    const char* what;
};

std::string ShowKey(const void* selected, const void* world, int32_t tooltips)
{
    char text[128];
    std::snprintf(text, sizeof(text), "select %s tooltips %d",
        selected == nullptr ? "none" : selected == world ? "world"
                                                         : "other",
        tooltips);
    return text;
}

std::string RunOursKey(const KeyPlan& plan)
{
    InitVtables();
    static std::unique_ptr<unsigned char[]> chitinStorage;
    static std::unique_ptr<unsigned char[]> gameStorage;
    static std::unique_ptr<unsigned char[]> screenStorage;
    static std::unique_ptr<unsigned char[]> worldStorage;
    chitinStorage.reset(new unsigned char[sizeof(CBaldurChitin)]());
    gameStorage.reset(new unsigned char[sizeof(CInfGame)]());
    screenStorage.reset(new unsigned char[sizeof(CScreenOptions)]());
    worldStorage.reset(new unsigned char[sizeof(CScreenWorld)]());
    auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.get());
    auto* game = reinterpret_cast<CInfGame*>(gameStorage.get());
    auto* screen = reinterpret_cast<CScreenOptions*>(screenStorage.get());
    auto* world = reinterpret_cast<CScreenWorld*>(worldStorage.get());
    chitin->m_pObjectGame = game;
    chitin->pActiveEngine = reinterpret_cast<CWarp*>(world);
    chitin->m_pEngineWorld = world;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    g_pBaldurChitin = chitin;
    new (&screen->m_cUIManager.m_lPanels) CTypedPtrList<CPtrList, CUIPanel*>();
    new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
    screen->m_cUIManager.m_bInitialized = TRUE;
    *reinterpret_cast<void***>(screen) = g_screenVtable;
    screen->m_pVirtualKeysFlags[0] = static_cast<BYTE>(plan.key);
    screen->m_bCtrlKeyDown = 0;
    game->m_cOptions.m_nTooltips = 42;
    g_selectedEngine = nullptr;
    screen->CScreenOptions::OnKeyDown(1);
    return ShowKey(g_selectedEngine, world, static_cast<int32_t>(screen->m_cUIManager.field_1C));
}

std::string RunOriginalKey(CaseContext& ctx, const KeyPlan& plan)
{
    InitVtables();
    std::string result;
    ctx.CallOriginal([&] {
        auto* chitin = OriginalBlock(kChitinSize);
        auto* game = OriginalBlock(kGameSize);
        auto* screen = OriginalBlock(kScreenSize);
        auto* world = OriginalBlock(0x1400);
        Write32(chitin, kChitinGame, Address(game));
        Write32(chitin, kChitinActive, Address(world));
        Write32(chitin, kChitinWorld, Address(world));
        Write32(game, kGameOptions + kOptTooltips, 42);
        const uint32_t chitinAddress = Address(chitin);
        std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
        std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
        uint8_t* manager = screen + kScreenUIManager;
        reinterpret_cast<ListCtorFn>(kListCtor)(manager + kManagerPanels, nullptr, 10);
        reinterpret_cast<ListCtorFn>(kListCtor)(screen + kScreenPopupStack, nullptr, 10);
        // The ctor leaves the head slot holding whatever MFC's CList keeps
        // there; the exe reads the head at the list's first dword, so clear the
        // list's own words to make it empty for sure.
        std::memset(screen + kScreenPopupStack, 0, 0x14);
        Write32(manager, kManagerInitialized, 1);
        *reinterpret_cast<void***>(screen) = g_screenVtable;
        screen[kScreenVirtualKeys + 0] = static_cast<uint8_t>(plan.key);
        screen[kScreenCtrlKey] = 0;
        g_selectedEngine = nullptr;
        std::fflush(stderr);
        reinterpret_cast<OnKeyDownFn>(kOnKeyDown)(screen, nullptr, 1);
        result = ShowKey(g_selectedEngine, world, static_cast<int32_t>(Read32(manager, 0x1C)));
    });
    return result;
}

void OnKeyDownCase(CaseContext& ctx)
{
    const KeyPlan plans[] = {
        { 27, "Escape with nothing open" },
        { 13, "Enter with nothing open" },
        { 0x41, "an unbound key" },
        { 9, "TAB" },
    };
    for (const KeyPlan& plan : plans) {
        ctx.SetInputs(plan.what);
        std::string original = RunOriginalKey(ctx, plan);
        std::string ours = RunOursKey(plan);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, ours);
    }
}

// ---------------------------------------------------------------------------
// Wall-attack batch: the five options rows that previously stopped at
// UpdateHelp/DisplayString or the CUIControlButton base constructor. Their
// heavy callees (the TLK fetch, text display, sound, fonts, options help and
// base button/3-state paths) are patched to recording stubs on both sides;
// the options state, control flags and the recorded call sequence are
// compared.

volatile int g_optProbeSink;
std::vector<std::string> g_optLog;
void* g_optScreen = nullptr;
void* g_optGame = nullptr;
void* g_optPanel = nullptr;
void* g_optControl = nullptr;
void* g_optText = nullptr;
void* g_optManager = nullptr;
void* g_optVidMode = nullptr;
void* g_optMessage = nullptr;
void* g_optFontRealms = nullptr;
void* g_optFontStnSml = nullptr;

constexpr uintptr_t kOptOrigUpdateHelp = 0x657360;
constexpr uintptr_t kOptOrigUpdatePopupPanel = 0x655440;
constexpr uintptr_t kOptOrigClick3State = 0x4D5B00;
constexpr uintptr_t kOptOrigSetSelected = 0x4D5AE0;
constexpr uintptr_t kOptOrigResetErrorPanel = 0x6551F0;
constexpr uintptr_t kOptOrigSelectionClick = 0x6575A0;
constexpr uintptr_t kOptOrigRadioClick = 0x657D80;
constexpr uintptr_t kOptOrigSliderThumb = 0x6580B0;
constexpr uintptr_t kOptOrigGameCommandCtor = 0x658760;
constexpr uintptr_t kOptOrigTlkFetch = 0x7941D0;
constexpr uintptr_t kOptOrigRemoveAll = 0x4E2B50;
constexpr uintptr_t kOptOrigUpdateText = 0x427C20;
constexpr uintptr_t kOptOrigSoundSetChannel = 0x7AA4B0;
constexpr uintptr_t kOptOrigSoundSetFireForget = 0x7A8F60;
constexpr uintptr_t kOptOrigSoundPlay = 0x7A9B10;
constexpr uintptr_t kOptOrigCvidUnload = 0x7A0880;
constexpr uintptr_t kOptOrigCvidRegister = 0x7A05A0;
constexpr uintptr_t kOptOrigApplyVolume = 0x5C0EA0;
constexpr uintptr_t kOptOrigDisplayTextRef = 0x43E0E0;
constexpr uintptr_t kOptOrigSendFull = 0x42B2B0;
constexpr uintptr_t kOptOrigInvalidate = 0x4D45E0;
constexpr uintptr_t kOptOrigBaseButtonCtor = 0x4D47D0;
constexpr uintptr_t kOptOrigButtonSetText = 0x4D58A0;
constexpr uintptr_t kOptOrigTranslucent = 0x8BAC8C;
constexpr uintptr_t kOptOrigAreaByte = 0x8D2138;
constexpr uintptr_t kOptOrigAreaDword = 0x8D212C;
constexpr size_t kOptChitinOptions = 0x1C78;
constexpr size_t kOptChitinMessage = 0x4888;
constexpr size_t kOptChitinActive = 0x3C4;
constexpr size_t kOptScreenOptions = 0x30;
constexpr size_t kOptPanelManager = 0;
constexpr size_t kOptPanelId = 0x20;
constexpr size_t kOptControlPanel = 0x6;
constexpr size_t kOptControlId = 0xA;
constexpr size_t kOptControlSelected = 0x66A;
constexpr size_t kOptSliderJumpCount = 0x1F2;
constexpr size_t kOptSliderValue = 0x208;
constexpr size_t kOptGameOptions = 0x43EA;
constexpr size_t kOptGameDifficultyLevel = 0x4BD8;
constexpr size_t kOptOptionsBytes = 0xDE;
constexpr size_t kOptScreenErrorTextId = 0x450;
constexpr size_t kOptScreenNumErrorButtons = 0x458;
constexpr size_t kOptScreenErrorButtonText = 0x45C;
constexpr size_t kOptScreenFontRealms = 0x490;
constexpr size_t kOptScreenFontStnSml = 0x990;
constexpr size_t kOptOrgMgrCritical = 0x36;
constexpr size_t kOptOrgMgrCriticalCs = 0x3E;
constexpr size_t kOptOrigBrightOffset = 0xA8;
constexpr size_t kOptOrigGammaOffset = 0xA9;

std::string OptNum(long long value) { return std::to_string(value); }

void OptAdd(const std::string& text) { g_optLog.push_back(text); }

uint32_t OptPanelId(const void* panel)
{
    uint32_t id = 0;
    if (panel != nullptr) {
        std::memcpy(&id, static_cast<const uint8_t*>(panel) + kOptPanelId, 4);
    }
    return id;
}

uint32_t OptControlId(const void* control)
{
    uint32_t id = 0;
    if (control != nullptr) {
        std::memcpy(&id, static_cast<const uint8_t*>(control) + kOptControlId, 4);
    }
    return id;
}

uint32_t OptControlPanelId(const void* control)
{
    uint32_t panelAddress = 0;
    if (control != nullptr) {
        std::memcpy(&panelAddress, static_cast<const uint8_t*>(control) + kOptControlPanel, 4);
    }
    return OptPanelId(reinterpret_cast<const void*>(static_cast<uintptr_t>(panelAddress)));
}

std::string OptCString(const void* cString)
{
    if (cString == nullptr) {
        return "<null>";
    }
    const char* chars = *reinterpret_cast<const char* const*>(cString);
    return chars != nullptr ? std::string(chars) : "<null>";
}

void OptWrite16(uint8_t* at, size_t offset, uint16_t value) { std::memcpy(at + offset, &value, 2); }
uint16_t OptRead16(const uint8_t* at, size_t offset)
{
    uint16_t value = 0;
    std::memcpy(&value, at + offset, 2);
    return value;
}

std::string OptHex(const uint8_t* bytes, size_t count)
{
    static const char digits[] = "0123456789ABCDEF";
    std::string out;
    out.reserve(count * 2);
    for (size_t i = 0; i < count; i++) {
        out.push_back(digits[bytes[i] >> 4]);
        out.push_back(digits[bytes[i] & 0xF]);
    }
    return out;
}

void OptCompareLog(CaseContext& ctx, const std::vector<std::string>& original, const std::vector<std::string>& ours)
{
    oracle::Compare(ctx, static_cast<int32_t>(original.size()), static_cast<int32_t>(ours.size()));
    const size_t count = original.size() < ours.size() ? original.size() : ours.size();
    for (size_t i = 0; i < count; i++) {
        oracle::Compare(ctx, original[i], ours[i]);
    }
}

struct OptOurReset {
    CChitin* chitin = g_pChitin;
    CBaldurChitin* baldur = g_pBaldurChitin;
    BOOL shadows = CVidCell::TRANSLUCENT_SHADOWS_ON;
    INT areaDword = CGameArea::dword_8D212C;
    BOOLEAN areaByte = CGameArea::byte_8D2138;
    ~OptOurReset()
    {
        g_pChitin = chitin;
        g_pBaldurChitin = baldur;
        CVidCell::TRANSLUCENT_SHADOWS_ON = shadows;
        CGameArea::dword_8D212C = areaDword;
        CGameArea::byte_8D2138 = areaByte;
    }
};

// -- recorders --------------------------------------------------------------

void* __fastcall OptNeutralStub(void*, void*) { return nullptr; }

void __fastcall OptRecordInvalidate(void* self, void* edx, const void* rect)
{
    (void)edx;
    OptAdd(std::string("invalidate self=") + (self == g_optManager ? "1" : "0") + " rect="
        + (rect == nullptr ? "null" : "nonnull"));
}

void __fastcall OptRecordButtonText(void* self, void* edx, const void* text)
{
    (void)edx;
    OptAdd("setText id=" + OptNum(OptControlId(self)) + " text=" + OptCString(text));
}

void** OptControlVtable()
{
    static void* slots[0x80 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&OptNeutralStub);
        }
        slots[0x74 / 4] = reinterpret_cast<void*>(&OptRecordButtonText);
        slots[0x50 / 4] = reinterpret_cast<void*>(&OptRecordInvalidate);
        initialized = true;
    }
    return slots;
}

void __fastcall OptRecordUpdateHelp(void*, void*, DWORD panelId, DWORD textId, DWORD strId)
{
    OptAdd("help panel=" + OptNum(panelId) + " text=" + OptNum(textId) + " str=" + OptNum(strId));
}

void __fastcall OptRecordUpdatePopupPanel(void*, void*, DWORD panelId, DWORD initial)
{
    OptAdd("popup panel=" + OptNum(panelId) + " initial=" + OptNum(initial));
}

void __fastcall OptRecord3StateClick(void* self, void* edx, int32_t x, int32_t y)
{
    (void)edx;
    (void)x;
    (void)y;
    const uint32_t selected = Field(self, kOptControlSelected);
    OptAdd("click3State id=" + OptNum(OptControlId(self)) + " selected=" + OptNum(selected));
    Write32(static_cast<uint8_t*>(self), kOptControlSelected, selected == 0 ? 1 : 0);
}

void __fastcall OptRecordSetSelected(void* self, void* edx, int32_t value)
{
    (void)edx;
    OptAdd("setSelected panel=" + OptNum(OptControlPanelId(self)) + " id=" + OptNum(OptControlId(self))
        + " value=" + OptNum(value));
    Write32(static_cast<uint8_t*>(self), kOptControlSelected, value != 0 ? 1 : 0);
}

uint8_t __fastcall OptRecordTlkFetch(void*, void*, DWORD id, void*)
{
    OptAdd("fetch id=" + OptNum(id));
    return 1;
}

void __fastcall OptRecordRemoveAll(void* self, void* edx)
{
    (void)edx;
    OptAdd(std::string("removeAll self=") + (self == g_optText ? "1" : "0"));
}

void OptLogText(void* pText, const char* format, va_list args)
{
    char buffer[256];
    buffer[0] = '\0';
    if (format != nullptr) {
        std::vsnprintf(buffer, sizeof(buffer), format, args);
    }
    OptAdd(std::string("text self=") + (pText == g_optText ? "1" : "0") + " s=" + buffer);
}

void __cdecl OptRecordUpdateTextOurs(void* pText, const char* format, ...)
{
    va_list args;
    va_start(args, format);
    OptLogText(pText, format, args);
    va_end(args);
}

void __cdecl OptRecordUpdateTextOriginal(void* self, void* pText, const char* format, ...)
{
    (void)self;
    va_list args;
    va_start(args, format);
    OptLogText(pText, format, args);
    va_end(args);
}

int32_t __fastcall OptRecordSoundSetChannel(void*, void*, int32_t channel, uintptr_t area)
{
    OptAdd("soundChannel channel=" + OptNum(channel) + " area=" + OptNum(static_cast<long long>(area)));
    return 0;
}

int32_t __fastcall OptRecordSoundSetFireForget(void*, void*, int32_t value)
{
    OptAdd("soundFireForget value=" + OptNum(value));
    return 0;
}

int32_t __fastcall OptRecordSoundPlay(void*, void*, int32_t replay)
{
    OptAdd("soundPlay replay=" + OptNum(replay));
    return 0;
}

void __fastcall OptRecordCvidUnload(void* self, void* edx)
{
    (void)edx;
    OptAdd(std::string("fontUnload ") + (self == g_optFontRealms ? "realms" : self == g_optFontStnSml ? "stnSml"
                                                                                                      : "other"));
}

int32_t __fastcall OptRecordCvidRegister(void* self, void* edx)
{
    (void)edx;
    OptAdd(std::string("fontRegister ") + (self == g_optFontRealms ? "realms" : self == g_optFontStnSml ? "stnSml"
                                                                                                        : "other"));
    return 0;
}

void __fastcall OptRecordApplyVolume(void* self, void* edx, int32_t argument)
{
    (void)edx;
    OptAdd(std::string("applyVolume self=") + (self == g_optGame ? "1" : "0") + " arg=" + OptNum(argument));
}

int32_t __fastcall OptRecordDisplayTextRef(void* self, void* edx, STRREF name, STRREF text, uint32_t nameColor,
    uint32_t textColor, int32_t marker, int32_t caller, int32_t target)
{
    (void)edx;
    OptAdd(std::string("displayTextRef self=") + (self == g_optMessage ? "1" : "0") + " name=" + OptNum(name)
        + " text=" + OptNum(text) + " colors=" + OptNum(nameColor) + "," + OptNum(textColor) + " marker="
        + OptNum(marker) + " caller=" + OptNum(caller) + " target=" + OptNum(target));
    return 1;
}

int32_t __fastcall OptRecordSendFull(void* self, void* edx, const void* text)
{
    (void)edx;
    OptAdd(std::string("sendFull self=") + (self == g_optMessage ? "1" : "0") + " text=" + OptCString(text));
    return 1;
}

void* __fastcall OptRecordBaseButtonCtor(void* self, void* edx, void* panel, void* controlInfo, uint32_t mouse,
    uint32_t a5)
{
    (void)edx;
    uint32_t id = 0;
    if (controlInfo != nullptr) {
        std::memcpy(&id, controlInfo, 4);
    }
    OptAdd("baseCtor panel=" + OptNum(OptPanelId(panel)) + " id=" + OptNum(id) + " mouse=" + OptNum(mouse)
        + " a5=" + OptNum(a5));
    Write32(static_cast<uint8_t*>(self), kOptControlPanel, Address(panel));
    Write32(static_cast<uint8_t*>(self), kOptControlId, id);
    return self;
}

void __fastcall OptRecordButtonSetText(void* self, void* edx, const void* text)
{
    (void)edx;
    OptAdd("buttonSetText id=" + OptNum(OptControlId(self)) + " text=" + OptCString(text));
}

// -- probes (addresses of our port's functions) ------------------------------

__declspec(noinline) void OptProbeUpdateText(CUIControlTextDisplay* pText, const char* format)
{
    CBaldurEngine::UpdateText(pText, format, "x");
    g_optProbeSink = 1;
}

__declspec(noinline) void OptProbeUpdateHelp(CScreenOptions* self, DWORD panelId, DWORD textId, DWORD strId)
{
    self->UpdateHelp(panelId, textId, strId);
    g_optProbeSink = 2;
}

__declspec(noinline) void OptProbeUpdatePopupPanel(CScreenOptions* self, DWORD panelId, BOOLEAN initial)
{
    self->UpdatePopupPanel(panelId, initial);
    g_optProbeSink = 3;
}

__declspec(noinline) void OptProbe3StateClick(CUIControlButton3State* self, int32_t x, int32_t y)
{
    self->CUIControlButton3State::OnLButtonClick(CPoint(x, y));
    g_optProbeSink = 4;
}

__declspec(noinline) void OptProbeSetSelected(CUIControlButton3State* self, int32_t value)
{
    self->SetSelected(value);
    g_optProbeSink = 5;
}

__declspec(noinline) int32_t OptProbeTlkFetch(CTlkTable* self, DWORD id, STR_RES* strRes)
{
    const int32_t result = self->Fetch(id, *strRes);
    g_optProbeSink = 6;
    return result;
}

__declspec(noinline) void OptProbeRemoveAll(CUIControlTextDisplay* self)
{
    self->RemoveAll();
    g_optProbeSink = 7;
}

__declspec(noinline) int32_t OptProbeSoundSetChannel(CSound* self, int32_t channel, uintptr_t area)
{
    const int32_t result = self->SetChannel(channel, area);
    g_optProbeSink = 10;
    return result;
}

__declspec(noinline) int32_t OptProbeSoundSetFireForget(CSound* self, int32_t value)
{
    const int32_t result = self->SetFireForget(value != 0);
    g_optProbeSink = 11;
    return result;
}

__declspec(noinline) int32_t OptProbeSoundPlay(CSound* self, int32_t replay)
{
    const int32_t result = self->Play(replay != 0);
    g_optProbeSink = 12;
    return result;
}

__declspec(noinline) void OptProbeCvidUnload(CVidFont* self)
{
    self->Unload();
    g_optProbeSink = 13;
}

__declspec(noinline) int32_t OptProbeCvidRegister(CVidFont* self)
{
    const int32_t result = self->RegisterFont();
    g_optProbeSink = 14;
    return result;
}

__declspec(noinline) void OptProbeApplyVolume(CInfGame* self, BOOLEAN argument)
{
    self->ApplyVolumeSliders(argument);
    g_optProbeSink = 15;
}

__declspec(noinline) int32_t OptProbeDisplayTextRef(CBaldurMessage* self, STRREF name, STRREF text,
    COLORREF nameColor, COLORREF textColor, LONG marker, LONG caller, LONG target)
{
    const int32_t result = self->DisplayTextRef(name, text, nameColor, textColor, marker, caller, target);
    g_optProbeSink = 16;
    return result;
}

__declspec(noinline) int32_t OptProbeSendFull(CBaldurMessage* self, const CString& text)
{
    const int32_t result = self->SendFullSettingsToClients(text);
    g_optProbeSink = 17;
    return result;
}

__declspec(noinline) void OptProbeInvalidate(CUIManager* self, const CRect* rect)
{
    self->InvalidateRect(rect);
    g_optProbeSink = 18;
}

__declspec(noinline) void* OptProbeBaseButtonCtor(void* storage, CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo,
    BYTE mouseButtons, unsigned char a5)
{
    void* result = new (storage) CUIControlButton(panel, controlInfo, mouseButtons, a5);
    g_optProbeSink = 19;
    return result;
}

__declspec(noinline) void OptProbeButtonSetText(CUIControlButton* self, const CString& text)
{
    self->CUIControlButton::SetText(text);
    g_optProbeSink = 20;
}

uintptr_t OptOurAddress(const void* probe) { return oracle_test::ResolveProbeCall(probe); }

// -- option byte fixtures ----------------------------------------------------

std::string OptOptionBytesOurs(const CInfGame* game)
{
    return OptHex(reinterpret_cast<const uint8_t*>(&game->m_cOptions), kOptOptionsBytes);
}

std::string OptOptionBytesOriginal(const uint8_t* game)
{
    return OptHex(game + kOptGameOptions, kOptOptionsBytes);
}

// -- panels and controls -----------------------------------------------------

uint8_t* OptMakePanelOriginal(uint32_t id, void* manager, const std::vector<uint32_t>& controlIds,
    std::vector<std::pair<uint32_t, uint8_t*>>* outControls = nullptr)
{
    uint8_t* panel = OriginalBlock(0x200);
    if (manager != nullptr) {
        Write32(panel, kOptPanelManager, Address(manager));
    }
    Write32(panel, kOptPanelId, id);
    if (!controlIds.empty()) {
        reinterpret_cast<ListCtorFn>(kListCtor)(panel + 4, nullptr, 10);
        for (uint32_t controlId : controlIds) {
            uint8_t* control = OriginalBlock(0x700);
            *reinterpret_cast<void***>(control) = OptControlVtable();
            Write32(control, kOptControlPanel, Address(panel));
            Write32(control, kOptControlId, controlId);
            reinterpret_cast<AddTailFn>(kAddTail)(panel + 4, nullptr, control);
            if (outControls != nullptr) {
                outControls->push_back({ controlId, control });
            }
        }
    }
    return panel;
}

CUIPanel* OptMakePanelOurs(uint32_t id, CUIManager* manager, const std::vector<uint32_t>& controlIds,
    std::vector<std::pair<uint32_t, uint8_t*>>* outControls = nullptr)
{
    auto* storage = new uint8_t[0x200]();
    auto* panel = reinterpret_cast<CUIPanel*>(storage);
    new (&panel->m_lControls) CTypedPtrList<CPtrList, CUIControlBase*>();
    panel->m_pManager = manager;
    panel->m_nID = id;
    for (uint32_t controlId : controlIds) {
        auto* control = new uint8_t[0x700]();
        *reinterpret_cast<void***>(control) = OptControlVtable();
        Write32(control, kOptControlPanel, Address(storage));
        Write32(control, kOptControlId, controlId);
        panel->m_lControls.AddTail(reinterpret_cast<CUIControlBase*>(control));
        if (outControls != nullptr) {
            outControls->push_back({ controlId, control });
        }
    }
    return panel;
}

uint8_t* OptMakeButtonOriginal(uint8_t* panel, uint32_t id, int selected)
{
    uint8_t* control = OriginalBlock(0x700);
    *reinterpret_cast<void***>(control) = OptControlVtable();
    Write32(control, kOptControlPanel, Address(panel));
    Write32(control, kOptControlId, id);
    Write32(control, kOptControlSelected, selected != 0 ? 1 : 0);
    return control;
}

uint8_t* OptMakeButtonOurs(uint8_t* panel, uint32_t id, int selected)
{
    auto* control = new uint8_t[0x700]();
    *reinterpret_cast<void***>(control) = OptControlVtable();
    Write32(control, kOptControlPanel, Address(panel));
    Write32(control, kOptControlId, id);
    Write32(control, kOptControlSelected, selected != 0 ? 1 : 0);
    return control;
}

uint8_t* OptMakeSliderControl(uint8_t* panel, uint32_t id, int16_t value, int16_t knobs, bool originalSide)
{
    auto* control = originalSide ? OriginalBlock(0x300) : new uint8_t[0x300]();
    *reinterpret_cast<void***>(control) = OptControlVtable();
    if (originalSide) {
        Write32(control, kOptControlPanel, Address(panel));
        Write32(control, kOptControlId, id);
        OptWrite16(control, kOptSliderValue, static_cast<uint16_t>(value));
        OptWrite16(control, kOptSliderJumpCount, static_cast<uint16_t>(knobs));
    } else {
        auto* slider = reinterpret_cast<CUIControlSliderOptionsSlider*>(control);
        slider->m_pPanel = reinterpret_cast<CUIPanel*>(panel);
        slider->m_nID = id;
        slider->m_nValue = value;
        slider->m_nKnobJumpCount = knobs;
    }
    return control;
}

// ---------------------------------------------------------------------------
// 0x6551F0 CScreenOptions::ResetErrorPanel

void OptResetErrorPanelCase(CaseContext& ctx)
{
    struct Arm {
        DWORD panelId;
        DWORD errorTextId;
        int32_t buttonText[3];
    };
    const Arm arms[] = {
        { 3, 5000, { 7001, 7002, 7003 } },
        { 4, 123, { 7101, 7102, 7103 } },
        { 5, 0xFFFFFFFFu, { 7201, 7202, 7203 } },
        { 50, 0, { 7301, 7302, 7303 } },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs("panel " + OptNum(arm.panelId) + ", error text " + OptNum(arm.errorTextId));
        int32_t originalButtons = 0;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(kChitinSize);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            Write32(chitin, kChitinGame, Address(game));
            Write32(chitin, kOptChitinOptions, Address(screen));
            const uint32_t chitinAddress = Address(chitin);
            std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
            std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
            uint8_t* text = OriginalBlock(0xB00);
            *reinterpret_cast<void***>(text) = OptControlVtable();
            Write32(text, kOptControlId, 3);
            uint8_t* buttons[3] = { OriginalBlock(0x700), OriginalBlock(0x700), OriginalBlock(0x700) };
            for (int i = 0; i < 3; i++) {
                *reinterpret_cast<void***>(buttons[i]) = OptControlVtable();
                Write32(buttons[i], kOptControlId, static_cast<uint32_t>(i));
            }
            uint8_t* panel = OptMakePanelOriginal(arm.panelId, nullptr, {}, nullptr);
            reinterpret_cast<ListCtorFn>(kListCtor)(panel + 4, nullptr, 10);
            reinterpret_cast<AddTailFn>(kAddTail)(panel + 4, nullptr, text);
            for (int i = 0; i < 3; i++) {
                Write32(buttons[i], kOptControlPanel, Address(panel));
                reinterpret_cast<AddTailFn>(kAddTail)(panel + 4, nullptr, buttons[i]);
            }
            Write32(screen, kOptScreenErrorTextId, arm.errorTextId);
            for (int i = 0; i < 3; i++) {
                Write32(screen, kOptScreenErrorButtonText + static_cast<size_t>(i) * 4, arm.buttonText[i]);
            }
            Write32(screen, kOptScreenNumErrorButtons, 0x55);
            g_optText = text;
            g_optScreen = screen;
            g_optGame = game;
            g_optPanel = panel;
            g_optLog.clear();
            {
                oracle_test::EntryPatch fetchPatch(kOptOrigTlkFetch,
                    reinterpret_cast<const void*>(&OptRecordTlkFetch));
                oracle_test::EntryPatch removePatch(kOptOrigRemoveAll,
                    reinterpret_cast<const void*>(&OptRecordRemoveAll));
                oracle_test::EntryPatch textPatch(kOptOrigUpdateText,
                    reinterpret_cast<const void*>(&OptRecordUpdateTextOriginal));
                oracle_test::EntryPatch soundChannelPatch(kOptOrigSoundSetChannel,
                    reinterpret_cast<const void*>(&OptRecordSoundSetChannel));
                oracle_test::EntryPatch soundFirePatch(kOptOrigSoundSetFireForget,
                    reinterpret_cast<const void*>(&OptRecordSoundSetFireForget));
                oracle_test::EntryPatch soundPlayPatch(kOptOrigSoundPlay,
                    reinterpret_cast<const void*>(&OptRecordSoundPlay));
                reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(kOptOrigResetErrorPanel)(
                    screen, nullptr, panel);
            }
            originalButtons = static_cast<int32_t>(Field(screen, kOptScreenNumErrorButtons));
            originalLog = g_optLog;
        });

        OptOurReset reset;
        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        auto* screen = reinterpret_cast<CScreenOptions*>(new uint8_t[sizeof(CScreenOptions)]());
        chitin->m_pObjectGame = game;
        chitin->m_pEngineOptions = screen;
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        uint8_t* text = new uint8_t[0xB00]();
        *reinterpret_cast<void***>(text) = OptControlVtable();
        Write32(text, kOptControlId, 3);
        uint8_t* buttons[3] = { new uint8_t[0x700](), new uint8_t[0x700](), new uint8_t[0x700]() };
        for (int i = 0; i < 3; i++) {
            *reinterpret_cast<void***>(buttons[i]) = OptControlVtable();
            Write32(buttons[i], kOptControlId, static_cast<uint32_t>(i));
        }
        CUIPanel* panel = OptMakePanelOurs(arm.panelId, nullptr, {}, nullptr);
        panel->m_lControls.AddTail(reinterpret_cast<CUIControlBase*>(text));
        for (int i = 0; i < 3; i++) {
            Write32(buttons[i], kOptControlPanel, Address(panel));
            panel->m_lControls.AddTail(reinterpret_cast<CUIControlBase*>(buttons[i]));
        }
        screen->m_dwErrorTextId = arm.errorTextId;
        for (int i = 0; i < 3; i++) {
            screen->m_strErrorButtonText[i] = arm.buttonText[i];
        }
        screen->m_nNumErrorButtons = 0x55;
        g_optText = text;
        g_optScreen = screen;
        g_optGame = game;
        g_optPanel = panel;
        g_optLog.clear();
        {
            oracle_test::EntryPatch fetchPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeTlkFetch)),
                reinterpret_cast<const void*>(&OptRecordTlkFetch));
            oracle_test::EntryPatch removePatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeRemoveAll)),
                reinterpret_cast<const void*>(&OptRecordRemoveAll));
            oracle_test::EntryPatch textPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeUpdateText)),
                reinterpret_cast<const void*>(&OptRecordUpdateTextOurs));
            oracle_test::EntryPatch soundChannelPatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeSoundSetChannel)),
                reinterpret_cast<const void*>(&OptRecordSoundSetChannel));
            oracle_test::EntryPatch soundFirePatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeSoundSetFireForget)),
                reinterpret_cast<const void*>(&OptRecordSoundSetFireForget));
            oracle_test::EntryPatch soundPlayPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeSoundPlay)),
                reinterpret_cast<const void*>(&OptRecordSoundPlay));
            screen->ResetErrorPanel(panel);
        }
        const int32_t ourButtons = screen->m_nNumErrorButtons;
        const std::vector<std::string> ourLog = g_optLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalButtons, ourButtons);
        OptCompareLog(ctx, originalLog, ourLog);
    }
}

// ---------------------------------------------------------------------------
// 0x6575A0 CUIControlButtonOptionsSelection::OnLButtonClick

void OptFillSelectionOptions(uint8_t* opt, uint32_t goreOption, bool initialSelected)
{
    std::memset(opt, 0, kOptOptionsBytes);
    const uint32_t sel = initialSelected ? 1u : 0u;
    Write32(opt, 0x00, sel);
    Write32(opt, 0x04, goreOption);
    Write32(opt, 0x08, 28);
    Write32(opt, 0x0C, sel);
    Write32(opt, 0x10, 2);
    Write32(opt, 0x14, 3);
    Write32(opt, 0x18, 11);
    Write32(opt, 0x1C, 22);
    Write32(opt, 0x20, 33);
    Write32(opt, 0x24, 44);
    Write32(opt, 0x28, 55);
    Write32(opt, 0x2C, sel);
    Write32(opt, 0x34, sel);
    Write32(opt, 0x40, 42);
    Write32(opt, 0x48, 2);
    Write32(opt, 0x4C, 1);
    Write32(opt, 0x50, sel);
    Write32(opt, 0x54, 84);
    Write32(opt, 0x58, initialSelected ? 0x3Fu : 0u);
    Write32(opt, 0x60, sel);
    Write32(opt, 0x64, initialSelected ? 0x7FFu : 0u);
    Write32(opt, 0x68, sel);
    Write32(opt, 0x6C, 3);
    Write32(opt, 0x70, 0);
    Write32(opt, 0x74, 0);
    Write32(opt, 0x78, sel);
    Write32(opt, 0x80, sel);
    Write32(opt, 0x88, sel);
    Write32(opt, 0xA0, sel);
    Write32(opt, 0xA4, sel);
}

void OptSelectionClickCase(CaseContext& ctx)
{
    struct Entry {
        DWORD panel;
        DWORD control;
    };
    const Entry entries[] = {
        { 6, 9 },
        { 6, 40 },
        { 6, 41 },
        { 6, 42 },
        { 6, 51 },
        { 6, 56 },
        { 6, 57 },
        { 7, 26 },
        { 8, 14 },
        { 8, 19 },
        { 8, 42 },
        { 8, 47 },
        { 8, 50 },
        { 9, 10 },
        { 9, 11 },
        { 9, 12 },
        { 9, 13 },
        { 9, 14 },
        { 9, 15 },
        { 10, 1 },
        { 10, 2 },
        { 10, 3 },
        { 10, 4 },
        { 10, 5 },
        { 10, 13 },
        { 10, 25 },
        { 10, 26 },
        { 10, 30 },
        { 10, 33 },
        { 10, 36 },
    };
    for (const Entry& entry : entries) {
        for (int selected = 0; selected <= 1; selected++) {
            const uint32_t goreOption = entry.panel == 8 && entry.control == 19 ? (selected == 0 ? 0u : 1u) : 1u;
            ctx.SetInputs("panel " + OptNum(entry.panel) + ", control " + OptNum(entry.control) + ", selected "
                + OptNum(selected) + ", gore option " + OptNum(goreOption));

            std::string originalOptions;
            int32_t originalSelected = 0;
            int32_t originalShadows = 0;
            std::vector<std::string> originalLog;
            ctx.CallOriginal([&] {
                uint8_t* chitin = OriginalBlock(kChitinSize);
                uint8_t* game = OriginalBlock(kGameSize);
                uint8_t* screen = OriginalBlock(kScreenSize);
                Write32(chitin, kChitinGame, Address(game));
                Write32(chitin, kOptChitinOptions, Address(screen));
                const uint32_t chitinAddress = Address(chitin);
                std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
                std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
                OptFillSelectionOptions(game + kOptGameOptions, goreOption, selected != 0);
                Write32(reinterpret_cast<uint8_t*>(kOptOrigTranslucent), 0, selected != 0 ? 1u : 0u);
                uint8_t* panel = OptMakePanelOriginal(entry.panel, nullptr, {}, nullptr);
                uint8_t* control = OptMakeButtonOriginal(panel, entry.control, selected);
                g_optScreen = screen;
                g_optGame = game;
                g_optPanel = panel;
                g_optControl = control;
                g_optLog.clear();
                {
                    oracle_test::EntryPatch helpPatch(kOptOrigUpdateHelp,
                        reinterpret_cast<const void*>(&OptRecordUpdateHelp));
                    oracle_test::EntryPatch popupPatch(kOptOrigUpdatePopupPanel,
                        reinterpret_cast<const void*>(&OptRecordUpdatePopupPanel));
                    oracle_test::EntryPatch clickPatch(kOptOrigClick3State,
                        reinterpret_cast<const void*>(&OptRecord3StateClick));
                    reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOptOrigSelectionClick)(
                        control, nullptr, 0, 0);
                }
                originalOptions = OptOptionBytesOriginal(game);
                originalSelected = static_cast<int32_t>(Field(control, kOptControlSelected));
                uint32_t shadows = 0;
                std::memcpy(&shadows, reinterpret_cast<void*>(kOptOrigTranslucent), 4);
                originalShadows = static_cast<int32_t>(shadows);
                originalLog = g_optLog;
            });

            OptOurReset reset;
            auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
            auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
            auto* screen = reinterpret_cast<CScreenOptions*>(new uint8_t[sizeof(CScreenOptions)]());
            chitin->m_pObjectGame = game;
            chitin->m_pEngineOptions = screen;
            g_pBaldurChitin = chitin;
            g_pChitin = reinterpret_cast<CChitin*>(chitin);
            OptFillSelectionOptions(reinterpret_cast<uint8_t*>(&game->m_cOptions), goreOption, selected != 0);
            CVidCell::TRANSLUCENT_SHADOWS_ON = selected != 0 ? TRUE : FALSE;
            uint8_t* panelStorage = new uint8_t[0x200]();
            uint8_t* panel = panelStorage;
            Write32(panel, kOptPanelId, entry.panel);
            uint8_t* control = OptMakeButtonOurs(panel, entry.control, selected);
            g_optScreen = screen;
            g_optGame = game;
            g_optPanel = panel;
            g_optControl = control;
            g_optLog.clear();
            {
                oracle_test::EntryPatch helpPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeUpdateHelp)),
                    reinterpret_cast<const void*>(&OptRecordUpdateHelp));
                oracle_test::EntryPatch popupPatch(
                    OptOurAddress(reinterpret_cast<const void*>(&OptProbeUpdatePopupPanel)),
                    reinterpret_cast<const void*>(&OptRecordUpdatePopupPanel));
                oracle_test::EntryPatch clickPatch(
                    OptOurAddress(reinterpret_cast<const void*>(&OptProbe3StateClick)),
                    reinterpret_cast<const void*>(&OptRecord3StateClick));
                reinterpret_cast<CUIControlButtonOptionsSelection*>(control)
                    ->CUIControlButtonOptionsSelection::OnLButtonClick(CPoint(0, 0));
            }
            const std::string ourOptions = OptOptionBytesOurs(game);
            const int32_t ourSelected = static_cast<int32_t>(Field(control, kOptControlSelected));
            const int32_t ourShadows = CVidCell::TRANSLUCENT_SHADOWS_ON ? 1 : 0;
            const std::vector<std::string> ourLog = g_optLog;
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalOptions, ourOptions);
            oracle::Compare(ctx, originalSelected, ourSelected);
            oracle::Compare(ctx, originalShadows, ourShadows);
            OptCompareLog(ctx, originalLog, ourLog);
        }
    }
}

// ---------------------------------------------------------------------------
// 0x657D80 CUIControlButtonOptionsRadio::OnLButtonClick

void OptFillRadioOptions(uint8_t* opt, uint32_t command, uint32_t selection)
{
    std::memset(opt, 0, kOptOptionsBytes);
    Write32(opt, 0x00, 1);
    Write32(opt, 0x04, 1);
    Write32(opt, 0x08, 28);
    Write32(opt, 0x10, 2);
    Write32(opt, 0x14, 3);
    Write32(opt, 0x18, 11);
    Write32(opt, 0x1C, 22);
    Write32(opt, 0x20, 33);
    Write32(opt, 0x24, 44);
    Write32(opt, 0x28, 55);
    Write32(opt, 0x40, 42);
    Write32(opt, 0x48, command);
    Write32(opt, 0x4C, selection);
    Write32(opt, 0x54, 84);
    Write32(opt, 0x58, 0x2B);
    Write32(opt, 0x6C, 3);
    Write32(opt, 0x78, 1);
    Write32(opt, 0x80, 1);
    Write32(opt, 0xA0, 1);
}

void OptRadioClickCase(CaseContext& ctx)
{
    struct Arm {
        DWORD panel;
        DWORD control;
        int initialSelected;
        int initialPattern;
        uint32_t command;
        uint32_t selection;
    };
    std::vector<Arm> arms;
    const int patterns[] = { 0, 1, 2 };
    for (DWORD id : { 5u, 6u, 7u }) {
        for (int pattern : patterns) {
            arms.push_back({ 6, id, pattern == 1 ? 1 : 0, pattern, 0, 0 });
        }
        arms.push_back({ 6, id, 1, 2, 0, 0 });
    }
    const DWORD commandIds[] = { 8, 9, 10 };
    for (int i = 0; i < 3; i++) {
        for (int selected = 0; selected <= 1; selected++) {
            arms.push_back({ 12, commandIds[i], selected, 0, 2, 2 });
        }
    }
    const DWORD selectionIds[] = { 58, 59, 60 };
    for (int i = 0; i < 3; i++) {
        for (int selected = 0; selected <= 1; selected++) {
            arms.push_back({ 12, selectionIds[i], selected, 0, 1, 1 });
        }
    }
    for (const Arm& arm : arms) {
        ctx.SetInputs("panel " + OptNum(arm.panel) + ", control " + OptNum(arm.control) + ", selected "
            + OptNum(arm.initialSelected) + ", pattern " + OptNum(arm.initialPattern));

        std::string originalOptions;
        std::string originalControls;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(kChitinSize);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            Write32(chitin, kChitinGame, Address(game));
            Write32(chitin, kOptChitinOptions, Address(screen));
            const uint32_t chitinAddress = Address(chitin);
            std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
            std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
            OptFillRadioOptions(game + kOptGameOptions, arm.command, arm.selection);
            std::vector<uint32_t> ids;
            if (arm.panel == 6) {
                ids = { 5, 6, 7 };
            } else {
                ids = { arm.control };
            }
            std::vector<std::pair<uint32_t, uint8_t*>> controls;
            uint8_t* panel = OptMakePanelOriginal(arm.panel, nullptr, ids, &controls);
            uint8_t* clicked = nullptr;
            for (const auto& control : controls) {
                int selected = 0;
                if (arm.panel == 6) {
                    if (arm.initialPattern == 0) {
                        selected = 0;
                    } else if (arm.initialPattern == 1) {
                        selected = control.first == arm.control ? 1 : 0;
                    } else {
                        selected = control.first == arm.control ? 1 : 1;
                    }
                } else {
                    selected = control.first == arm.control ? arm.initialSelected : 0;
                }
                Write32(control.second, kOptControlSelected, selected != 0 ? 1u : 0u);
                if (control.first == arm.control) {
                    clicked = control.second;
                }
            }
            g_optScreen = screen;
            g_optGame = game;
            g_optPanel = panel;
            g_optControl = clicked;
            g_optLog.clear();
            {
                oracle_test::EntryPatch helpPatch(kOptOrigUpdateHelp,
                    reinterpret_cast<const void*>(&OptRecordUpdateHelp));
                oracle_test::EntryPatch popupPatch(kOptOrigUpdatePopupPanel,
                    reinterpret_cast<const void*>(&OptRecordUpdatePopupPanel));
                oracle_test::EntryPatch clickPatch(kOptOrigClick3State,
                    reinterpret_cast<const void*>(&OptRecord3StateClick));
                oracle_test::EntryPatch selectedPatch(kOptOrigSetSelected,
                    reinterpret_cast<const void*>(&OptRecordSetSelected));
                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, int32_t)>(kOptOrigRadioClick)(
                    clicked, nullptr, 0, 0);
            }
            originalOptions = OptOptionBytesOriginal(game);
            originalControls.clear();
            for (const auto& control : controls) {
                originalControls += OptNum(control.first) + "="
                    + OptNum(Field(control.second, kOptControlSelected)) + ";";
            }
            originalLog = g_optLog;
        });

        OptOurReset reset;
        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        auto* screen = reinterpret_cast<CScreenOptions*>(new uint8_t[sizeof(CScreenOptions)]());
        chitin->m_pObjectGame = game;
        chitin->m_pEngineOptions = screen;
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        OptFillRadioOptions(reinterpret_cast<uint8_t*>(&game->m_cOptions), arm.command, arm.selection);
        std::vector<uint32_t> ids;
        if (arm.panel == 6) {
            ids = { 5, 6, 7 };
        } else {
            ids = { arm.control };
        }
        std::vector<std::pair<uint32_t, uint8_t*>> controls;
        CUIPanel* panel = OptMakePanelOurs(arm.panel, nullptr, ids, &controls);
        uint8_t* clicked = nullptr;
        for (const auto& control : controls) {
            int selected = 0;
            if (arm.panel == 6) {
                if (arm.initialPattern == 0) {
                    selected = 0;
                } else if (arm.initialPattern == 1) {
                    selected = control.first == arm.control ? 1 : 0;
                } else {
                    selected = 1;
                }
            } else {
                selected = control.first == arm.control ? arm.initialSelected : 0;
            }
            Write32(control.second, kOptControlSelected, selected != 0 ? 1u : 0u);
            if (control.first == arm.control) {
                clicked = control.second;
            }
        }
        g_optScreen = screen;
        g_optGame = game;
        g_optPanel = panel;
        g_optControl = clicked;
        g_optLog.clear();
        {
            oracle_test::EntryPatch helpPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeUpdateHelp)),
                reinterpret_cast<const void*>(&OptRecordUpdateHelp));
            oracle_test::EntryPatch popupPatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeUpdatePopupPanel)),
                reinterpret_cast<const void*>(&OptRecordUpdatePopupPanel));
            oracle_test::EntryPatch clickPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbe3StateClick)),
                reinterpret_cast<const void*>(&OptRecord3StateClick));
            oracle_test::EntryPatch selectedPatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeSetSelected)),
                reinterpret_cast<const void*>(&OptRecordSetSelected));
            reinterpret_cast<CUIControlButtonOptionsRadio*>(clicked)
                ->CUIControlButtonOptionsRadio::OnLButtonClick(CPoint(0, 0));
        }
        const std::string ourOptions = OptOptionBytesOurs(game);
        std::string ourControls;
        for (const auto& control : controls) {
            ourControls += OptNum(control.first) + "=" + OptNum(Field(control.second, kOptControlSelected)) + ";";
        }
        const std::vector<std::string> ourLog = g_optLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalOptions, ourOptions);
        oracle::Compare(ctx, originalControls, ourControls);
        OptCompareLog(ctx, originalLog, ourLog);
    }
}

// ---------------------------------------------------------------------------
// 0x6580B0 CUIControlSliderOptionsSlider::OnThumbFinalChange

void OptFillSliderOptions(uint8_t* opt, uint32_t command, uint32_t selection, uint32_t difficultyLevel,
    uint32_t difficultyMultiplier, uint32_t mpMultiplier)
{
    std::memset(opt, 0, kOptOptionsBytes);
    Write32(opt, 0x00, 1);
    Write32(opt, 0x04, 1);
    Write32(opt, 0x08, 28);
    Write32(opt, 0x0C, 0);
    Write32(opt, 0x10, 2);
    Write32(opt, 0x14, 3);
    Write32(opt, 0x18, 50);
    Write32(opt, 0x1C, 51);
    Write32(opt, 0x20, 52);
    Write32(opt, 0x24, 53);
    Write32(opt, 0x28, 54);
    Write32(opt, 0x40, 50);
    Write32(opt, 0x48, command);
    Write32(opt, 0x4C, selection);
    Write32(opt, 0x54, 84);
    Write32(opt, 0x58, 0x2B);
    Write32(opt, 0x6C, difficultyLevel);
    Write32(opt, 0x70, difficultyMultiplier);
    Write32(opt, 0x74, mpMultiplier);
    Write32(opt, 0x78, 0);
    Write32(opt, 0x80, 1);
    Write32(opt, 0xA0, 0);
}

void OptSliderThumbCase(CaseContext& ctx)
{
    struct Arm {
        DWORD panel;
        DWORD control;
        int16_t value;
        int16_t knobs;
        int16_t command;
        int16_t selection;
        bool open;
        bool hosting;
        bool areaGate;
        int32_t areaDword;
    };
    std::vector<Arm> arms;
    // Graphics panel 6: brightness id 3 (40 * value / (knobs - 1)), gamma id 22.
    for (int16_t value : { static_cast<int16_t>(0), static_cast<int16_t>(1), static_cast<int16_t>(4) }) {
        for (int16_t knobs : { static_cast<int16_t>(5), static_cast<int16_t>(3) }) {
            arms.push_back({ 6, 3, value, knobs, 0, 0, false, false, false, 0 });
            arms.push_back({ 6, 22, value, knobs, 0, 0, false, false, false, 0 });
        }
    }
    arms.push_back({ 6, 3, 50, 7, 0, 0, false, false, false, 0 });
    arms.push_back({ 6, 22, 9, 9, 0, 0, false, false, false, 0 });
    // Sound panel 7: ambient/sfx/voices/music sliders and the movie volume.
    const DWORD soundIds[] = { 1, 2, 3, 4, 22 };
    for (DWORD id : soundIds) {
        for (int16_t value : { static_cast<int16_t>(0), static_cast<int16_t>(2), static_cast<int16_t>(7) }) {
            arms.push_back({ 7, id, value, 7, 0, 0, false, false, false, 0 });
        }
    }
    arms.push_back({ 7, 1, 4, 7, 0, 0, false, false, true, 0x1234 });
    arms.push_back({ 7, 1, 5, 7, 0, 0, false, false, true, 0x1234 });
    arms.push_back({ 7, 2, 3, 7, 0, 0, false, false, false, 0 });
    // Game play panel 8: tooltips, mouse, keyboard and difficulty.
    for (int16_t value : { static_cast<int16_t>(0), static_cast<int16_t>(2), static_cast<int16_t>(4),
             static_cast<int16_t>(6) }) {
        arms.push_back({ 8, 1, value, 5, 0, 0, false, false, false, 0 });
    }
    for (int16_t value : { static_cast<int16_t>(0), static_cast<int16_t>(3), static_cast<int16_t>(9) }) {
        arms.push_back({ 8, 2, value, 10, 0, 0, false, false, false, 0 });
        arms.push_back({ 8, 3, value, 10, 0, 0, false, false, false, 0 });
    }
    for (int16_t value = 0; value <= 5; value++) {
        arms.push_back({ 8, 12, value, 6, 0, 0, false, false, false, 0 });
        arms.push_back({ 8, 12, value, 6, 0, 0, true, false, false, 0 });
        arms.push_back({ 8, 12, value, 6, 0, 0, true, true, false, 0 });
    }
    arms.push_back({ 8, 12, 2, 6, 0, 0, true, true, false, 0 });
    // Feedback panel 9: controls 8 and 9 store value + 1.
    for (DWORD id : { 8u, 9u }) {
        for (int16_t value : { static_cast<int16_t>(0), static_cast<int16_t>(2), static_cast<int16_t>(4) }) {
            arms.push_back({ 9, id, value, 5, 0, 0, false, false, false, 0 });
        }
    }

    for (size_t index = 0; index < arms.size(); index++) {
        const Arm& arm = arms[index];
        ctx.SetInputs("panel " + OptNum(arm.panel) + ", control " + OptNum(arm.control) + ", value "
            + OptNum(arm.value) + ", knobs " + OptNum(arm.knobs) + (arm.open ? ", open" : "")
            + (arm.hosting ? ", hosting" : "") + (arm.areaGate ? ", area" : ""));

        std::string originalOptions;
        int32_t originalBrightness = 0;
        int32_t originalGamma = 0;
        int32_t originalAreaByte = 0;
        int32_t originalAreaDword = 0;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(kChitinSize);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            uint8_t* manager = OriginalBlock(0x100);
            uint8_t* engine = OriginalBlock(0x100);
            uint8_t* vidMode = OriginalBlock(0x200);
            Write32(chitin, kChitinGame, Address(game));
            Write32(chitin, kOptChitinOptions, Address(screen));
            Write32(chitin, kOptChitinActive, Address(engine));
            Write32(engine, 4, Address(vidMode));
            Write32(chitin, kChitinNetwork + kNetworkProvider, static_cast<uint32_t>(CNetwork::SERV_PROV_NULL));
            chitin[kChitinNetwork + kNetworkConnected] = static_cast<uint8_t>(arm.open ? 1 : 0);
            chitin[kChitinNetwork + kNetworkHosting] = static_cast<uint8_t>(arm.hosting ? 1 : 0);
            const uint32_t chitinAddress = Address(chitin);
            std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
            std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
            Write32(manager, kOptOrgMgrCritical, 0x848218u);
            InitializeOriginalCriticalSection(manager + kOptOrgMgrCriticalCs);
            vidMode[kOptOrigBrightOffset] = 0xAA;
            vidMode[kOptOrigGammaOffset] = 0xBB;
            OptFillSliderOptions(game + kOptGameOptions, arm.command, arm.selection, 3, 0, 0);
            reinterpret_cast<uint8_t*>(kOptOrigAreaByte)[0] = static_cast<uint8_t>(arm.areaGate ? 1 : 0);
            Write32(reinterpret_cast<uint8_t*>(kOptOrigAreaDword), 0, static_cast<uint32_t>(arm.areaDword));
            uint8_t* panel = OptMakePanelOriginal(arm.panel, manager, {}, nullptr);
            uint8_t* control = OptMakeSliderControl(panel, arm.control, arm.value, arm.knobs, true);
            g_optScreen = screen;
            g_optGame = game;
            g_optManager = manager;
            g_optVidMode = vidMode;
            g_optFontRealms = screen + kOptScreenFontRealms;
            g_optFontStnSml = screen + kOptScreenFontStnSml;
            g_optPanel = panel;
            g_optControl = control;
            g_optLog.clear();
            {
                oracle_test::EntryPatch helpPatch(kOptOrigUpdateHelp,
                    reinterpret_cast<const void*>(&OptRecordUpdateHelp));
                oracle_test::EntryPatch popupPatch(kOptOrigUpdatePopupPanel,
                    reinterpret_cast<const void*>(&OptRecordUpdatePopupPanel));
                oracle_test::EntryPatch unloadPatch(kOptOrigCvidUnload,
                    reinterpret_cast<const void*>(&OptRecordCvidUnload));
                oracle_test::EntryPatch registerPatch(kOptOrigCvidRegister,
                    reinterpret_cast<const void*>(&OptRecordCvidRegister));
                oracle_test::EntryPatch volumePatch(kOptOrigApplyVolume,
                    reinterpret_cast<const void*>(&OptRecordApplyVolume));
                oracle_test::EntryPatch displayPatch(kOptOrigDisplayTextRef,
                    reinterpret_cast<const void*>(&OptRecordDisplayTextRef));
                oracle_test::EntryPatch sendPatch(kOptOrigSendFull,
                    reinterpret_cast<const void*>(&OptRecordSendFull));
                oracle_test::EntryPatch invalidatePatch(kOptOrigInvalidate,
                    reinterpret_cast<const void*>(&OptRecordInvalidate));
                reinterpret_cast<void(__fastcall*)(void*, void*)>(kOptOrigSliderThumb)(control, nullptr);
            }
            originalOptions = OptOptionBytesOriginal(game);
            originalBrightness = vidMode[kOptOrigBrightOffset];
            originalGamma = vidMode[kOptOrigGammaOffset];
            originalAreaByte = reinterpret_cast<const uint8_t*>(kOptOrigAreaByte)[0];
            uint32_t areaDword = 0;
            std::memcpy(&areaDword, reinterpret_cast<const void*>(kOptOrigAreaDword), 4);
            originalAreaDword = static_cast<int32_t>(areaDword);
            originalLog = g_optLog;
        });

        OptOurReset reset;
        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        auto* screen = reinterpret_cast<CScreenOptions*>(new uint8_t[sizeof(CScreenOptions)]());
        auto* manager = reinterpret_cast<CUIManager*>(new uint8_t[sizeof(CUIManager)]());
        auto* engine = new uint8_t[0x100]();
        auto* vidMode = new uint8_t[0x200]();
        chitin->m_pObjectGame = game;
        chitin->m_pEngineOptions = screen;
        chitin->pActiveEngine = reinterpret_cast<CWarp*>(engine);
        reinterpret_cast<CWarp*>(engine)->pVidMode = reinterpret_cast<CVidMode*>(vidMode);
        chitin->cNetwork.m_nServiceProvider = CNetwork::SERV_PROV_NULL;
        chitin->cNetwork.m_bConnectionEstablished = arm.open ? TRUE : FALSE;
        chitin->cNetwork.m_bIsHost = arm.hosting ? TRUE : FALSE;
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        new (&manager->field_36) CCriticalSection();
        auto* ourVidMode = reinterpret_cast<CVidMode*>(vidMode);
        ourVidMode->m_nBrightnessCorrection = 0xAA;
        ourVidMode->m_nGammaCorrection = 0xBB;
        OptFillSliderOptions(reinterpret_cast<uint8_t*>(&game->m_cOptions), arm.command, arm.selection, 3, 0, 0);
        CGameArea::byte_8D2138 = arm.areaGate ? TRUE : FALSE;
        CGameArea::dword_8D212C = arm.areaDword;
        CUIPanel* panel = OptMakePanelOurs(arm.panel, manager, {}, nullptr);
        uint8_t* control = OptMakeSliderControl(reinterpret_cast<uint8_t*>(panel), arm.control, arm.value, arm.knobs,
            false);
        g_optScreen = screen;
        g_optGame = game;
        g_optManager = manager;
        g_optVidMode = vidMode;
        g_optFontRealms = &screen->m_preLoadFontRealms;
        g_optFontStnSml = &screen->m_preLoadFontStnSml;
        g_optPanel = panel;
        g_optControl = control;
        g_optLog.clear();
        {
            oracle_test::EntryPatch helpPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeUpdateHelp)),
                reinterpret_cast<const void*>(&OptRecordUpdateHelp));
            oracle_test::EntryPatch popupPatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeUpdatePopupPanel)),
                reinterpret_cast<const void*>(&OptRecordUpdatePopupPanel));
            oracle_test::EntryPatch unloadPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeCvidUnload)),
                reinterpret_cast<const void*>(&OptRecordCvidUnload));
            oracle_test::EntryPatch registerPatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeCvidRegister)),
                reinterpret_cast<const void*>(&OptRecordCvidRegister));
            oracle_test::EntryPatch volumePatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeApplyVolume)),
                reinterpret_cast<const void*>(&OptRecordApplyVolume));
            oracle_test::EntryPatch displayPatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeDisplayTextRef)),
                reinterpret_cast<const void*>(&OptRecordDisplayTextRef));
            oracle_test::EntryPatch sendPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeSendFull)),
                reinterpret_cast<const void*>(&OptRecordSendFull));
            oracle_test::EntryPatch invalidatePatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeInvalidate)),
                reinterpret_cast<const void*>(&OptRecordInvalidate));
            reinterpret_cast<CUIControlSliderOptionsSlider*>(control)
                ->CUIControlSliderOptionsSlider::OnThumbFinalChange();
        }
        const std::string ourOptions = OptOptionBytesOurs(game);
        const int32_t ourBrightness = reinterpret_cast<CVidMode*>(vidMode)->m_nBrightnessCorrection;
        const int32_t ourGamma = reinterpret_cast<CVidMode*>(vidMode)->m_nGammaCorrection;
        const int32_t ourAreaByte = CGameArea::byte_8D2138 ? 1 : 0;
        const int32_t ourAreaDword = CGameArea::dword_8D212C;
        const std::vector<std::string> ourLog = g_optLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalOptions, ourOptions);
        oracle::Compare(ctx, originalBrightness, ourBrightness);
        oracle::Compare(ctx, originalGamma, ourGamma);
        oracle::Compare(ctx, originalAreaByte, ourAreaByte);
        oracle::Compare(ctx, originalAreaDword, ourAreaDword);
        OptCompareLog(ctx, originalLog, ourLog);
    }
}

// ---------------------------------------------------------------------------
// 0x658760 CUIControlButtonOptionsGameCommand::CUIControlButtonOptionsGameCommand

void OptGameCommandCtorCase(CaseContext& ctx)
{
    struct Arm {
        DWORD panel;
        DWORD control;
    };
    std::vector<Arm> arms;
    for (DWORD id : { 5u, 6u, 7u, 8u, 9u, 10u, 11u, 13u, 14u }) {
        arms.push_back({ 2, id });
        arms.push_back({ 13, id });
    }
    arms.push_back({ 7, 13 });
    arms.push_back({ 8, 5 });
    arms.push_back({ 8, 6 });
    for (const Arm& arm : arms) {
        ctx.SetInputs("panel " + OptNum(arm.panel) + ", control " + OptNum(arm.control));

        std::vector<std::string> originalLog;
        int32_t originalPanelId = 0;
        int32_t originalControlId = 0;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(kChitinSize);
            const uint32_t chitinAddress = Address(chitin);
            std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
            std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);
            uint8_t* panel = OptMakePanelOriginal(arm.panel, nullptr, {}, nullptr);
            uint8_t* info = OriginalBlock(0x40);
            Write32(info, 0, arm.control);
            uint8_t* control = OriginalBlock(0x700);
            g_optPanel = panel;
            g_optControl = control;
            g_optLog.clear();
            {
                oracle_test::EntryPatch basePatch(kOptOrigBaseButtonCtor,
                    reinterpret_cast<const void*>(&OptRecordBaseButtonCtor));
                oracle_test::EntryPatch setTextPatch(kOptOrigButtonSetText,
                    reinterpret_cast<const void*>(&OptRecordButtonSetText));
                oracle_test::EntryPatch fetchPatch(kOptOrigTlkFetch,
                    reinterpret_cast<const void*>(&OptRecordTlkFetch));
                reinterpret_cast<void*(__fastcall*)(void*, void*, void*, void*)>(kOptOrigGameCommandCtor)(
                    control, nullptr, panel, info);
            }
            originalLog = g_optLog;
            originalPanelId = static_cast<int32_t>(OptPanelId(Field(control, kOptControlPanel) != 0
                    ? reinterpret_cast<const void*>(static_cast<uintptr_t>(Field(control, kOptControlPanel)))
                    : nullptr));
            originalControlId = static_cast<int32_t>(Field(control, kOptControlId));
        });

        OptOurReset reset;
        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        uint8_t* panelStorage = new uint8_t[0x200]();
        Write32(panelStorage, kOptPanelId, arm.panel);
        uint8_t* infoStorage = new uint8_t[0x40]();
        Write32(infoStorage, 0, arm.control);
        auto* control = new uint8_t[0x700]();
        g_optPanel = panelStorage;
        g_optControl = control;
        g_optLog.clear();
        {
            oracle_test::EntryPatch basePatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeBaseButtonCtor)),
                reinterpret_cast<const void*>(&OptRecordBaseButtonCtor));
            oracle_test::EntryPatch setTextPatch(
                OptOurAddress(reinterpret_cast<const void*>(&OptProbeButtonSetText)),
                reinterpret_cast<const void*>(&OptRecordButtonSetText));
            oracle_test::EntryPatch fetchPatch(OptOurAddress(reinterpret_cast<const void*>(&OptProbeTlkFetch)),
                reinterpret_cast<const void*>(&OptRecordTlkFetch));
            new (control) CUIControlButtonOptionsGameCommand(reinterpret_cast<CUIPanel*>(panelStorage),
                reinterpret_cast<UI_CONTROL_BUTTON*>(infoStorage));
        }
        const std::vector<std::string> ourLog = g_optLog;
        const int32_t ourPanelId = static_cast<int32_t>(OptPanelId(
            reinterpret_cast<const void*>(static_cast<uintptr_t>(Field(control, kOptControlPanel)))));
        const int32_t ourControlId = static_cast<int32_t>(Field(control, kOptControlId));
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalPanelId, ourPanelId);
        oracle::Compare(ctx, originalControlId, ourControlId);
        OptCompareLog(ctx, originalLog, ourLog);
    }
}

} // namespace

ORACLE_CASE("options/update_sound_panel", UpdateSoundPanelCase);
ORACLE_CASE("options/update_game_play_panel", UpdateGamePlayPanelCase);
ORACLE_CASE("options/update_feedback_panel", UpdateFeedbackPanelCase);
ORACLE_CASE("options/on_key_down", OnKeyDownCase);
ORACLE_CASE("options/reset_error_panel", OptResetErrorPanelCase);
ORACLE_CASE("options/selection_click", OptSelectionClickCase);
ORACLE_CASE("options/radio_click", OptRadioClickCase);
ORACLE_CASE("options/slider_thumb", OptSliderThumbCase);
ORACLE_CASE("options/game_command_ctor", OptGameCommandCtorCase);
