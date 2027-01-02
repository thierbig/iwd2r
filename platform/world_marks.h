// What iwd2r draws over the world in the output's own pixels: the health bars
// (platform/health_bars.h) and the lines around the creatures
// (platform/creature_outline.h). The places are the world's, so the marks go with
// the camera zoom (platform/world_view.h) and are as sharp at every zoom; they
// lie over the world and its light, and under the panels, the texts and the
// pointer.
#pragma once

#include "compat/win_types.h"
#include "platform/smooth_line.h"
#include "platform/text_overlay.h"

#include <cstdint>
#include <vector>

namespace platform::world_marks {

// A health bar: the middle of its lower edge and its width in the pixels of the
// world's surface.
struct Bar {
    double x = 0;
    double y = 0;
    double width = 0;
    double filled = 1; // 0 to 1
    int pieces = 0; // cut into so many, 0 for one piece
    uint32_t colour = 0; // XRGB8888
};

// A line on the ground, and what is inside it when it is closed.
struct Stroke {
    std::vector<smooth_line::Point> points; // in the pixels of the world's surface
    bool closed = true;
    double thickness = 1; // in pixels of the game's own frame, the same at every zoom
    uint32_t colour = 0; // XRGB8888
    uint8_t alpha = 255; // the line's
    uint8_t inside = 0; // the fill's, 0 for none
};

// Who stands in each pixel of the world's surface: the number of the creature
// that was drawn there last, from 1 on in the order of drawing; 0 for nobody.
struct Covers {
    int width = 0;
    int height = 0;
    std::vector<uint16_t> order;
};

// A line around a creature's shape.
struct Halo {
    RECT rect = {}; // of the world's surface
    int factor = 1; // finer pixels per pixel and axis
    std::vector<uint8_t> cover; // the creature's share of each of them
    uint16_t order = 0; // of Covers: whoever has a higher one stands in front
    double thickness = 1; // in pixels of the game's own frame, the same at every zoom
    uint32_t colour = 0; // XRGB8888
    uint8_t alpha = 255;
};

struct Scene {
    Covers covers;
    std::vector<Halo> halos; // in the order of drawing, under the rest
    std::vector<Stroke> strokes; // under the bars
    std::vector<Bar> bars; // the later ones over the earlier
};

// Where the world falls on the output: its point (x, y) is at
// (left + x * sx, top + y * sy).
struct Place {
    double left = 0;
    double top = 0;
    double sx = 1;
    double sy = 1;
    double unit = 1; // output pixels per pixel of the game's own frame
};

// Draws them into what clips (rectangles that do not overlap) leave of out, and
// grows drawn by what it touched.
void Draw(const Scene& scene, const Place& place, const std::vector<RECT>& clips, text::Overlay* out, RECT* drawn);

}
