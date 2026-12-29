// The controller's overlay producer (issue #384, P2): the focus highlight for
// the drive-mode target, the menu focus ring and the quick-action and screen
// radial wheels, drawn as a text::Overlay at the output's size and blended by
// the presenter over the finished frame (platform/present.cpp). Labels use
// the embedded scalable faces (platform/text_fonts.h); only the rectangles
// drawn last time and now are cleared and marked dirty, as the text layer
// does.
//
// The engine is not touched: the shapes are mapped from engine screen pixels
// through the frame's placements, and what to draw comes from the controller's
// published OverlayView (platform/gamepad.h).
#pragma once

#include "platform/text_overlay.h"

#include <vector>

namespace platform::gamepad_overlay {

// Whether the controller is active and has something to draw this frame.
bool Active();

// The overlay for this frame at outW x outH, or null when nothing is drawn
// (controller off, no pad, or no target, focus or wheel). The returned overlay
// is owned here and only changes when its content does.
const text::Overlay* Compose(const std::vector<text::Placement>& placements, int outW, int outH);

}
