#define NOMINMAX
#include "render/map_screen.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <optional>

#include "CChitin.h"
#include "CVidInf.h"
#include "CVisibility.h"
#include "platform/ddraw_shim.h"
#include "platform/smooth_line.h"
#include "platform/ui_layer.h"
#include "render/ui_art.h"

namespace render::map_screen {

namespace {

    namespace line = platform::smooth_line;
    using platform::ui_layer::kFine;

    // A square of the map that is explored or not, in the overview's pixels.
    const int kSquare = 4;

    // The engine is asked for its own line: the guard lets the call through.
    thread_local bool t_own = false;

    CVidInf& Screen() { return *static_cast<CVidInf*>(g_pChitin->GetCurrentVideoMode()); }

    uint32_t Rgb(COLORREF c) { return static_cast<uint32_t>(GetRValue(c)) << 16 | static_cast<uint32_t>(GetGValue(c)) << 8 | GetBValue(c); }

    line::Point Middle(POINT p) { return { p.x + 0.5, p.y + 0.5 }; }

    // The back buffer, locked for reading while this lives.
    class Back {
    public:
        Back()
            : m_pSurface(Screen().pSurfaces[CVIDINF_SURFACE_BACK])
        {
            m_desc.dwSize = sizeof(m_desc);
            if (m_pSurface != NULL && m_pSurface->Lock(NULL, &m_desc, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK)
                m_pSurface = NULL;
        }
        ~Back()
        {
            if (m_pSurface != NULL)
                m_pSurface->Unlock(m_desc.lpSurface);
        }
        Back(const Back&) = delete;
        Back& operator=(const Back&) = delete;
        explicit operator bool() const { return m_pSurface != NULL; }
        CRect Rect() const { return CRect(0, 0, static_cast<int>(m_desc.dwWidth), static_cast<int>(m_desc.dwHeight)); }
        void Before(const RECT& r) const
        {
            platform::ui_layer::Frame().Before(r, Data(), Rect().Width(), Rect().Height(), Pitch());
        }
        void Put(const platform::ui_layer::Draw& draw) const
        {
            platform::ui_layer::Frame().Put(draw, Data(), Rect().Width(), Rect().Height(), Pitch());
        }
        std::vector<uint32_t> Pixels(const CRect& r) const
        {
            std::vector<uint32_t> out;
            for (LONG y = r.top; y < r.bottom; y++) {
                const uint32_t* const row = Data() + static_cast<ptrdiff_t>(y) * Pitch();
                out.insert(out.end(), row + r.left, row + r.right);
            }
            return out;
        }

    private:
        const uint32_t* Data() const { return static_cast<const uint32_t*>(m_desc.lpSurface); }
        int Pitch() const { return static_cast<int>(m_desc.lPitch / 4); }
        IDirectDrawSurface* m_pSurface;
        DDSURFACEDESC m_desc = {};
    };

