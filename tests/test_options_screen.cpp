#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenCreateChar.h"
#include "CScreenOptions.h"
#include "CUIControlButton.h"
#include "CUIControlButton3State.h"
#include "CUIControlSlider.h"
#include "CUIPanel.h"
#include "ScreenLayout.h"
#include "data_view.h"
#include "engine_world.h"
#include "platform/data_dir.h"
#include "platform/window.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <climits>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <string>
#include <thread>
#include <vector>

// The options screen (CScreenOptions): the game play popup's difficulty
// slider and buttons, on the engine in this process and a private view of
// the install without saves (tests/data_view.h).

namespace {

namespace fs = std::filesystem;

using engine_world::DataDir;

// The one engine of the process, on a view without the install's saves.
bool StartEngine(std::string& error)
{
    return engine_world::StartEngine(error, DataView::Saves::None);
}

// Stands in for the main loop: the engine's waits for a drawn frame return
// as soon as they begin.
class FramePump {
public:
    FramePump()
        : m_running(true)
        , m_thread([this] {
            while (m_running) {
                g_pChitin->m_bDisplayStale = FALSE;
                std::this_thread::sleep_for(std::chrono::milliseconds(1));
            }
        })
    {
    }
    ~FramePump()
    {
        m_running = false;
        m_thread.join();
    }
    FramePump(const FramePump&) = delete;
    FramePump& operator=(const FramePump&) = delete;

private:
    std::atomic<bool> m_running;
    std::thread m_thread;
};

}

// The difficulty slider (OnThumbFinalChange 0x6580B0, control 12 of the game
// play popup 8) stores the level and its damage multiplier and, outside a
// hosted session too, the multiplayer multiplier; UpdateGamePlayPanel
// (0x6565B0) shows the weather option on button 47.
TEST_CASE("options screen: the game play popup's difficulty slider and weather button", "[options][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    engine_world::NewGame();
    CGameOptions* pOptions = pGame->GetOptions();
    const CGameOptions saved = *pOptions;

    CScreenOptions* pScreen = g_pBaldurChitin->m_pEngineOptions;
    CUIPanel* pPanel = pScreen->GetManager()->GetPanel(8);
    REQUIRE(pPanel != NULL);
    CUIControlSliderOptionsSlider* pSlider = static_cast<CUIControlSliderOptionsSlider*>(pPanel->GetControl(12));
    REQUIRE(pSlider != NULL);
    REQUIRE(pSlider->m_nKnobJumpCount >= 5);

    pOptions->m_nMPDifficultyMultiplier = 0;
    pSlider->m_nValue = 3;
    pSlider->OnThumbFinalChange();
    CHECK(pOptions->m_nDifficultyLevel == 4);
    CHECK(pOptions->m_nDifficultyMultiplier == 50);
    CHECK(pOptions->m_nMPDifficultyMultiplier == 50);

    pSlider->m_nValue = 0;
    pSlider->OnThumbFinalChange();
    CHECK(pOptions->m_nDifficultyLevel == 1);
    CHECK(pOptions->m_nDifficultyMultiplier == -50);
    CHECK(pOptions->m_nMPDifficultyMultiplier == -50);

    CUIControlButton3State* pWeather = static_cast<CUIControlButton3State*>(pPanel->GetControl(47));
    REQUIRE(pWeather != NULL);
    pOptions->m_bWeatherEnabled = TRUE;
    pScreen->UpdateGamePlayPanel(TRUE);
    CHECK(pWeather->m_bSelected);
    pOptions->m_bWeatherEnabled = FALSE;
    pScreen->UpdateGamePlayPanel(TRUE);
    CHECK_FALSE(pWeather->m_bSelected);

    *pOptions = saved;
}

