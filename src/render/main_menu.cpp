#define NOMINMAX
#include "render/main_menu.h"

#include <algorithm>
#include <atomic>
#include <cstdio>
#include <vector>

#include "CBaldurChitin.h"
#include "CScreenConnection.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "ScreenLayout.h"
#include "platform/classic_look.h"
#include "platform/ddraw_shim.h"
#include "platform/game_archive.h"
#include "platform/main_menu.h"
#include "render/ui_art.h"

namespace render::main_menu {

namespace {

    namespace menu = platform::main_menu;

    std::atomic<bool> g_open { false };
    std::atomic<bool> g_drawn { false };

    // The main thread's.
    menu::Place g_place;
    menu::Light g_light {};
    menu::Panel g_stone; // empty until it is needed
    bool g_noStone = false;
    const CUIPanel* g_moved = NULL; // the panel whose buttons are on our places

    bool HasStone()
    {
        if (g_stone.game.empty() && !g_noStone) {
            g_noStone = !menu::CutPanel(platform::game_archive::Read("START", platform::game_archive::kMosaic), &g_stone);
            if (g_noStone) {
                std::fprintf(stderr, "iwd2r: Main Menu: the game's own START.MOS can't be read, so the original start screen shows\n");
            }
        }
        return !g_noStone;
    }

    menu::Place CurrentPlace()
    {
        const iwd2r::ScreenLayout& l = iwd2r::CurrentScreenLayout();
        menu::Place p;
        p.width = l.screenWidth;
        p.height = l.screenHeight;
        p.size = l.field_4A28 ? 2 : 1;
        // As CScreenConnection::EngineInitialized shifts its panels.
        p.left = (p.width - CBaldurChitin::DEFAULT_SCREEN_WIDTH * p.size) / 2;
        p.top = (p.height - CBaldurChitin::DEFAULT_SCREEN_HEIGHT * p.size) / 2;
        const RECT shown = iwd2r::FullUiView();
        const bool whole = shown.right - shown.left == p.width && shown.bottom - shown.top == p.height;
        // Window pixels for one of the frame's.
        const double scale = whole ? l.fullUiScale : iwd2r::FitFullUi(l).scale;
        p.viewWidth = static_cast<double>(p.width) * l.worldScale / scale / p.size;
        p.viewHeight = static_cast<double>(p.height) * l.worldScale / scale / p.size;
        return p;
    }

