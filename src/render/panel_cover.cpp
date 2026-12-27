#define NOMINMAX
#include "render/panel_cover.h"

#include <cstring>

#include "CVidInf.h"
#include "CVidMode.h"
#include "ScreenLayout.h"
#include "platform/ddraw_shim.h"
#include "render/text_capture.h"
#include "render/ui_art.h"

namespace render::panel_cover {

namespace {

    // Runs fn(row, bytes) for each row of r on the surface. False when it
    // cannot be locked or r is not on it.
    template <typename Fn>
    bool Rows(CVidMode* pVidMode, int nSurface, const RECT& r, Fn fn)
    {
        IDirectDrawSurface* const pSurface = pVidMode->pSurfaces[nSurface];
        DDSURFACEDESC ddsd = {};
        ddsd.dwSize = sizeof(ddsd);
        if (pSurface == NULL || pSurface->Lock(NULL, &ddsd, DDLOCK_WAIT, NULL) != DD_OK) {
            return false;
        }
        const size_t size = ddsd.ddpfPixelFormat.dwRGBBitCount / 8;
        const bool inside = r.left >= 0 && r.top >= 0 && r.right <= static_cast<LONG>(ddsd.dwWidth) && r.bottom <= static_cast<LONG>(ddsd.dwHeight);
        for (LONG y = r.top; inside && y < r.bottom; y++) {
            fn(static_cast<uint8_t*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch + r.left * size, (r.right - r.left) * size);
        }
        pSurface->Unlock(ddsd.lpSurface);
        return inside;
    }

}

Cover::Cover(CVidMode* pVidMode, int nSurface)
    : m_pVidMode(pVidMode)
    , m_nSurface(nSurface)
{
    const iwd2r::WorldPanels world = iwd2r::CurrentWorldPanels();
    render::ui_art::AreaBegins(world.panels);
    if (world.panels.right <= world.panels.left) {
        return;
    }
    if (Rows(pVidMode, nSurface, world.panels, [this](const uint8_t* row, size_t bytes) { m_kept.insert(m_kept.end(), row, row + bytes); })) {
        m_cover = world.cover;
        m_panels = world.panels;
        render::text_capture::SetCovered(m_cover);
    }
}

Cover::~Cover()
{
    render::ui_art::AreaEnds();
    if (m_kept.empty()) {
        return;
    }
    render::text_capture::SetCovered({});
    // Nothing of the area may show through panels that are shown larger than
    // they are in the frame.
    if (!EqualRect(&m_cover, &m_panels)) {
        Rows(m_pVidMode, m_nSurface, m_cover, [](uint8_t* row, size_t bytes) { std::memset(row, 0, bytes); });
    }
    const uint8_t* from = m_kept.data();
    Rows(m_pVidMode, m_nSurface, m_panels, [&from](uint8_t* row, size_t bytes) {
        std::memcpy(row, from, bytes);
        from += bytes;
    });
}

}
