// What stops the light in an area (platform/lighting.h): worked out once from
// what the area has for walking and for hiding people, a square of its search
// map at a time, and then once per light. The search map says where a wall
// stands, the area's wall polygons which part of the painting is its face: a
// face is as light as the floor at its foot, so a wall between a fire and the
// viewer is dark.
#pragma once

#include "compat/win_types.h"

#include <cstdint>
#include <vector>

namespace platform::lighting {

struct Walls {
    static constexpr int kCellX = 16; // a square of the search map, in world pixels
    static constexpr int kCellY = 12;
    int width = 0;
    int height = 0;
    // How much of the light a way through the square loses, 1 all of it.
    std::vector<float> stop;
    // The row of the floor in front of what is painted there; -1 for none.
    std::vector<int16_t> foot;
};

// What the search map has at a square.
enum class Ground : uint8_t {
    Open,
    Solid, // one cannot see through it
    Door, // a closed one that one cannot see through
    Bars, // a closed one that one can see through
};

Walls MakeWalls(int width, int height, const std::vector<Ground>& ground, const std::vector<std::vector<POINT>>& polygons);

// How much of one light arrives, a value for each square around it, 0 to 1.
struct Reach {
    int left = 0; // squares
    int top = 0;
    int width = 0;
    int height = 0;
    std::vector<float> part;

    // At a world pixel, smoothly between the squares.
    float At(float x, float y) const;
    // For `count` pixels from x on, `step` apart, all at y.
    void Row(float x, float y, float step, int count, float* to) const;
};

// The light stands on the floor at (x, y); through is the part that arrives
// behind a wall all the same. Empty for a light without a floor near it, which
// nothing stops then.
Reach Spread(const Walls& walls, float x, float y, float radius, float through);

}
