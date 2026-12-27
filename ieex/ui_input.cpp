// Keys and the middle mouse button of IWD2EE's interface: Esc ends a cut
// scene, a drag moves the view, a key shows the quickloot strip.
//
// What they do is IEex's (IEex_Key_State.lua:1667-1672, IEex_UncapFPS.lua:
// 100-250, IEex_Gui_State.lua:3883-3934 and 4080-4095, by Bubb and the IWD2EE
// team; docs/THIRD_PARTY.md); no code is copied.
#include <atomic>
#include <cmath>

#include "Iwd2eeUi.h"

#include "CAIAction.h"
#include "CBaldurChitin.h"
#include "CGameAIBase.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CScreenWorld.h"
#include "ieex/ui_logic.h"
#include "render/world_zoom.h"

namespace iwd2ee {
namespace {

    constexpr SHORT kStartCutScene = 120;
    constexpr SHORT kRunLua = 326;
    constexpr WORD kCutSceneMode = 0x142;
    constexpr LONG kExact = 10000;

    // Read once at start.
    bool g_skipCutScenes = false;
    bool g_middleScroll = false;
    BYTE g_quicklootKey = 0;

    // The script that ends the cut scene that runs, empty while none does or
    // it has none. The game thread's own.
    char g_skipScript[RESREF_SIZE + 1] = "";

    // The game thread asks for the middle button, the drawing thread drags.
    std::atomic<bool> g_middleDown { false };
    // The drag under way, the drawing thread's own.
    bool g_dragging = false;
    POINT g_dragFrom = { 0, 0 };

    bool IsOnWorld(const CInfinity& view, const CPoint& pt)
    {
        return view.GetScreenView().PtInRect(pt) && !view.IsOnPanels(pt);
    }

} // namespace

void SetInput(bool skipCutScenes, bool middleScroll)
{
    g_skipCutScenes = skipCutScenes;
    g_middleScroll = middleScroll;
}

CString ReadQuicklootKey()
{
    char value[32];
    GetPrivateProfileStringA("IEex", "Toggle Quickloot", "`", value, sizeof(value), ".\\Keymap.ini");
    g_quicklootKey = static_cast<BYTE>(ui::ParseKey(value));
    return g_quicklootKey != 0 ? CString(value) : CString("");
}

void ForgetCutScene() { g_skipScript[0] = '\0'; }

bool NamesCutSceneSkip(CAIAction& action)
{
    std::string script;
    if (action.m_actionID != kRunLua || !ui::ParseSkipScript(static_cast<LPCSTR>(action.m_string1), &script)) {
        return false;
    }
    strncpy(g_skipScript, script.c_str(), RESREF_SIZE);
    g_skipScript[RESREF_SIZE] = '\0';
    return true;
}

bool SkipsCutScene(BYTE nKey)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pGame->GetVisibleArea();
    if (!g_skipCutScenes || nKey != VK_ESCAPE || g_skipScript[0] == '\0' || pGame->GetGameSave()->m_mode != kCutSceneMode || pArea == NULL) {
        return false;
    }

    CGameAIBase* pAI;
    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(pArea->m_nAIIndex, CGameObjectArray::THREAD_ASYNCH, reinterpret_cast<CGameObject**>(&pAI), INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
    if (rc != CGameObjectArray::SUCCESS) {
        return false;
    }
    pAI->InsertAction(CAIAction(kStartCutScene, CString(g_skipScript), CPoint(-1, -1), 0));
    pGame->GetObjectArray()->ReleaseShare(pArea->m_nAIIndex, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    ForgetCutScene();
    return true;
}

void AskMiddleButton()
{
    g_middleDown = g_middleScroll && GetAsyncKeyState(VK_MBUTTON) < 0;
}

bool DragsView(CInfinity& view)
{
    if (!g_middleDown) {
        g_dragging = false;
        return false;
    }

    const CPoint pt = g_pChitin->m_ptPointer;
    if (!g_dragging) {
        g_dragging = true;
        g_dragFrom = pt;
    }
    const CPoint from = g_dragFrom;
    g_dragFrom = pt;
    // Over the panels a point of the screen may be of another size.
    if (pt == from || !IsOnWorld(view, from) || !IsOnWorld(view, pt)
        || (g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode & 0x1) == 0
        || view.m_ptScrollDest.x != -1 || view.m_ptScrollDest.y != -1) {
        return true;
    }

    const double zoom = render::world_zoom::Zoom(view);
    CSingleLock lock(&view.m_currentPosCritSect, FALSE);
    lock.Lock(INFINITE);
    view.m_ptCurrentPosExact.x += std::lround((from.x - pt.x) * kExact / zoom);
    view.m_ptCurrentPosExact.y += std::lround((from.y - pt.y) * kExact / zoom);
    view.SetViewPosition(static_cast<INT>(std::floor(static_cast<double>(view.m_ptCurrentPosExact.x) / kExact)),
        static_cast<INT>(std::floor(static_cast<double>(view.m_ptCurrentPosExact.y) / kExact)), FALSE);
    lock.Unlock();
    return true;
}

void OnWorldKey(CScreenWorld* pWorld, BYTE nKey)
{
    if (nKey == g_quicklootKey && nKey != 0 && !pWorld->m_bCtrlKeyDown && !pWorld->GetManager()->m_bHidden) {
        ToggleQuickloot();
    }
}

} // namespace iwd2ee