    // Has draw (the engine's own drawing) put its line down and lays the
    // smooth one over it. False when there is nothing to do it in.
    template <typename DrawT>
    bool Smooth(const line::Path& path, const RECT& clip, COLORREF rgbColor, DrawT draw)
    {
        const Back back;
        if (!back)
            return false;
        // A pixel more than the line: the engine's stairs stay inside.
        CRect r(line::Bounds(path, 2));
        r.IntersectRect(r, CRect(clip));
        r.IntersectRect(r, back.Rect());
        if (r.IsRectEmpty())
            return false;
        back.Before(r);
        const std::vector<uint32_t> before = back.Pixels(r);
        t_own = true;
        draw();
        t_own = false;
        // The same line again, without the map under it: it is there already.
        if (back.Pixels(r) == before)
            return true;
        const std::vector<uint8_t> cover = line::Cover(path, 1, r, kFine);
        std::vector<uint32_t> pixels(cover.size());
        for (size_t i = 0; i < pixels.size(); i++)
            pixels[i] = static_cast<uint32_t>(cover[i]) << 24 | Rgb(rgbColor);
        platform::ui_layer::Draw piece;
        piece.pixels = pixels.data();
        piece.width = r.Width();
        piece.height = r.Height();
        piece.opaque = false;
        piece.x = r.left;
        piece.y = r.top;
        piece.clip = r;
        back.Put(piece);
        return true;
    }

}

Marks::Marks()
{
    if (ui_art::Usable()) {
        m_pNext = render::Active();
        m_pBefore = render::SetHere(this);
        m_bInstalled = true;
    }
}

Marks::~Marks()
{
    if (m_bInstalled)
        render::SetHere(m_pBefore);
}

void Marks::SetClip(const RECT& clip)
{
    m_clip = clip;
    if (m_pNext != nullptr)
        m_pNext->SetClip(clip);
}

bool Marks::DrawLine(POINT a, POINT b, COLORREF rgbColor)
{
    if (t_own)
        return false;
    if (m_pNext != nullptr && m_pNext->DrawLine(a, b, rgbColor))
        return true;
    const CPoint ptLocked = Screen().m_rLockedRect.TopLeft();
    CRect rClip(m_clip);
    rClip.OffsetRect(-ptLocked.x, -ptLocked.y);
    line::Path path;
    line::AddLines({ Middle(a), Middle(b) }, false, &path);
    return Smooth(path, m_clip, rgbColor, [&] { Screen().BKRenderLine(a.x - ptLocked.x, a.y - ptLocked.y, b.x - ptLocked.x, b.y - ptLocked.y, rClip, rgbColor); });
}

bool Marks::DrawEllipse(POINT centre, SIZE axes, COLORREF rgbColor)
{
    if (t_own)
        return false;
    if (m_pNext != nullptr && m_pNext->DrawEllipse(centre, axes, rgbColor))
        return true;
    if (axes.cx <= 0 || axes.cy <= 0)
        return false;
    const CPoint ptLocked = Screen().m_rLockedRect.TopLeft();
    CRect rClip(m_clip);
    rClip.OffsetRect(-ptLocked.x, -ptLocked.y);
    line::Path path;
    line::AddLines(line::Arc(Middle(centre), axes.cx, axes.cy, 0, 2 * std::acos(-1.0)), false, &path);
    return Smooth(path, m_clip, rgbColor, [&] { Screen().BKRenderEllipse(CPoint(centre) - ptLocked, CSize(axes), rClip, rgbColor); });
}

bool Marks::DrawMosaic(const CVidMosaic& mosaic, POINT pos, const RECT& rSrc, DWORD dwFlags)
{
    return m_pNext != nullptr && m_pNext->DrawMosaic(mosaic, pos, rSrc, dwFlags);
}

bool Marks::DrawPoints(const POINT* pPoints, int nPoints, COLORREF rgbColor)
{
    return m_pNext != nullptr && m_pNext->DrawPoints(pPoints, nPoints, rgbColor);
}

std::vector<uint8_t> Unexplored(CVisibilityMap& visibility, const RECT& rPart)
{
    const int nAcross = visibility.m_nWidth;
    const int nDown = visibility.m_nHeight;
    std::vector<uint8_t> out;
    if (nAcross <= 0 || nDown <= 0)
        return out;
    out.reserve(static_cast<size_t>(rPart.right - rPart.left) * static_cast<size_t>(rPart.bottom - rPart.top));
    const auto square = [&](int x, int y) -> int { // as RenderFogOfWar: what of the square is black
        const LONG nTile = nAcross * y + x;
        const int code = visibility.GetSubTileCode(nTile) & 0xF;
        return code == 15 && visibility.IsTileExplored(nTile) ? 0 : code;
    };
    std::vector<int> codes(static_cast<size_t>(nAcross));
    int nRow = -1;
    for (LONG py = rPart.top; py < rPart.bottom; py++) {
        const int y = std::clamp(static_cast<int>(py), 0, nDown * kSquare - 1);
        if (y / kSquare != nRow) {
            nRow = y / kSquare;
            for (int i = 0; i < nAcross; i++)
                codes[static_cast<size_t>(i)] = square(i, nRow);
        }
        const int row = y % kSquare;
        for (LONG px = rPart.left; px < rPart.right; px++) {
            const int x = std::clamp(static_cast<int>(px), 0, nAcross * kSquare - 1);
            const int column = x % kSquare;
            bool black = false;
            switch (codes[static_cast<size_t>(x / kSquare)]) {
            case 7:
                black = column <= row;
                break;
            case 11:
                black = row + column < kSquare;
                break;
            case 13:
                black = column >= row;
                break;
            case 14:
                black = row + column > kSquare - 1;
                break;
            case 15:
                black = true;
                break;
            default:
                break;
            }
            out.push_back(black ? 1 : 0);
        }
    }
    return out;
}

std::vector<uint8_t> Soft(const std::vector<uint8_t>& covered, int width, int height)
{
    // Spread over kRim - 1 pixels to each side, then between the pixels.
    static const std::array<float, 2 * kRim - 1> weights = [] {
        std::array<float, 2 * kRim - 1> w {};
        float sum = 0;
        for (int i = 0; i < 2 * kRim - 1; i++) {
            const float d = static_cast<float>(i - kRim + 1);
            w[static_cast<size_t>(i)] = std::exp(-d * d / 18.0f);
            sum += w[static_cast<size_t>(i)];
        }
        for (float& v : w)
            v /= sum;
        return w;
    }();
    const auto stride = static_cast<size_t>(width);
    std::vector<float> across(covered.size());
    std::vector<float> both(covered.size());
    for (size_t y = 0; y < static_cast<size_t>(height); y++) {
        for (size_t x = kRim - 1; x + kRim - 1 < stride; x++) {
            float sum = 0;
            for (size_t i = 0; i < weights.size(); i++)
                sum += weights[i] * static_cast<float>(covered[y * stride + x + i - kRim + 1]);
            across[y * stride + x] = sum;
        }
    }
    for (size_t y = kRim - 1; y + kRim - 1 < static_cast<size_t>(height); y++) {
        for (size_t i = 0; i < weights.size(); i++) {
            const float* const from = across.data() + (y + i - kRim + 1) * stride;
            for (size_t x = 0; x < stride; x++)
                both[y * stride + x] += weights[i] * from[x];
        }
    }
    const int nWide = (width - 2 * kRim) * kFine;
    const int nHigh = (height - 2 * kRim) * kFine;
    std::vector<uint8_t> out;
    out.reserve(static_cast<size_t>(nWide) * static_cast<size_t>(nHigh));
    for (int fy = 0; fy < nHigh; fy++) {
        const float at = (static_cast<float>(fy) + 0.5f) / kFine - 0.5f + kRim;
        const int y = static_cast<int>(at);
        const float dy = at - static_cast<float>(y);
        const float* const upper = both.data() + static_cast<size_t>(y) * stride;
        const float* const lower = upper + stride;
        for (int fx = 0; fx < nWide; fx++) {
            const float across4 = (static_cast<float>(fx) + 0.5f) / kFine - 0.5f + kRim;
            const int x = static_cast<int>(across4);
            const float dx = across4 - static_cast<float>(x);
            const float v = (upper[x] * (1 - dx) + upper[x + 1] * dx) * (1 - dy) + (lower[x] * (1 - dx) + lower[x + 1] * dx) * dy;
            // Black where at least half of what is around is; then a soft end.
            const float t = std::min(v * 2, 1.0f);
            out.push_back(static_cast<uint8_t>(t * t * (3 - 2 * t) * 255 + 0.5f));
        }
    }
    return out;
}

Fog::Fog(CVisibilityMap& visibility, POINT ptMap, const RECT& rClip, bool bDoubleSize)
    : m_visibility(visibility)
    , m_ptMap(ptMap)
    , m_rClip(rClip)
    , m_bOn(!bDoubleSize && ui_art::Usable())
{
    if (!m_bOn)
        return;
    const Back back;
    if (back)
        back.Before(m_rClip);
    ui_art::Aside(true);
}

Fog::~Fog()
{
    if (!m_bOn)
        return;
    ui_art::Aside(false);
    const Back back;
    CRect rAll;
    if (!back || !rAll.IntersectRect(CRect(m_rClip), back.Rect()))
        return;
    const uint32_t rgb = Rgb(Screen().ApplyBrightnessContrast(RGB(3, 1, 3)));
    CRect rPart(rAll);
    rPart.InflateRect(kRim, kRim);
    const int nWide = rPart.Width();
    rPart.OffsetRect(-m_ptMap.x, -m_ptMap.y);
    const std::vector<uint8_t> covered = Unexplored(m_visibility, rPart);
    if (covered.empty())
        return;
    // In small pieces: most are all black or not at all.
    const int kPiece = 16;
    std::vector<uint8_t> near;
    std::vector<uint32_t> pixels;
    for (int y = 0; y < rAll.Height(); y += kPiece) {
        for (int x = 0; x < rAll.Width(); x += kPiece) {
            const int w = std::min(kPiece, rAll.Width() - x);
            const int h = std::min(kPiece, rAll.Height() - y);
            near.clear();
            for (int row = y; row < y + h + 2 * kRim; row++) {
                const auto from = covered.begin() + static_cast<ptrdiff_t>(row) * nWide + x;
                near.insert(near.end(), from, from + w + 2 * kRim);
            }
            const auto black = std::count(near.begin(), near.end(), static_cast<uint8_t>(1));
            CRect rPiece(rAll.left + x, rAll.top + y, rAll.left + x + w, rAll.top + y + h);
            if (black == 0)
                continue;
            if (black == static_cast<ptrdiff_t>(near.size())) {
                platform::ui_layer::Frame().Forget(rPiece);
                continue;
            }
            const std::vector<uint8_t> soft = Soft(near, w + 2 * kRim, h + 2 * kRim);
            pixels.resize(soft.size());
            for (size_t i = 0; i < soft.size(); i++)
                pixels[i] = static_cast<uint32_t>(soft[i]) << 24 | rgb;
            platform::ui_layer::Draw draw;
            draw.pixels = pixels.data();
            draw.width = w;
            draw.height = h;
            draw.opaque = false;
            draw.x = rPiece.left;
            draw.y = rPiece.top;
            draw.clip = rPiece;
            back.Put(draw);
        }
    }
}

}