// The selection buttons' (panel, id) -> option map (0x6575A0): each button
// toggles its own field on the options copy and the panel refresher then
// shows the option again; the gore button writes nothing while the gore
// option is off and is switched off instead. Helper: one click on a control
// of the options screen, through its 3-state base.
namespace {

CUIControlButton3State* ClickControl(CScreenOptions* pScreen, DWORD panelId, DWORD controlId)
{
    CUIPanel* pPanel = pScreen->GetManager()->GetPanel(panelId);
    REQUIRE(pPanel != NULL);
    CUIControlBase* pControl = pPanel->GetControl(controlId);
    REQUIRE(pControl != NULL);
    auto* pButton = static_cast<CUIControlButton3State*>(pControl);
    pButton->OnLButtonClick(CPoint(0, 0));
    return pButton;
}

CUIControlButton3State* ButtonOf(CScreenOptions* pScreen, DWORD panelId, DWORD controlId)
{
    CUIPanel* pPanel = pScreen->GetManager()->GetPanel(panelId);
    REQUIRE(pPanel != NULL);
    CUIControlBase* pControl = pPanel->GetControl(controlId);
    REQUIRE(pControl != NULL);
    return static_cast<CUIControlButton3State*>(pControl);
}

CUIControlSlider* SliderOf(CScreenOptions* pScreen, DWORD panelId, DWORD controlId)
{
    CUIPanel* pPanel = pScreen->GetManager()->GetPanel(panelId);
    REQUIRE(pPanel != NULL);
    CUIControlBase* pControl = pPanel->GetControl(controlId);
    REQUIRE(pControl != NULL);
    return static_cast<CUIControlSlider*>(pControl);
}

}

TEST_CASE("options screen: the selection buttons write the options they stand for", "[options][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    engine_world::NewGame();
    CGameOptions* pOptions = pGame->GetOptions();
    const CGameOptions saved = *pOptions;
    CScreenOptions* pScreen = g_pBaldurChitin->m_pEngineOptions;

    // One toggle button: start with the option and the control both equal to
    // `from`, click, and check the option and the control both became !from
    // (the panel refresher shows the option again), then click back.
    const auto toggle = [&](DWORD panelId, DWORD controlId, bool* pOption, bool from) -> bool {
        *pOption = from;
        ButtonOf(pScreen, panelId, controlId)->m_bSelected = from;
        CUIControlButton3State* pButton = ClickControl(pScreen, panelId, controlId);
        const bool wrote = *pOption == !from && pButton->m_bSelected == static_cast<BOOL>(!from);
        pButton = ClickControl(pScreen, panelId, controlId);
        const bool back = *pOption == from && pButton->m_bSelected == static_cast<BOOL>(from);
        return wrote && back;
    };

    CHECK(toggle(8, 14, reinterpret_cast<bool*>(&pOptions->m_bAlwaysDither), false));
    CHECK(toggle(8, 47, reinterpret_cast<bool*>(&pOptions->m_bWeatherEnabled), false));
    CHECK(toggle(8, 50, reinterpret_cast<bool*>(&pOptions->m_bMaxHP), false));
    CHECK(toggle(8, 42, reinterpret_cast<bool*>(&pOptions->m_bDarkvision), false));

    // The gore button: with the gore option off it writes nothing and stays
    // unselected; with it on it stores its selected state in m_nGore.
    pOptions->m_nGoreOption = 0;
    pOptions->m_nGore = 1;
    CUIControlButton3State* pGore = ButtonOf(pScreen, 8, 19);
    pGore->m_bSelected = FALSE;
    pGore->OnLButtonClick(CPoint(0, 0));
    CHECK_FALSE(pGore->m_bSelected);
    CHECK(pOptions->m_nGore == 1);

    pOptions->m_nGoreOption = 1;
    pGore = ButtonOf(pScreen, 8, 19);
    pGore->m_bSelected = FALSE;
    pGore->OnLButtonClick(CPoint(0, 0));
    CHECK(pGore->m_bSelected);
    CHECK(pOptions->m_nGore == 1);
    pGore->OnLButtonClick(CPoint(0, 0));
    CHECK_FALSE(pGore->m_bSelected);
    CHECK(pOptions->m_nGore == 0);

    // The effect text mask: controls 10..15 own bits 1/2/4/8/0x20/0x10.
    const DWORD effectControls[6][2] = { { 10, 0x1 }, { 11, 0x2 }, { 12, 0x4 }, { 13, 0x8 }, { 14, 0x20 }, { 15, 0x10 } };
    for (const auto& pair : effectControls) {
        pOptions->m_nEffectTextLevel = 0;
        ButtonOf(pScreen, 9, pair[0])->m_bSelected = FALSE;
        CUIControlButton3State* pBit = ClickControl(pScreen, 9, pair[0]);
        CHECK((pOptions->m_nEffectTextLevel & pair[1]) != 0);
        CHECK(pBit->m_bSelected);
        pBit = ClickControl(pScreen, 9, pair[0]);
        CHECK((pOptions->m_nEffectTextLevel & pair[1]) == 0);
        CHECK_FALSE(pBit->m_bSelected);
    }

    // Panel 12's sound toggles, panel 7's environmental audio and panel 6's
    // translucent shadows.
    CHECK(toggle(12, 5, reinterpret_cast<bool*>(&pOptions->m_bSubtitles), false));
    CHECK(toggle(12, 6, reinterpret_cast<bool*>(&pOptions->m_bAttackSounds), false));
    CHECK(toggle(12, 7, reinterpret_cast<bool*>(&pOptions->m_bFootStepsSounds), false));
    CHECK(toggle(7, 26, reinterpret_cast<bool*>(&pOptions->m_bEnvironmentalAudio), false));

    pOptions->m_bTranslucentShadows = FALSE;
    ButtonOf(pScreen, 6, 51)->m_bSelected = FALSE;
    CUIControlButton3State* pShadows = ClickControl(pScreen, 6, 51);
    CHECK(pOptions->m_bTranslucentShadows);
    CHECK(CVidCell::TRANSLUCENT_SHADOWS_ON);
    CHECK(pShadows->m_bSelected);
    ClickControl(pScreen, 6, 51);
    CHECK_FALSE(pOptions->m_bTranslucentShadows);
    CHECK_FALSE(CVidCell::TRANSLUCENT_SHADOWS_ON);

    // The auto-pause mask on panel 10: controls 1..5 own 0x4/0x8/0x10/0x2/0x1
    // and control 33 is the auto-pause centre.
    const DWORD pauseControls[5][2] = { { 1, 0x4 }, { 2, 0x8 }, { 3, 0x10 }, { 4, 0x2 }, { 5, 0x1 } };
    for (const auto& pair : pauseControls) {
        pOptions->m_nAutoPauseState = 0;
        ButtonOf(pScreen, 10, pair[0])->m_bSelected = FALSE;
        ClickControl(pScreen, 10, pair[0]);
        CHECK((pOptions->m_nAutoPauseState & pair[1]) != 0);
    }
    pOptions->m_bAutoPauseCenter = FALSE;
    ButtonOf(pScreen, 10, 33)->m_bSelected = FALSE;
    ClickControl(pScreen, 10, 33);
    CHECK(pOptions->m_bAutoPauseCenter);

    *pOptions = saved;
}

