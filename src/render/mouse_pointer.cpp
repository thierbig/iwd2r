#define NOMINMAX
#include "render/mouse_pointer.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

#include "CBaldurChitin.h"
#include "CInfCursor.h"
#include "CVidCell.h"
#include "CVidInf.h"
#include "platform/classic_look.h"
#include "platform/ddraw_shim.h"
#include "platform/os_pointer.h"
#include "platform/present.h"
#include "platform/ui_layer.h"
#include "platform/window.h"
#include "render/ui_art.h"

namespace render::mouse_pointer {

namespace {

    // Surface 4's size (CVidInf::GetCursorSurfaceSize).
    constexpr int kWidth = 256;
    constexpr int kHeight = 64;
    // Where nothing is drawn: no colour of the pointers.
    constexpr uint32_t kNothing = 0xFC02FAu;

    // What decides the picture.
    struct Look {
        const CVidCell* pCell = NULL;
        std::string sResRef;
        WORD nSequence = 0;
        WORD nFrame = 0;
        INT nNumber = 0;
        COLORREF rgbTint = 0;
        DWORD dwFlags = 0;
        float fScale = 0;
        bool bClassic = false;
        bool operator==(const Look& o) const
        {
            return pCell == o.pCell && sResRef == o.sResRef && nSequence == o.nSequence && nFrame == o.nFrame && nNumber == o.nNumber
                && rgbTint == o.rgbTint && dwFlags == o.dwFlags && fScale == o.fScale && bClassic == o.bClassic;
        }
    };

    // How many of the window's pixels one of the frame's is, at the pointer.
    float ScaleAt(const CPoint& pt)
    {
        float x0 = 0;
        float y0 = 0;
        float x1 = 0;
        float y1 = 0;
        platform::present::FrameToWindow(static_cast<float>(pt.x) + 0.25f, static_cast<float>(pt.y) + 0.25f, &x0, &y0);
        platform::present::FrameToWindow(static_cast<float>(pt.x) + 0.75f, static_cast<float>(pt.y) + 0.25f, &x1, &y1);
        const float scale = (x1 - x0) * 2.0f;
        return scale >= 0.5f && scale <= 8.0f ? scale : static_cast<float>(platform::present::WindowScale());
    }

    class Locked {
    public:
        explicit Locked(IDirectDrawSurface* pSurface)
            : m_pSurface(pSurface)
        {
            m_desc.dwSize = sizeof(m_desc);
            if (m_pSurface != NULL && m_pSurface->Lock(NULL, &m_desc, DDLOCK_WAIT, NULL) != DD_OK)
                m_pSurface = NULL;
        }
        ~Locked()
        {
            if (m_pSurface != NULL)
                m_pSurface->Unlock(m_desc.lpSurface);
        }
        Locked(const Locked&) = delete;
        Locked& operator=(const Locked&) = delete;
        explicit operator bool() const { return m_pSurface != NULL && m_desc.dwWidth >= kWidth && m_desc.dwHeight >= kHeight; }
        uint32_t* Row(int y) const { return static_cast<uint32_t*>(m_desc.lpSurface) + static_cast<ptrdiff_t>(y) * Pitch(); }
        int Width() const { return static_cast<int>(m_desc.dwWidth); }
        int Height() const { return static_cast<int>(m_desc.dwHeight); }
        int Pitch() const { return static_cast<int>(m_desc.lPitch / 4); }

    private:
        IDirectDrawSurface* m_pSurface;
        DDSURFACEDESC m_desc = {};
    };

    uint32_t Straight(uint32_t c)
    {
        const uint32_t a = c >> 24;
        if (a == 0 || a == 255)
            return a == 0 ? 0 : c;
        const auto channel = [&](int shift) { return std::min<uint32_t>(((c >> shift & 0xFF) * 255 + a / 2) / a, 255) << shift; };
        return a << 24 | channel(16) | channel(8) | channel(0);
    }

