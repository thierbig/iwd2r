// The world shown through the camera zoom (Program Options/Zoom,
// src/render/world_zoom): the picture the engine drew into a surface of its
// own, one world pixel a pixel, and where the presenter puts it.
//
// The frame holds a small copy of the world in the view's place, one world
// pixel picked for each frame pixel, and what the engine draws over the world
// afterwards at its usual size: the text over heads, the tooltips, the
// pointer. The presenter draws the world itself over that copy, scaled in one
// step from the world's pixels to the output's, and then the frame's pixels
// that are no longer the copy's.
#pragma once

#include "compat/win_types.h"

#include "platform/grey_pause.h"
#include "platform/lighting.h"
#include "platform/text_overlay.h"
#include "platform/world_marks.h"

#include <cstdint>
#include <memory>
#include <vector>

namespace platform::present {
struct Backend;
}

namespace platform::world_view {

// Whether the output has no room for finer pixels of the map and the creatures
// at zoom: sprites::Direct is for such a view.
bool Coarse(double zoom);

struct View {
    // The world's surface (XRGB8888); it stays as it is while the view shows.
    const uint32_t* world = nullptr;
    int width = 0; // of the surface
    int height = 0;
    int pitch = 0; // in pixels
    RECT part = {}; // what of it is drawn
    // The view's place in the frame, and what in it belongs to the panels.
    RECT frame = {};
    RECT panels = {};
    std::vector<RECT> floating; // panels over the view, empty for none
    // Frame pixels per world pixel, and the world's pixel at the view's corner.
    double zoom = 1;
    double left = 0;
    double top = 0;
    // The finer pixels' averages are in the world already (sprites::Direct).
    bool direct = false;
    // Dynamic light over it (platform/lighting.h), in the surface's pixels;
    // null for none.
    std::shared_ptr<const lighting::Scene> light;
    // What lies over it in the output's own pixels (platform/world_marks.h), in
    // the surface's pixels too; null for none.
    std::shared_ptr<const world_marks::Scene> marks;
    // How grey it is, its light too (platform/grey_pause.h); null for not at all.
    std::shared_ptr<const grey_pause::Scene> grey;
};

// The view as it falls on the output's pixels: at s output pixels per frame
// pixel its corner moves by whole output pixels only, so that a scrolling
// world does not shimmer.
double Snapped(double left, double zoom, double s);

// Writes the small copy of view into the frame (pitch in pixels), and shows
// view with the next frame that is brought to the screen.
void Put(const View& view, uint32_t* frame, int pitch);
// Forgets every view: the world's surface goes.
void Clear();
// How many output pixels a frame pixel takes, as the last frame shown had it
// (1 before one was).
double OutputScale();
void SetOutputScale(double s);

// The frame on the screen is another one now: the view goes with the frame it
// was put into, once.
void NewFrame();
// The view of the frame on the screen, null for none.
std::shared_ptr<const View> Shown();

// Draws view over the regions b has drawn, and what lies over the world in
// the frame, with over (may be null) on top.
void Draw(present::Backend& b, const View& view, const uint32_t* frame, int width, int height, int pitch, const text::Overlay* over, const RECT& overDrawn);

}