TEST_CASE("options screen: the sound radios are mutually exclusive and store their frequency", "[options][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    engine_world::NewGame();
    CGameOptions* pOptions = pGame->GetOptions();
    const CGameOptions saved = *pOptions;
    CScreenOptions* pScreen = g_pBaldurChitin->m_pEngineOptions;

    // Command sounds: control 8/9/10 -> 3/2/1.
    const DWORD commandIds[3] = { 8, 9, 10 };
    for (DWORD index = 0; index < 3; ++index) {
        ClickControl(pScreen, 12, commandIds[index]);
        CHECK(pOptions->m_nCommandSoundsFrequency == 3 - index);
        for (DWORD other = 0; other < 3; ++other) {
            CHECK(ButtonOf(pScreen, 12, commandIds[other])->m_bSelected == static_cast<BOOL>(other == index));
        }
    }

    // Selection sounds: control 58/59/60 -> 3/2/1.
    const DWORD selectionIds[3] = { 58, 59, 60 };
    for (DWORD index = 0; index < 3; ++index) {
        ClickControl(pScreen, 12, selectionIds[index]);
        CHECK(pOptions->m_nSelectionSoundsFrequency == 3 - index);
        for (DWORD other = 0; other < 3; ++other) {
            CHECK(ButtonOf(pScreen, 12, selectionIds[other])->m_bSelected == static_cast<BOOL>(other == index));
        }
    }

    // The graphics depth radios on panel 6 (5/6/7) are mutually exclusive:
    // clicking one selects it and clears the other two (the panel refresher
    // leaves them alone outside the initial update).
    const DWORD depthIds[3] = { 5, 6, 7 };
    for (DWORD index = 0; index < 3; ++index) {
        ButtonOf(pScreen, 6, depthIds[index])->m_bSelected = FALSE;
        ClickControl(pScreen, 6, depthIds[index]);
        for (DWORD other = 0; other < 3; ++other) {
            CHECK(ButtonOf(pScreen, 6, depthIds[other])->m_bSelected == static_cast<BOOL>(other == index));
        }
    }

    *pOptions = saved;
}

