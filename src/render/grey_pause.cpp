#define NOMINMAX
#include "render/grey_pause.h"

#include "CVidInf.h"
#include "CVidMode.h"
#include "platform/classic_look.h"

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <cstring>
#include <utility>

namespace render::grey_pause {

namespace grey = platform::grey_pause;

namespace {

    thread_local bool t_drawing = false;

    // A circle's pixel, and its colour when it was drawn.
    struct Spot {
        LONG x = 0;
        LONG y = 0;
        uint32_t colour = 0;
    };

    // The main thread's.
    grey::Fade g_fade;
    double g_grey = 0;
    std::vector<Spot> g_spots;

    // Whether seen is colour, or that with a shadow on it. Whoever stands on it
    // has other colours.
    bool Shows(uint32_t seen, uint32_t colour)
    {
        const auto channel = [](uint32_t pixel, int shift) { return static_cast<int>(pixel >> shift & 0xFF); };
        int most = 0;
        int left = 0;
        for (const int shift : { 0, 8, 16 }) {
            if (channel(colour, shift) > most) {
                most = channel(colour, shift);
                left = channel(seen, shift);
            }
        }
        if (most == 0 || left > most || left * 5 < most * 2) {
            return false;
        }
        for (const int shift : { 0, 8, 16 }) {
            if (std::abs(channel(seen, shift) - channel(colour, shift) * left / most) > 8) {
                return false;
            }
        }
        return true;
    }

    // The pixels of rect, which is cut to the surface.
    bool Read(CVidMode& vidMode, RECT* rect, std::vector<uint32_t>* out)
    {
        IDirectDrawSurface* const pBack = vidMode.pSurfaces[CVIDINF_SURFACE_BACK];
        DDSURFACEDESC ddsd = {};
        ddsd.dwSize = sizeof(ddsd);
        if (pBack == nullptr || pBack->Lock(NULL, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
            return false;
        }
        *rect = { std::max<LONG>(rect->left, 0), std::max<LONG>(rect->top, 0), std::min(rect->right, static_cast<LONG>(ddsd.dwWidth)), std::min(rect->bottom, static_cast<LONG>(ddsd.dwHeight)) };
        const bool any = rect->left < rect->right && rect->top < rect->bottom;
        if (any) {
            const size_t w = static_cast<size_t>(rect->right - rect->left);
            out->resize(w * static_cast<size_t>(rect->bottom - rect->top));
            for (LONG y = rect->top; y < rect->bottom; y++) {
                std::memcpy(out->data() + static_cast<size_t>(y - rect->top) * w, static_cast<const BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch + rect->left * 4, w * 4);
            }
        }
        pBack->Unlock(NULL);
        return any;
    }

}

bool Wanted() { return grey::On() && !platform::classic_look::Drawn(); }

void Begin(bool paused)
{
    const auto now = std::chrono::steady_clock::now().time_since_epoch();
    g_grey = g_fade.Next(paused, static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::milliseconds>(now).count()));
    g_spots.clear();
    t_drawing = g_grey > 0;
}

std::shared_ptr<const grey::Scene> End(const uint32_t* world, int width, int height, int pitch)
{
    t_drawing = false;
    if (g_grey <= 0) {
        return nullptr;
    }
    auto scene = std::make_shared<grey::Scene>();
    scene->grey = g_grey;
    scene->width = width;
    for (const Spot& spot : g_spots) {
        if (spot.x < width && spot.y < height && Shows(world[static_cast<ptrdiff_t>(spot.y) * pitch + spot.x], spot.colour)) {
            scene->kept.push_back(static_cast<uint32_t>(spot.y) * static_cast<uint32_t>(width) + static_cast<uint32_t>(spot.x));
        }
    }
    return scene;
}

Circle::Circle(CVidMode& vidMode, const RECT& rect)
    : m_vidMode(vidMode)
    , m_rect(rect)
{
    if (grey::On() && t_drawing && !Read(vidMode, &m_rect, &m_before)) {
        m_before.clear();
    }
}

Circle::~Circle()
{
    static std::vector<uint32_t> after; // the main thread's
    if (m_before.empty() || !Read(m_vidMode, &m_rect, &after) || after.size() != m_before.size()) {
        return;
    }
    const size_t w = static_cast<size_t>(m_rect.right - m_rect.left);
    for (size_t i = 0; i < after.size(); i++) {
        if (after[i] != m_before[i]) {
            g_spots.push_back({ m_rect.left + static_cast<LONG>(i % w), m_rect.top + static_cast<LONG>(i / w), after[i] });
        }
    }
}

}
