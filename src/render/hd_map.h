// HD maps: hands platform/map_layer the area tiles CInfinity::Render draws
// that the HD pack has at 4x (an iwd2r option, Program Options/HD Pack; with
// no maps in the pack nothing here does anything).
#ifndef IWD2R_RENDER_HD_MAP_H_
#define IWD2R_RENDER_HD_MAP_H_

#include "compat/win_types.h"

class CInfTileSet;
class CVidMode;

namespace render::hd_map {

// The next CInfinity::Render is drawn over by the one after it: it notes no
// tile.
void SkipPass();
// CInfinity::Render starts a frame.
void BeginFrame();
// CInfTileSet::Render put a tile with its corner at (x, y) of nSurface, seen
// inside rDest.
void Note(CInfTileSet& tiles, INT nSurface, INT nTile, INT x, INT y, const RECT& rDest);
// All tiles are down and nothing stands on them yet.
void EndTiles(CVidMode* pVidMode);

}

#endif