TEST_CASE("options screen: the sliders store their settings and the graphics sliders reload the fonts", "[options][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    engine_world::NewGame();
    CGameOptions* pOptions = pGame->GetOptions();
    const CGameOptions saved = *pOptions;
    CScreenOptions* pScreen = g_pBaldurChitin->m_pEngineOptions;
    CVidMode* pVidMode = g_pBaldurChitin->GetCurrentVideoMode();
    const BYTE savedBrightness = pVidMode->m_nBrightnessCorrection;
    const BYTE savedGamma = pVidMode->m_nGammaCorrection;

    // Brightness (panel 6, control 3): 40 * thumb / (knobs - 1), and the
    // body unloads and re-registers both font objects around it.
    CUIControlSliderOptionsSlider* pBrightness = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 6, 3));
    REQUIRE(pBrightness->m_nKnobJumpCount > 1);
    pBrightness->m_nValue = static_cast<SHORT>(pBrightness->m_nKnobJumpCount - 1);
    pBrightness->OnThumbFinalChange();
    CHECK(pVidMode->m_nBrightnessCorrection == 40);
    pBrightness->m_nValue = static_cast<SHORT>((pBrightness->m_nKnobJumpCount - 1) / 2);
    pBrightness->OnThumbFinalChange();
    CHECK(pVidMode->m_nBrightnessCorrection == static_cast<BYTE>(40 * ((pBrightness->m_nKnobJumpCount - 1) / 2) / (pBrightness->m_nKnobJumpCount - 1)));

    // Gamma (panel 6, control 22): 5 * thumb / (knobs - 1) into the video
    // mode's byte at +0xA9.
    CUIControlSliderOptionsSlider* pGamma = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 6, 22));
    REQUIRE(pGamma->m_nKnobJumpCount > 1);
    pGamma->m_nValue = static_cast<SHORT>(pGamma->m_nKnobJumpCount - 1);
    pGamma->OnThumbFinalChange();
    CHECK(pVidMode->m_nGammaCorrection == 5);
    pVidMode->m_nBrightnessCorrection = savedBrightness;
    pVidMode->m_nGammaCorrection = savedGamma;

    // The sound panel's movie volume slider (panel 7, control 22):
    // 100 * thumb / (knobs - 1). The other four sound sliders also call
    // ApplyVolumeSliders, which reaches the sound mixer (the oracle case
    // options/update_sound_panel compares their readout against the exe).
    CUIControlSliderOptionsSlider* pMovie = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 7, 22));
    REQUIRE(pMovie->m_nKnobJumpCount > 1);
    pMovie->m_nValue = static_cast<SHORT>(pMovie->m_nKnobJumpCount - 1);
    pMovie->OnThumbFinalChange();
    CHECK(pOptions->m_nVolumeMovie == 100);
    pMovie->m_nValue = 0;
    pMovie->OnThumbFinalChange();
    CHECK(pOptions->m_nVolumeMovie == 0);

    // The game play sliders (panel 8, controls 1/2/3): tooltips (with its
    // 0x7FFFFFFF top), mouse and keyboard scroll speeds.
    CUIControlSliderOptionsSlider* pTooltips = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 8, 1));
    pTooltips->m_nValue = static_cast<SHORT>(pTooltips->m_nKnobJumpCount - 1);
    pTooltips->OnThumbFinalChange();
    CHECK(pOptions->m_nTooltips == 0x7FFFFFFF);
    pTooltips->m_nValue = 0;
    pTooltips->OnThumbFinalChange();
    CHECK(pOptions->m_nTooltips == 0);

    CUIControlSliderOptionsSlider* pMouse = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 8, 2));
    pMouse->m_nValue = 0;
    pMouse->OnThumbFinalChange();
    CHECK(pOptions->m_nMouseScrollSpeed == 6);
    pMouse->m_nValue = static_cast<SHORT>(pMouse->m_nKnobJumpCount - 1);
    pMouse->OnThumbFinalChange();
    CHECK(pOptions->m_nMouseScrollSpeed == 50);

    CUIControlSliderOptionsSlider* pKeyboard = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 8, 3));
    pKeyboard->m_nValue = 0;
    pKeyboard->OnThumbFinalChange();
    CHECK(pOptions->m_nKeyboardScrollSpeed == 18);
    pKeyboard->m_nValue = static_cast<SHORT>(pKeyboard->m_nKnobJumpCount - 1);
    pKeyboard->OnThumbFinalChange();
    CHECK(pOptions->m_nKeyboardScrollSpeed == 150);

    // The feedback sliders (panel 9, controls 8/9): level = thumb + 1.
    CUIControlSliderOptionsSlider* pGuiFeedback = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 9, 8));
    pGuiFeedback->m_nValue = static_cast<SHORT>(pGuiFeedback->m_nKnobJumpCount - 1);
    pGuiFeedback->OnThumbFinalChange();
    CHECK(pOptions->m_nGuiFeedbackLevel == static_cast<DWORD>(pGuiFeedback->m_nKnobJumpCount));
    CUIControlSliderOptionsSlider* pLocator = static_cast<CUIControlSliderOptionsSlider*>(SliderOf(pScreen, 9, 9));
    pLocator->m_nValue = 0;
    pLocator->OnThumbFinalChange();
    CHECK(pOptions->m_nLocatorFeedbackLevel == 1);

    *pOptions = saved;
}

