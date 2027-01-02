#include "render/wasd_panning.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CScreenWorld.h"
#include "CUIManager.h"
#include "platform/replay.h"
#include "platform/wasd.h"
#include "platform/win32_api.h"

extern CBaldurChitin* g_pBaldurChitin;

namespace render::wasd_panning {

namespace wasd = platform::wasd;

namespace {

    // Pressed since the last tick: a short tap may be over by now.
    unsigned g_tapped = 0;
    // Written by the tick, read by its frame; the two never run at once.
    bool g_scrolls = false;

    // With Ctrl or Shift the key is the engine's: its own hotkeys, the cheat
    // keys and the picture's switches.
    bool Pans(const CScreenWorld& world)
    {
        return wasd::On() && !world.m_bCtrlKeyDown && !world.m_bShiftKeyDown && !platform::replay::Active();
    }

}

bool TakesKey(const CScreenWorld& world, BYTE nKey)
{
    const unsigned bit = wasd::Bit(nKey);
    if (bit == 0 || !Pans(world)) {
        return false;
    }
    g_tapped |= bit;
    return true;
}

void Update(CScreenWorld& world)
{
    unsigned keys = g_tapped;
    g_tapped = 0;
    g_scrolls = false;
    if (!Pans(world)) {
        return;
    }
    CInfGame* const pGame = g_pBaldurChitin->GetObjectGame();
    const DWORD nMode = pGame->GetGameSave()->m_mode;
    const CUIManager& manager = world.m_cUIManager;
    // As OnKeyDown: no game input (a dialog, a cut scene), or a text field.
    const bool typing = !manager.m_bHidden && manager.m_pFocusedControl != NULL && manager.m_nCaptureType == CUIManager::KEYBOARD;
    if ((nMode & 0x1) == 0 || ((nMode & 0x2) != 0 && typing)) {
        return;
    }
    for (const int vk : { 'W', 'A', 'S', 'D' }) {
        if (GetAsyncKeyState(vk) != 0) {
            keys |= wasd::Bit(vk);
        }
    }
    const int nScrollState = wasd::ScrollState(keys);
    CGameArea* const pArea = pGame->GetVisibleArea();
    if (nScrollState != 0 && pArea != NULL) {
        pArea->m_nKeyScrollState = nScrollState;
        g_scrolls = true;
    }
}

bool Scrolls() { return g_scrolls; }

}
