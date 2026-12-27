// What IWD2EE's interface features share (docs/iwd2ee.md): their keys in
// icewind2.ini, and the ones too small for a file of their own.
#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CInfGame.h"
#include "CScreenCharacter.h"
#include "CScreenWorld.h"
#include "CUIControlButton.h"
#include "CUIPanel.h"

#include "ui_logic.h"

namespace iwd2ee {
namespace {

    constexpr DWORD kClassPanel = 54;
    constexpr DWORD kContinuePanel = 9;

    // Read once at start.
    bool g_chooseLevels = false;
    bool g_quickDialog = false;
    bool g_cheatKeys = false;

} // namespace

void ReadUiOptions(STRREF (*text)(const char*))
{
    const auto on = [](const char* key) {
        char value[16];
        GetPrivateProfileStringA("Program Options", key, "on", value, sizeof(value), ".\\Icewind2.ini");
        return ui::ParseSwitch(value);
    };
    ReadModOptions(text);
    g_chooseLevels = on("Choose Levels");
    g_quickDialog = on("Quick Dialog");
    SetChooseLevels(g_chooseLevels);
    SetTintScrolls(on("Learnable Scrolls"));
    SetSpellInfo(on("Spell Descriptions"));
    SetInput(on("Skip Cut Scenes"), on("Middle Button Scrolling"));
    SetReformButton(on("Reform Party Button"), text("ex_tra_55904"));
    SetAbilityRolls(on("Ability Rolls"));
    g_cheatKeys = on("Cheat Keys");
    SetKeys(on("Custom Keys"), text);
    SetQuickloot(on("Quickloot"), text("ex_tra_55927"));
}

bool CheatKeysOn()
{
    return g_cheatKeys && g_pBaldurChitin->GetObjectGame()->m_cOptions.m_bCheatsEnabled;
}

bool DoubleClickIsClick(CUIPanel* pPanel)
{
    if (g_chooseLevels && pPanel->m_nID == kClassPanel) {
        return pPanel->m_pManager == g_pBaldurChitin->m_pEngineCharacter->GetManager();
    }
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    return g_quickDialog && (pPanel->m_nID == kContinuePanel || pPanel->m_nID == pWorld->GetPanel_21_7())
        && pPanel->m_pManager == pWorld->GetManager();
}

void SkipDialogDelay(DWORD& nLastChoice)
{
    if (g_quickDialog) {
        nLastChoice = 0;
    }
}

bool ContinuesDialog(CScreenWorld* pWorld, BYTE nKey)
{
    if (!g_quickDialog || nKey != VK_SPACE) {
        return false;
    }
    CUIPanel* pPanel = pWorld->GetManager()->GetPanel(kContinuePanel);
    CUIControlBase* pButton = pPanel != NULL ? pPanel->GetControl(0) : NULL;
    return pButton != NULL && pButton->m_bActive;
}

} // namespace iwd2ee
