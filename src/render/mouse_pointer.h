// The game's pointer as the system's (platform/os_pointer.h): its cell, what it
// carries and the count on it, at the size and in the HD pack's art the frame
// would show them.
#pragma once

#include "compat/win_types.h"

class CVidCell;
class CVidInf;

namespace render::mouse_pointer {

// Instead of drawing the pointer into the frame. False when it has to be drawn
// there: the option is off, the mouse is not the player's own or not over the
// window, or it is a tool tip or a thing the system can't show. pCell is
// CVidInf's, locked by its caller. Uses surface 4.
bool Draw(CVidInf& vidInf, CVidCell* pCell, INT nNumber);

// The frame has no pointer.
void Hide();

}
