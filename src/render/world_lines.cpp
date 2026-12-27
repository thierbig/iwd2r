#define NOMINMAX
#include "render/world_lines.h"

#include <algorithm>
#include <cmath>
#include <cstring>
#include <vector>

#include "CChitin.h"
#include "CVidInf.h"
#include "platform/ddraw_shim.h"
#include "platform/smooth_line.h"
#include "platform/sprite_layer.h"

namespace render::world_lines {

namespace {

    namespace line = platform::smooth_line;

    // The engine is asked for its own line: the guard lets the call through.
    thread_local bool t_own = false;

    line::Point Middle(LONG x, LONG y) { return { static_cast<double>(x) + 0.5, static_cast<double>(y) + 0.5 }; }

    bool IsEmpty(const RECT& r) { return r.right <= r.left || r.bottom <= r.top; }

    // Copies part of the surface to pixels, or back.
    bool Copy(IDirectDrawSurface* pSurface, const RECT& part, std::vector<uint32_t>* pixels, bool back)
    {
        RECT r = part;
        DDSURFACEDESC ddsd = {};
        ddsd.dwSize = sizeof(ddsd);
        if (pSurface->Lock(&r, &ddsd, back ? DDLOCK_WAIT : DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
            return false;
        }
        const size_t w = static_cast<size_t>(part.right - part.left);
        const size_t h = static_cast<size_t>(part.bottom - part.top);
        pixels->resize(w * h);
        for (size_t y = 0; y < h; y++) {
            BYTE* const pRow = static_cast<BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch;
            uint32_t* const pOwn = pixels->data() + y * w;
            std::memcpy(back ? static_cast<void*>(pRow) : pOwn, back ? static_cast<const void*>(pOwn) : pRow, w * sizeof(uint32_t));
        }
        pSurface->Unlock(NULL);
        return true;
    }

    // Has draw (the engine's own drawing) put its line down and lays the
    // smooth one over it. False when there is nothing to do it in.
    template <typename DrawT>
    bool Smooth(const line::Path& path, double thickness, const RECT& clip, COLORREF rgbColor, DrawT draw)
    {
        CVidMode* const pVidMode = g_pChitin->GetCurrentVideoMode();
        IDirectDrawSurface* const pBack = pVidMode->pSurfaces != NULL ? pVidMode->pSurfaces[CVIDINF_SURFACE_BACK] : NULL;
        platform::sprites::Layer& layer = platform::sprites::WorldLayer();
        if (pBack == NULL || layer.Factor() == 0 || g_pChitin->cVideo.m_nBpp != 32) {
            return false;
        }
        DDSURFACEDESC ddsd = {};
        ddsd.dwSize = sizeof(ddsd);
        if (pBack->Lock(NULL, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
            return false;
        }
        const int width = static_cast<int>(ddsd.dwWidth);
        const int height = static_cast<int>(ddsd.dwHeight);
        pBack->Unlock(NULL);

        // A pixel more than the line: the engine's stairs stay inside.
        const RECT reach = line::Bounds(path, thickness + 1);
        const RECT rect = { std::max(std::max<LONG>(clip.left, 0), reach.left), std::max(std::max<LONG>(clip.top, 0), reach.top),
            std::min(std::min<LONG>(clip.right, width), reach.right), std::min(std::min<LONG>(clip.bottom, height), reach.bottom) };
        std::vector<uint32_t> before;
        if (IsEmpty(rect) || !Copy(pBack, rect, &before, false)) {
            return false;
        }
        t_own = true;
        draw(pVidMode);
        t_own = false;
        std::vector<uint32_t> after;
        if (!Copy(pBack, rect, &after, false)) {
            return true;
        }
        const std::vector<uint8_t> cover = line::Cover(path, thickness, rect, layer.Factor());
        const uint32_t colour = static_cast<uint32_t>(GetRValue(rgbColor)) << 16 | static_cast<uint32_t>(GetGValue(rgbColor)) << 8 | GetBValue(rgbColor);
        if (platform::sprites::Direct()) {
            platform::sprites::Layer::AverageLine(layer.Factor(), before, &after, cover, colour, rect.right - rect.left);
            Copy(pBack, rect, &after, true);
        } else {
            layer.AddLine(width, height, rect, before, after, cover, colour);
        }
        return true;
    }

}

Scope::Scope()
    : m_pNext(render::Set(this))
{
}

Scope::~Scope()
{
    if (render::Active() == this) {
        render::Set(m_pNext);
    }
}

void Scope::BeginFrame()
{
    if (m_pNext != nullptr) {
        m_pNext->BeginFrame();
    }
}

void Scope::EndFrame()
{
    if (m_pNext != nullptr) {
        m_pNext->EndFrame();
    }
}

void Scope::SetLayer(Layer layer)
{
    if (m_pNext != nullptr) {
        m_pNext->SetLayer(layer);
    }
}

void Scope::SetClip(const RECT& clip)
{
    m_clip = clip;
    if (m_pNext != nullptr) {
        m_pNext->SetClip(clip);
    }
}

Backend& Scope::OnSurface(int nSurface)
{
    if (m_pNext != nullptr) {
        m_pNext->OnSurface(nSurface);
    }
    return *this;
}

bool Scope::DrawCell(const CVidCell& cell, int nFrame, POINT pos, const CVidPalette* pPalette, DWORD dwFlags, int nTransVal)
{
    return m_pNext != nullptr && m_pNext->DrawCell(cell, nFrame, pos, pPalette, dwFlags, nTransVal);
}

bool Scope::DrawTile(const CVidTile& tile, POINT pos, DWORD dwFlags)
{
    return m_pNext != nullptr && m_pNext->DrawTile(tile, pos, dwFlags);
}

bool Scope::DrawText(const CVidFont& font, const char* pText, POINT pos, DWORD dwFlags)
{
    return m_pNext != nullptr && m_pNext->DrawText(font, pText, pos, dwFlags);
}

bool Scope::DrawLine(POINT a, POINT b, COLORREF rgbColor)
{
    return m_pNext != nullptr && m_pNext->DrawLine(a, b, rgbColor);
}

bool Scope::DrawRect(const RECT& r, COLORREF rgbColor, bool bFill)
{
    return m_pNext != nullptr && m_pNext->DrawRect(r, rgbColor, bFill);
}

bool Scope::DrawEllipse(POINT centre, SIZE axes, COLORREF rgbColor)
{
    if (t_own) {
        return false;
    }
    if (m_pNext != nullptr && m_pNext->DrawEllipse(centre, axes, rgbColor)) {
        return true;
    }
    if (!platform::sprites::Drawing() || axes.cx <= 0 || axes.cy <= 0) {
        return false;
    }
    line::Path path;
    line::AddLines(line::Arc(Middle(centre.x, centre.y), axes.cx, axes.cy, 0, 2 * std::acos(-1.0)), false, &path);
    const CRect rClip(m_clip);
    return Smooth(path, 1, rClip, rgbColor, [&](CVidMode* pVidMode) { pVidMode->DrawEllipse(CPoint(centre), CSize(axes), rClip, rgbColor); });
}

bool Scope::DrawPoly(const POINT* pPoints, int nPoints, COLORREF rgbColor, bool bFill, DWORD dwFlags)
{
    if (t_own) {
        return false;
    }
    if (m_pNext != nullptr && m_pNext->DrawPoly(pPoints, nPoints, rgbColor, bFill, dwFlags)) {
        return true;
    }
    if (bFill || !platform::sprites::Drawing() || nPoints < 2) {
        return false;
    }
    std::vector<line::Point> points;
    std::vector<CPoint> own;
    for (int i = 0; i < nPoints; i++) {
        points.push_back(Middle(pPoints[i].x, pPoints[i].y));
        own.emplace_back(pPoints[i]);
    }
    line::Path path;
    line::AddLines(points, true, &path);
    // The clip is mostly the polygon's own box; half of a line along its edge
    // is outside of it.
    const RECT bounds = line::Bounds(path, 1);
    const CRect rClip(m_clip);
    RECT clip = m_clip;
    clip.left -= bounds.left >= clip.left - 3 ? 1 : 0;
    clip.top -= bounds.top >= clip.top - 3 ? 1 : 0;
    clip.right += bounds.right <= clip.right + 3 ? 1 : 0;
    clip.bottom += bounds.bottom <= clip.bottom + 3 ? 1 : 0;
    return Smooth(path, 1, clip, rgbColor, [&](CVidMode* pVidMode) { pVidMode->OutlinePoly(own.data(), static_cast<SHORT>(nPoints), rClip, rgbColor, CPoint(0, 0)); });
}

bool Scope::Fade(int nAmount) { return m_pNext != nullptr && m_pNext->Fade(nAmount); }

bool Scope::Flash(const RECT& r, COLORREF rgbColor) { return m_pNext != nullptr && m_pNext->Flash(r, rgbColor); }

bool Scope::DrawMosaic(const CVidMosaic& mosaic, POINT pos, const RECT& rSrc, DWORD dwFlags)
{
    return m_pNext != nullptr && m_pNext->DrawMosaic(mosaic, pos, rSrc, dwFlags);
}

bool Scope::DrawBitmap(const CVidBitmap& bitmap, POINT pos, DWORD dwFlags)
{
    return m_pNext != nullptr && m_pNext->DrawBitmap(bitmap, pos, dwFlags);
}

bool Scope::DrawParticle(const CParticle& particle, POINT origin, DWORD dwFlags, int nBlobSize)
{
    return m_pNext != nullptr && m_pNext->DrawParticle(particle, origin, dwFlags, nBlobSize);
}

bool Scope::DrawPoints(const POINT* pPoints, int nPoints, COLORREF rgbColor)
{
    return m_pNext != nullptr && m_pNext->DrawPoints(pPoints, nPoints, rgbColor);
}

bool Scope::DrawPolyLine(const POINT* pPoints, int nPoints, COLORREF rgbColor, int nThickness)
{
    if (t_own) {
        return false;
    }
    if (m_pNext != nullptr && m_pNext->DrawPolyLine(pPoints, nPoints, rgbColor, nThickness)) {
        return true;
    }
    if (!platform::sprites::Drawing() || nPoints < 2 || nThickness < 1) {
        return false;
    }
    // A thick line of the engine's is a pixel thicker, half a pixel up and left.
    const double aside = nThickness > 1 ? 0.5 : 0;
    std::vector<line::Point> points;
    std::vector<POINT> own(pPoints, pPoints + nPoints);
    for (const POINT& p : own) {
        const line::Point middle = Middle(p.x, p.y);
        points.push_back({ middle.x - aside, middle.y - aside });
    }
    line::Path path;
    line::AddLines(points, false, &path);
    CRect rClip(m_clip);
    return Smooth(path, nThickness > 1 ? nThickness + 1 : 1, m_clip, rgbColor,
        [&](CVidMode* pVidMode) { pVidMode->PolyLine(CVIDINF_SURFACE_BACK, rClip, own.data(), nPoints, rgbColor, nThickness); });
}

bool Scope::DrawRecticle(const CVIDMODE_RECTICLE_DESCRIPTION& desc, COLORREF rgbColor)
{
    if (t_own) {
        return false;
    }
    if (m_pNext != nullptr && m_pNext->DrawRecticle(desc, rgbColor)) {
        return true;
    }
    const int nAxisX = desc.xAxis;
    const int nAxisY = desc.yAxis;
    if (!platform::sprites::Drawing() || nAxisX <= 0 || nAxisY <= 0) {
        return false;
    }
    // Four pieces of the ellipse moved apart, each with two lines to its point
    // (CVidMode::DrawRecticle32); each reaches to where the ellipse's slope is
    // one, less the gap.
    const double diagonal = std::sqrt(static_cast<double>(nAxisX) * nAxisX + static_cast<double>(nAxisY) * nAxisY);
    const double across = std::clamp((nAxisX * nAxisX / diagonal - 1 - desc.xGap) / nAxisX, 0.0, 1.0);
    const double down = std::clamp((nAxisY * nAxisY / diagonal - desc.yGap) / nAxisY, 0.0, 1.0);
    const double kQuarter = std::acos(0.0);
    const line::Point centre = Middle(desc.ptCenter.x, desc.ptCenter.y);
    line::Path path;
    for (int nSide = 0; nSide < 4; nSide++) {
        const bool bBeside = nSide % 2 == 0; // right, below, left, above
        const int nSign = nSide < 2 ? 1 : -1;
        const double middle = nSide * kQuarter;
        const double half = std::asin(bBeside ? down : across);
        const line::Point from = bBeside ? line::Point { centre.x + nSign * desc.piePieceXOffset, centre.y } : line::Point { centre.x, centre.y + nSign * desc.piePieceYOffset };
        std::vector<line::Point> points = line::Arc(from, nAxisX, nAxisY, middle - half, middle + half);
        points.push_back(bBeside ? line::Point { from.x + nSign * (nAxisX - desc.piePiecePtXOffset), centre.y }
                                 : line::Point { centre.x, from.y + nSign * (nAxisY - desc.piePiecePtYOffset) });
        line::AddLines(points, true, &path);
    }
    const CRect rClip(m_clip);
    return Smooth(path, 1, rClip, rgbColor, [&](CVidMode* pVidMode) { pVidMode->DrawRecticle(desc, rClip, rgbColor); });
}

}
