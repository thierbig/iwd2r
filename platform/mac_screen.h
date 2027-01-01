// Internal: the part of a Mac's screen a full-screen window gets. macOS keeps
// such a window below the camera's notch, in the menu bar's place, so a frame
// of the whole screen's height would be shrunk to fit.
#pragma once

#include <algorithm>
#include <cmath>

namespace platform::mac_screen {

#ifdef __APPLE__
// The primary screen's top, in points: how much of it the notch takes (0 for a
// screen without one) and how much the menu bar does (0 while it hides).
void Top(double* safe, double* menu);
#endif

// The height to draw at on a screen of this height. The window begins a point
// or so below the notch; one more is left, as a black line at most, because a
// frame a point too high would lose its whole scale.
inline int BelowNotch(int height, double safe, double menu)
{
    if (safe <= 0)
        return height;
    return std::max(1, height - static_cast<int>(std::ceil(std::max(safe, menu))) - 1);
}

}
