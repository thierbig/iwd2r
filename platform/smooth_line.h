// Lines and ellipses at more than the frame's own resolution: how much of each
// finer pixel a stroke covers. For the marks the world view draws one frame
// pixel thick (src/render/world_lines).
#pragma once

#include "compat/win_types.h"

#include <cstdint>
#include <vector>

namespace platform::smooth_line {

// A place in the frame: the middle of pixel (x, y) is (x + 0.5, y + 0.5).
struct Point {
    double x = 0;
    double y = 0;
};
struct Segment {
    Point a;
    Point b;
};
using Path = std::vector<Segment>;

// The lines between the points in their order.
void AddLines(const std::vector<Point>& points, bool closed, Path* path);
// The part of an ellipse from one angle to the other (radians, 0 to the right,
// growing downwards), in lines too short to be told from it.
std::vector<Point> Arc(Point centre, double radiusX, double radiusY, double from, double to);

// The frame pixels a stroke of thickness (frame pixels) reaches.
RECT Bounds(const Path& path, double thickness);
// Its cover of the factor x factor finer pixels of each pixel of rect, row by
// row: 0 for none, 255 for all.
std::vector<uint8_t> Cover(const Path& path, double thickness, const RECT& rect, int factor);
// The same, kept for the next frame: the circle of a creature that stands
// still is there again. For one thread; good until the next call.
const std::vector<uint8_t>& CoverKept(const Path& path, double thickness, const RECT& rect, int factor);

}
