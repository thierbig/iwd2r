// WASD Panning in the world screen (platform/wasd.h). Everything here runs on
// the thread that reads the engine's keys.
#ifndef IWD2R_RENDER_WASD_PANNING_H_
#define IWD2R_RENDER_WASD_PANNING_H_

#include "compat/win_types.h"

class CScreenWorld;

namespace render::wasd_panning {

// CScreenWorld::OnKeyDown, a key no text field took: true when it pans and is
// no hotkey.
bool TakesKey(const CScreenWorld& world, BYTE nKey);

// Each tick of the world screen, after its keys: scrolls while one is held.
void Update(CScreenWorld& world);

}

#endif
