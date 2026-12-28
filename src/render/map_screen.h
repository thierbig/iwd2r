// What the map screen draws over an area's overview (CUIControlButtonMapArea-
// Map::Render), in the finer pixels of the HD pack's interface art
// (render/ui_art.h): the rim of the unexplored part, the party's rings and the
// view's rectangle. The engine draws them as before; without a pack nothing
// here does anything.
#ifndef IWD2R_RENDER_MAP_SCREEN_H_
#define IWD2R_RENDER_MAP_SCREEN_H_

#include "compat/win_types.h"
#include "render/api.h"

#include <cstdint>
#include <vector>

class CVisibilityMap;

namespace render::map_screen {

// While one lives the engine's lines and ellipses are the map's: it is the
// installed backend, over the one that was. It handles none of them, only lays
// a smooth line over the engine's.
class Marks final : public Backend {
public:
    Marks();
    ~Marks() override;
    Marks(const Marks&) = delete;
    Marks& operator=(const Marks&) = delete;

    void SetClip(const RECT& clip) override;
    bool DrawLine(POINT a, POINT b, COLORREF rgbColor) override;
    bool DrawEllipse(POINT centre, SIZE axes, COLORREF rgbColor) override;
    bool DrawMosaic(const CVidMosaic& mosaic, POINT pos, const RECT& rSrc, DWORD dwFlags) override;
    bool DrawPoints(const POINT* pPoints, int nPoints, COLORREF rgbColor) override;

private:
    Backend* m_pNext = nullptr;
    Backend* m_pBefore = nullptr; // this thread's
    bool m_bInstalled = false;
    RECT m_clip {};
};

// Lives round the drawing of the unexplored part over the map whose corner is
// at ptMap of the back buffer, inside rClip.
class Fog {
public:
    Fog(CVisibilityMap& visibility, POINT ptMap, const RECT& rClip, bool bDoubleSize);
    ~Fog();
    Fog(const Fog&) = delete;
    Fog& operator=(const Fog&) = delete;

private:
    CVisibilityMap& m_visibility;
    POINT m_ptMap;
    RECT m_rClip;
    bool m_bOn;
};

// Which pixels of rPart of the map the engine makes black: a row is rPart's
// width, 1 for black. Outside of the map as at its edge.
std::vector<uint8_t> Unexplored(CVisibilityMap& visibility, const RECT& rPart);

// How black a soft rim makes the finer pixels: covered is width x height, the
// picture without the kRim pixels at each side is kFine times as fine. All that
// is covered stays so but for the corners' tips; the rim is outside.
constexpr int kRim = 9;
std::vector<uint8_t> Soft(const std::vector<uint8_t>& covered, int width, int height);

}

#endif
