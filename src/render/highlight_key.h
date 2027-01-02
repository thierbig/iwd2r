// Highlight Key in the world screen (platform/highlight_key.h).
#ifndef IWD2R_RENDER_HIGHLIGHT_KEY_H_
#define IWD2R_RENDER_HIGHLIGHT_KEY_H_

#include "compat/win_types.h"

class CScreenWorld;

namespace render::highlight_key {

// Whether doors and containers show: the world screen's Alt, or the key in its
// place.
bool Shows(CScreenWorld& world);

// CScreenWorld::OnKeyDown, a key no text field took: true for the key in Alt's
// place, which is no hotkey then, except with Ctrl or Shift.
bool TakesKey(const CScreenWorld& world, BYTE nKey);

// Each tick of the world screen, after its keys, on the thread that reads them.
void Update(const CScreenWorld& world);

}

#endif