TEST_CASE("options screen: the error panel's button count follows its popup id", "[options][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    engine_world::NewGame();
    CScreenOptions* pScreen = g_pBaldurChitin->m_pEngineOptions;

    // Popup 3/4/5/50 -> 1/2/3 buttons; the first m_nNumErrorButtons buttons
    // take the captions from m_strErrorButtonText, fetched from the talk table.
    const DWORD panels[4] = { 3, 4, 5, 50 };
    const INT expectedButtons[4] = { 1, 2, 3, 3 };
    const DWORD savedTextId = pScreen->m_dwErrorTextId;
    DWORD savedButtonText[3];
    for (int i = 0; i < 3; ++i) {
        savedButtonText[i] = pScreen->m_strErrorButtonText[i];
        pScreen->m_strErrorButtonText[i] = static_cast<DWORD>(13729 + i);
    }
    pScreen->m_dwErrorTextId = 11973;
    for (int index = 0; index < 4; ++index) {
        CUIPanel* pPanel = pScreen->GetManager()->GetPanel(panels[index]);
        REQUIRE(pPanel != NULL);
        pScreen->ResetErrorPanel(pPanel);
        CHECK(pScreen->m_nNumErrorButtons == expectedButtons[index]);
        for (INT button = 0; button < expectedButtons[index]; ++button) {
            CUIControlButton* pButton = static_cast<CUIControlButton*>(pPanel->GetControl(button));
            REQUIRE(pButton != NULL);
            CHECK(std::string(static_cast<const char*>(pButton->m_pText[0]))
                == std::string(static_cast<const char*>(CBaldurEngine::FetchString(static_cast<DWORD>(13729 + button)))));
        }
    }
    pScreen->m_dwErrorTextId = savedTextId;
    for (int i = 0; i < 3; ++i) {
        pScreen->m_strErrorButtonText[i] = savedButtonText[i];
    }
    pScreen->m_nNumErrorButtons = 0;
}

TEST_CASE("options screen: the command buttons carry the labels of the (panel, id) map", "[options][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    engine_world::NewGame();
    CScreenOptions* pScreen = g_pBaldurChitin->m_pEngineOptions;

    // The CUIControlButtonOptionsGameCommand constructor (0x658760) maps
    // (panel, id) to the label strref when the panels are built: panel 2's
    // buttons 5..11/13/14, panel 7's 13 and panel 8's 5/6.
    struct Entry {
        DWORD panel;
        DWORD control;
        DWORD strref;
    };
    const Entry entries[] = {
        { 2, 5, 13729 }, // Load Game
        { 2, 6, 13730 }, // Save Game
        { 2, 7, 17162 }, // Graphics
        { 2, 8, 17164 }, // Sound
        { 2, 9, 17165 }, // Game Play
        { 2, 10, 13731 }, // Quit Game
        { 2, 11, 10308 }, // Return
        { 2, 13, 33468 }, // Keyboard
        { 2, 14, 15415 }, // Movies
        { 7, 13, 17778 }, // Character Sounds
        { 8, 5, 17163 }, // Feedback
        { 8, 6, 17166 }, // Auto-Pause
    };
    for (const Entry& entry : entries) {
        CUIPanel* pPanel = pScreen->GetManager()->GetPanel(entry.panel);
        REQUIRE(pPanel != NULL);
        auto* pButton = static_cast<CUIControlButton*>(pPanel->GetControl(entry.control));
        REQUIRE(pButton != NULL);
        CHECK(std::string(static_cast<const char*>(pButton->m_pText[0]))
            == std::string(static_cast<const char*>(CBaldurEngine::FetchString(entry.strref))));
    }
}
