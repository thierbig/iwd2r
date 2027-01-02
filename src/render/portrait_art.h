// The HD pack's portraits (platform/portraits.h, an iwd2r option): tells the
// presenter where the engine drew a portrait the pack has.
#ifndef IWD2R_RENDER_PORTRAIT_ART_H_
#define IWD2R_RENDER_PORTRAIT_ART_H_

#include "compat/win_types.h"

class CVidBitmap;

namespace render::portrait_art {

// CVidBitmap::RenderDirect drew the part rDrawn of a bitmap whose corner is
// at (x, y) of nSurface. Does nothing without a pack.
void Drawn(CVidBitmap& bitmap, INT nSurface, INT x, INT y, const RECT& rDrawn, DWORD dwFlags);

// A panel drew its mosaic over rDirty: no portrait is left where it did. Where
// the mosaic lets through what was there, another panel's portraits stay (#434:
// the inventory's is as large as the screen, with a hole over the party's).
void Covered(const RECT& rDirty);

}

#endif
