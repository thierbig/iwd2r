// HD maps: hands platform/map_layer the area tiles CInfinity::Render draws
// that the HD pack has at 4x (an iwd2r option, Program Options/HD Pack; with
// no maps in the pack nothing here does anything).
#ifndef IWD2R_RENDER_HD_MAP_H_
#define IWD2R_RENDER_HD_MAP_H_

#include "CInfinity.h"
#include "compat/win_types.h"

class CVidMode;
class CVisibilityMap;

namespace render::hd_map {

// The next CInfinity::Render is drawn over by the one after it: it notes no
// tile.
void SkipPass();
// Whether this pass is that one.
bool Skipped();
// CInfinity::Render starts a frame.
void BeginFrame();
// CInfTileSet::Render put a tile with its corner at (x, y) of nSurface, seen
// inside rDest, with the fog of tileCode in it. The fog's dither is shown as a
// smooth shade, also over a tile that the pack does not have.
void Note(CInfTileSet& tiles, INT nSurface, INT nTile, INT x, INT y, const RECT& rDest, const TILE_CODE& tileCode);
// All tiles are down and nothing stands on them yet; map is what their fog
// was made from.
void EndTiles(CInfinity& view, CVidMode* pVidMode, CVisibilityMap& map);

}

#endif