    // The picture on the surface, w x h of its pixels, at scale; with the finer
    // art, unless the look is the original's.
    platform::os_pointer::Image Enlarged(const Locked& pixels, const platform::ui_layer::Layer* fine, int w, int h, float scale)
    {
        platform::text::Overlay out;
        out.width = std::max(1, static_cast<int>(std::ceil(static_cast<float>(w) * scale)));
        out.height = std::max(1, static_cast<int>(std::ceil(static_cast<float>(h) * scale)));
        out.pixels.assign(static_cast<size_t>(out.width) * static_cast<size_t>(out.height), 0u);
        for (int y = 0; y < out.height; y++) {
            const uint32_t* const pRow = pixels.Row(std::min(static_cast<int>((static_cast<float>(y) + 0.5f) / scale), h - 1));
            for (int x = 0; x < out.width; x++) {
                const uint32_t c = pRow[std::min(static_cast<int>((static_cast<float>(x) + 0.5f) / scale), w - 1)] & 0xFFFFFF;
                if (c != kNothing)
                    out.pixels[static_cast<size_t>(y) * static_cast<size_t>(out.width) + static_cast<size_t>(x)] = 0xFF000000u | c;
            }
        }

        platform::text::Placement at;
        const RECT all = { 0, 0, pixels.Width(), pixels.Height() };
        at.frame = all;
        at.sx = at.sy = scale;
        at.clip = { 0, 0, out.width, out.height };
        static const std::vector<uint32_t> nothing(static_cast<size_t>(kWidth) * kHeight, kNothing);
        RECT drawn = {};
        if (fine != nullptr && pixels.Width() == kWidth && pixels.Height() == kHeight)
            fine->DrawOver(pixels.Row(0), kWidth, kHeight, pixels.Pitch(), nothing, all, all, at, {}, out, &drawn);

        std::transform(out.pixels.begin(), out.pixels.end(), out.pixels.begin(), Straight);
        platform::os_pointer::Image image;
        image.width = out.width;
        image.height = out.height;
        image.pixels = std::move(out.pixels);
        return image;
    }

}

bool Draw(CVidInf& vidInf, CVidCell* pCell, INT nNumber)
{
    // What another thread draws is never the player's screen alone.
    if (!platform::present::OnPresentThread())
        return platform::os_pointer::Shown();

    IDirectDrawSurface* const pSurface = vidInf.pSurfaces[CVIDINF_SURFACE_4];
    // A tool tip is a panel with the game's text on it.
    if (pSurface == NULL || !platform::window::OwnPointer() || g_pChitin->cVideo.m_nBpp != 32 || g_pChitin->cVideo.m_bIs3dAccelerated
        || pCell == &g_pBaldurChitin->GetObjectCursor()->m_vcToolTip || (vidInf.m_dwCursorRenderFlags & CVIDIMG_TRANSLUCENT) != 0) {
        platform::os_pointer::Hide();
        return false;
    }

    CSize size;
    CPoint ptCenter;
    if (!pCell->GetCurrentFrameSize(size, FALSE) || !pCell->GetCurrentCenterPoint(ptCenter, FALSE)) {
        platform::os_pointer::Hide();
        return false;
    }
    int nWidth = size.cx;
    int nHeight = size.cy;
    if (nNumber > 0) {
        // As CVidCell::StoreBackground.
        nWidth = std::max<int>(nWidth, ptCenter.x + 16);
        nHeight = std::max<int>(nHeight, ptCenter.y + 16);
    }
    if (nWidth <= 0 || nHeight <= 0 || nWidth > kWidth || nHeight > kHeight || ptCenter.x < 0 || ptCenter.y < 0 || ptCenter.x >= nWidth || ptCenter.y >= nHeight) {
        platform::os_pointer::Hide();
        return false;
    }

    static Look last;
    Look look;
    look.pCell = pCell;
    look.sResRef = std::string(pCell->GetResRef().GetResRefStr());
    look.nSequence = pCell->GetCurrentSequenceId();
    look.nFrame = pCell->GetCurrentFrameId();
    look.nNumber = nNumber;
    look.rgbTint = pCell->GetTintColor();
    look.dwFlags = vidInf.m_dwCursorRenderFlags;
    look.fScale = ScaleAt(g_pChitin->m_ptPointer);
    look.bClassic = platform::classic_look::Drawn();
    if (look == last && platform::os_pointer::Shown())
        return true;

    {
        const Locked pixels(pSurface);
        if (!pixels) {
            platform::os_pointer::Hide();
            return false;
        }
        for (int y = 0; y < pixels.Height(); y++)
            std::fill_n(pixels.Row(y), pixels.Width(), kNothing);
    }
    static platform::ui_layer::Layer fine;
    fine.Clear();
    {
        const render::ui_art::Elsewhere elsewhere(fine);
        vidInf.RenderPointerImage(pCell, CVIDINF_SURFACE_4, nNumber, ptCenter.x, ptCenter.y, CRect(0, 0, kWidth, kHeight));
    }
    platform::os_pointer::Image image;
    {
        const Locked pixels(pSurface);
        if (pixels)
            image = Enlarged(pixels, look.bClassic ? nullptr : &fine, nWidth, nHeight, look.fScale);
    }
    image.hotX = std::clamp(static_cast<int>((static_cast<float>(ptCenter.x) + 0.5f) * look.fScale), 0, std::max(image.width - 1, 0));
    image.hotY = std::clamp(static_cast<int>((static_cast<float>(ptCenter.y) + 0.5f) * look.fScale), 0, std::max(image.height - 1, 0));
    if (!platform::os_pointer::Show(image))
        return false;
    last = look;
    return true;
}

void Hide() { platform::os_pointer::Hide(); }

}
