// CScreenOptions's caseable rows, the original's against ours: the three
// panel refreshers (0x656090 UpdateSoundPanel, 0x6565B0 UpdateGamePlayPanel,
// 0x656B00 UpdateFeedbackPanel) and OnKeyDown (0x6543A0) — #219 survey batch
// 3. The five click/ctor rows the survey charted to
// tests/test_options_screen.cpp are pinned there instead: their bodies tail
// into UpdateHelp, whose CUIControlTextDisplay path demands the game's font
// resources and video, which a fixture cannot build (the unit test runs the
// real engine).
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
#include "CGameObjectArray.h"
#include "CInfGame.h"
#include "CNetwork.h"
#include "CScreenOptions.h"
#include "CScreenWorld.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif
#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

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

} // namespace

ORACLE_CASE("options/update_sound_panel", UpdateSoundPanelCase);
ORACLE_CASE("options/update_game_play_panel", UpdateGamePlayPanelCase);
ORACLE_CASE("options/update_feedback_panel", UpdateFeedbackPanelCase);
ORACLE_CASE("options/on_key_down", OnKeyDownCase);
