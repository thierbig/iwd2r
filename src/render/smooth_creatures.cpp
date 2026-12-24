#define NOMINMAX
#include "render/smooth_creatures.h"

#include <algorithm>
#include <cstdint>
#include <cstring>

#include "CVidInf.h"
#include "platform/sprite_layer.h"

namespace render::smooth_creatures {

void BeginFrame()
{
    if (platform::sprites::Enabled()) {
        platform::sprites::WorldLayer().BeginFrame();
    }
}

Capture::Capture(IDirectDrawSurface** pSurfaces, SIZE size, int x, int y, int nRefPointX, int nRefPointY, const RECT& clip, DWORD dwFlags)
{
    if (!platform::sprites::Enabled() || pSurfaces == NULL || pSurfaces[CVIDINF_SURFACE_BACK] == NULL) {
        return;
    }
    IDirectDrawSurface* const pBack = pSurfaces[CVIDINF_SURFACE_BACK];

    const int left = x - ((dwFlags & 0x10) != 0 ? size.cx - nRefPointX : nRefPointX);
    const int top = y - ((dwFlags & 0x20) != 0 ? size.cy - nRefPointY : nRefPointY);

    DDSURFACEDESC ddsd;
    if (pBack->Lock(NULL, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        return;
    }
    m_width = static_cast<int>(ddsd.dwWidth);
    m_height = static_cast<int>(ddsd.dwHeight);
    pBack->Unlock(NULL);

    m_rect.left = std::max(std::max<LONG>(clip.left, 0), static_cast<LONG>(left));
    m_rect.top = std::max(std::max<LONG>(clip.top, 0), static_cast<LONG>(top));
    m_rect.right = std::min(std::min<LONG>(clip.right, m_width), static_cast<LONG>(left + size.cx));
    m_rect.bottom = std::min(std::min<LONG>(clip.bottom, m_height), static_cast<LONG>(top + size.cy));
    if (m_rect.right <= m_rect.left || m_rect.bottom <= m_rect.top) {
        return;
    }

    m_pBack = pBack;
    if (!Read(&m_before)) {
        m_pBack = nullptr;
    }
}

Capture::~Capture()
{
    std::vector<DWORD> after;
    if (m_pBack == nullptr || !Read(&after)) {
        return;
    }
    const std::vector<uint32_t> before32(m_before.begin(), m_before.end());
    const std::vector<uint32_t> after32(after.begin(), after.end());
    platform::sprites::WorldLayer().Add(m_width, m_height, m_rect, before32, after32);
}

bool Capture::Read(std::vector<DWORD>* pixels)
{
    DDSURFACEDESC ddsd;
    if (m_pBack->Lock(&m_rect, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        return false;
    }
    const size_t w = static_cast<size_t>(m_rect.right - m_rect.left);
    const size_t h = static_cast<size_t>(m_rect.bottom - m_rect.top);
    pixels->resize(w * h);
    for (size_t y = 0; y < h; y++) {
        std::memcpy(pixels->data() + y * w, static_cast<const BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch, w * sizeof(DWORD));
    }
    m_pBack->Unlock(NULL);
    return true;
}

}