    void MoveButtons(CUIPanel& panel, int nSign)
    {
        const int nSize = panel.m_pManager->m_bDoubleSize ? 2 : 1;
        const POINT shift = menu::PanelShift();
        POSITION pos = panel.m_lControls.GetHeadPosition();
        while (pos != NULL) {
            panel.m_lControls.GetNext(pos)->m_ptOrigin += CPoint(nSign * shift.x * nSize, nSign * shift.y * nSize);
        }
    }

}

void Opened() { g_open = true; }

void Closed()
{
    // When only the window lost the focus the picture stays (chapter_art).
    if (!CChitin::byte_8FB950) {
        g_open = false;
        g_drawn = false;
        menu::Hide();
    }
}

void Update(CUIManager& manager)
{
    if (!menu::On()) {
        return;
    }
    const bool bDraw = g_open && !platform::classic_look::Drawn() && g_pChitin->cVideo.m_nBpp == 32 && !g_pChitin->cVideo.m_bIs3dAccelerated
        && HasStone() && menu::Open();
    const menu::Place place = CurrentPlace();

    CSingleLock lock(&(manager.field_36), FALSE);
    lock.Lock(INFINITE);
    CUIPanel* const pPanel = manager.GetPanel(0);
    if (pPanel != NULL && bDraw != (g_moved == pPanel)) {
        MoveButtons(*pPanel, bDraw ? 1 : -1);
        g_moved = bDraw ? pPanel : NULL;
    }
    if (bDraw != g_drawn || (bDraw && !(place == g_place))) {
        g_drawn = bDraw;
        g_place = place;
        manager.InvalidateRect(NULL);
    }
    lock.Unlock();
}

bool Drawn() { return g_drawn; }

bool Draws(const CUIPanel& panel)
{
    return g_drawn && g_pBaldurChitin->m_pEngineConnection != NULL && panel.m_pManager == g_pBaldurChitin->m_pEngineConnection->GetManager()
        && (panel.m_nID == 0 || iwd2r::BorderSideForPanelID(static_cast<int>(panel.m_nID)) >= 0);
}

bool Draw(const CUIPanel& panel, const RECT& rDirty)
{
    if (!Draws(panel)) {
        return false;
    }

    CVidMode* const pVidMode = g_pChitin->GetCurrentVideoMode();
    DWORD aLight[256];
    for (int i = 0; i < 256; i++) {
        aLight[i] = GetRValue(pVidMode->ApplyBrightnessContrast(RGB(i, i, i)));
        g_light[static_cast<size_t>(i)] = static_cast<uint8_t>(aLight[i]);
    }
    const std::vector<uint32_t>& picture = menu::Coarse(g_place, g_light);

    IDirectDrawSurface* const pBack = pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    DDSURFACEDESC desc = {};
    desc.dwSize = sizeof(desc);
    if (pBack == NULL || pBack->Lock(NULL, &desc, DDLOCK_WAIT, NULL) != DD_OK) {
        return false;
    }
    const int nSize = g_place.size;
    const POINT shift = menu::PanelShift();
    const int nStoneWidth = menu::kPanel.right - menu::kPanel.left;
    const int nStoneHeight = menu::kPanel.bottom - menu::kPanel.top;
    const int nStoneLeft = g_place.left + (menu::kPanel.left + shift.x) * nSize;
    const int nStoneTop = g_place.top + (menu::kPanel.top + shift.y) * nSize;
    const int left = std::max(static_cast<int>(rDirty.left), 0);
    const int right = std::min({ static_cast<int>(rDirty.right), static_cast<int>(desc.dwWidth), g_place.width });
    const int bottom = std::min({ static_cast<int>(rDirty.bottom), static_cast<int>(desc.dwHeight), g_place.height });
    for (int y = std::max(static_cast<int>(rDirty.top), 0); y < bottom && left < right; y++) {
        DWORD* const pRow = reinterpret_cast<DWORD*>(static_cast<BYTE*>(desc.lpSurface) + static_cast<ptrdiff_t>(y) * desc.lPitch);
        std::copy_n(picture.begin() + static_cast<ptrdiff_t>(y) * g_place.width + left, right - left, pRow + left);
        if (y < nStoneTop || y >= nStoneTop + nStoneHeight * nSize) {
            continue;
        }
        const uint32_t* const pStone = g_stone.game.data() + static_cast<ptrdiff_t>((y - nStoneTop) / nSize) * nStoneWidth;
        for (int x = std::max(left, nStoneLeft); x < std::min(right, nStoneLeft + nStoneWidth * nSize); x++) {
            const uint32_t c = pStone[(x - nStoneLeft) / nSize];
            pRow[x] = aLight[c >> 16 & 0xFF] << 16 | aLight[c >> 8 & 0xFF] << 8 | aLight[c & 0xFF];
        }
    }

    // The HD pack's stone goes where its buttons go; nothing of the pack is
    // left beside it.
    ui_art::Composed({}, 0, 0, 0, 0, rDirty, aLight);
    CRect rStone(nStoneLeft, nStoneTop, nStoneLeft + nStoneWidth, nStoneTop + nStoneHeight);
    if (nSize == 1 && !g_stone.fine.empty() && rStone.IntersectRect(rStone, CRect(rDirty))) {
        ui_art::Composed(g_stone.fine, nStoneWidth, nStoneHeight, nStoneLeft, nStoneTop, rStone, aLight);
    }
    pBack->Unlock(desc.lpSurface);
    return true;
}

}
