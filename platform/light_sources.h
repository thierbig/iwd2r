// What gives light in the areas (platform/lighting.h): the animations that
// stand in them, by name, and the lamps and hearths that are painted into some
// maps without one, by place. All of the game's areas were gone through; what
// is not here gives none.
#pragma once

#include "platform/lighting.h"

#include <cstdint>
#include <string_view>
#include <vector>

namespace platform::lighting {

// How a light burns.
enum class Way : uint8_t {
    Flame,
    Lamp, // behind glass, or a candle: nearly still
    Magic, // swells and sinks slowly
};

struct Source {
    const char* name; // the animation's, or what it begins with
    float radius;
    float strength;
    Colour colour;
    float halo;
    Way way;
    // The middle of the flame, from the animation's corner, and where its
    // light falls, from there down.
    float x;
    float y;
    float drop;
};
// Null for an animation that gives no light.
const Source* FindSource(std::string_view animation);

// A light without an animation.
struct Painted {
    const Source* source;
    float x; // the flame, in the area
    float y;
};
std::vector<Painted> PaintedIn(std::string_view area);

// A light's strength at a time in seconds, around 1. Lights with another seed
// burn on their own.
float Burn(Way way, uint32_t seed, double seconds);

}
