#include "render/highlight_key.h"

#include "CScreenWorld.h"
#include "CUIManager.h"
#include "platform/highlight_key.h"
#include "platform/replay.h"
#include "platform/win32_api.h"

#include <atomic>

namespace render::highlight_key {

namespace {

    std::atomic<bool> g_held { false };

    bool IsAlt() { return platform::highlight_key::Get() == VK_MENU || platform::replay::Active(); }

}

bool Shows(CScreenWorld& world)
{
    return IsAlt() ? world.GetMenuKey() == TRUE : g_held.load();
}

bool TakesKey(const CScreenWorld& world, BYTE nKey)
{
    return !IsAlt() && nKey == platform::highlight_key::Get() && !world.m_bCtrlKeyDown && !world.m_bShiftKeyDown;
}

void Update(const CScreenWorld& world)
{
    if (IsAlt()) {
        return;
    }
    const CUIManager& manager = world.m_cUIManager;
    const bool typing = !manager.m_bHidden && manager.m_pFocusedControl != NULL && manager.m_nCaptureType == CUIManager::KEYBOARD;
    g_held = !typing && GetAsyncKeyState(platform::highlight_key::Get()) != 0;
}

}
