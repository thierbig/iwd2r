// The lines of the world view (the circles under the creatures, the mark of a
// target, the outlines of doors, containers and traps, lightning) in the finer
// pixels of World Scale 2 and up, on whenever those are (Smooth Creatures, an
// iwd2r option). The engine draws them as before; what it drew is handed to
// platform::sprites' layer as a smooth line of the same place, colour and
// thickness. In a view that has no room for finer pixels (sprites::Direct) the
// line's averages go into the picture instead.
#ifndef IWD2R_RENDER_WORLD_LINES_H_
#define IWD2R_RENDER_WORLD_LINES_H_

#include "render/api.h"

namespace render::world_lines {

// While one lives the engine's lines are the world's: it is the installed
// backend, over the one that was, which still gets everything else.
class Scope final : public Backend {
public:
    Scope();
    ~Scope() override;
    Scope(const Scope&) = delete;
    Scope& operator=(const Scope&) = delete;

    void BeginFrame() override;
    void EndFrame() override;
    void SetLayer(Layer layer) override;
    void SetClip(const RECT& clip) override;
    Backend& OnSurface(int nSurface) override;
    bool DrawCell(const CVidCell& cell, int nFrame, POINT pos, const CVidPalette* pPalette, DWORD dwFlags, int nTransVal) override;
    bool DrawTile(const CVidTile& tile, POINT pos, DWORD dwFlags) override;
    bool DrawText(const CVidFont& font, const char* pText, POINT pos, DWORD dwFlags) override;
    bool DrawLine(POINT a, POINT b, COLORREF rgbColor) override;
    bool DrawRect(const RECT& r, COLORREF rgbColor, bool bFill) override;
    bool DrawEllipse(POINT centre, SIZE axes, COLORREF rgbColor) override;
    bool DrawPoly(const POINT* pPoints, int nPoints, COLORREF rgbColor, bool bFill, DWORD dwFlags) override;
    bool Fade(int nAmount) override;
    bool Flash(const RECT& r, COLORREF rgbColor) override;
    bool DrawMosaic(const CVidMosaic& mosaic, POINT pos, const RECT& rSrc, DWORD dwFlags) override;
    bool DrawBitmap(const CVidBitmap& bitmap, POINT pos, DWORD dwFlags) override;
    bool DrawParticle(const CParticle& particle, POINT origin, DWORD dwFlags, int nBlobSize) override;
    bool DrawPoints(const POINT* pPoints, int nPoints, COLORREF rgbColor) override;
    bool DrawPolyLine(const POINT* pPoints, int nPoints, COLORREF rgbColor, int nThickness) override;
    bool DrawRecticle(const CVIDMODE_RECTICLE_DESCRIPTION& desc, COLORREF rgbColor) override;

private:
    Backend* m_pNext;
    Backend* m_pBefore; // this thread's
    RECT m_clip {};
};

}

#endif
