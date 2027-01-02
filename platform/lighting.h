// Dynamic light (Program Options/Lighting=hd, off by default):
// torches, fires and spells light the world around them, and between them it is
// a little darker and cooler. This is the arithmetic, which knows no engine:
// how far a light reaches, how it flickers, how much a spell's drawing shines,
// and the light map that the gpu presenter multiplies the world with.
//
// The map covers the world's picture (platform/world_view.h) in squares of
// some world pixels. It is made on the CPU, as it is small, and drawn smoothly
// by the shader (shaders/lit.frag), which costs every output pixel the same
// however many lights there are. It lies on the world's own pixels, so it
// scrolls, glides and zooms with the ground. Only the gpu presenter has it.
// light_sources.h has what gives light, light_walls.h what stops it, and
// render/lighting.h finds both in the game.
#pragma once

#include "compat/win_types.h"
#include "platform/creature_pack.h"
#include "platform/light_walls.h"

#include <array>
#include <cstdint>
#include <memory>
#include <string_view>
#include <vector>

namespace platform::lighting {

// Linear light, 1 what the painting shows by itself.
struct Colour {
    float r = 0;
    float g = 0;
    float b = 0;
};

// One light, in the pixels of the world's surface.
struct Light {
    float x = 0;
    float y = 0;
    float radius = 0; // along x; the ground is seen from above at an angle
    Colour colour; // at its middle
    float halo = 0; // how much the air around it glows, 0 to 1
    float rise = 0; // how far over (x, y) the flame is, the middle of that glow
    // How much darker it is around it so that it shows, 0 to 1: as much as it
    // gives back, for a fire that stays. A spell only adds its light.
    float dark = 0;
    // What the walls leave of it (light_walls.h); null when nothing stops it.
    std::shared_ptr<const Reach> reach {};
};

// A picture's lights and what there is without them.
struct Scene {
    // around the lights, where it is darker so that they show,
    Colour ambient { 1, 1, 1 };
    // and far from all of them.
    Colour far { 1, 1, 1 };
    // What the lights' colours are multiplied with: the engine has darkened the
    // picture by the time of day, and a fire shows the painting's own colours.
    Colour boost { 1, 1, 1 };
    std::vector<Light> lights;
    // The world's point at the surface's corner, which the walls are in.
    float left = 0;
    float top = 0;
};

// How much of a light there is at a distance; square is (distance / radius)
// squared. 1 in the middle, 0 from the radius on, without an edge there.
float Falloff(float square);

// What several lights give together: they add up, but not without an end.
float Together(float sum);

// How far around a light that darkens it does so, in its radius.
constexpr float kDarkReach = 1.8f;

// How strongly the lights light the ground at a point of the surface, without
// the ambient light: about 1 in the middle of a fire's circle.
float At(const Scene& scene, float x, float y);

// What a drawing of an effect gives: its brightness summed over its pixels
// (one white pixel is 1), its colour and its middle in the FX rectangle. Only
// what is blended by its brightness shines; the energy is 0 for anything else.
struct Shine {
    float energy = 0;
    Colour colour; // the strongest channel is 1
    float x = 0;
    float y = 0;
};
Shine ShineOf(const creature_pack::Cell& cell);

// The effects' lights from picture to picture, in world pixels: those of the
// many drawings of one spell are one light, which rises fast and fades when
// the drawings are gone.
class Glows {
public:
    void Add(const Shine& shine, float x, float y);
    // The picture is complete; seconds since the last one.
    void Step(float seconds);
    // Appends them, moved by -left and -top.
    void Lights(float left, float top, std::vector<Light>* to) const;
    void Clear();
    size_t Size() const { return m_glows.size(); }

    // Drawings nearer than this are one light.
    static constexpr float kNear = 80;

private:
    struct Glow {
        float x = 0;
        float y = 0;
        float energy = 0;
        Colour colour;
    };
    std::vector<Glow> m_glows;
    std::vector<Glow> m_new; // of this picture
};

// The light map of part of the world's surface, a texel for kCell x kCell of
// its pixels, each four half floats.
struct Map {
    static constexpr int kCell = 4;
    int width = 0;
    int height = 0;
    std::vector<uint16_t> light; // red, green, blue, and how much the air glows
    // Where the light comes from: x and y towards it, 0 to 1 long, then what
    // part of the light is not the ambient one, and how much bluer than itself
    // the engine has made the picture (boost's red over its blue).
    std::vector<uint16_t> from;
};
void Draw(const Scene& scene, const RECT& part, Map* map);

uint16_t Half(float value);
float FromHalf(uint16_t half);

// The option. Shown says whether the next picture is lit: the option is on and
// the picture is not the classic one (platform/classic_look.h).
bool ParseOption(std::string_view text, bool* hd);
void SetOn(bool on);
bool On();
bool Drawn();
// The Ctrl+Shift+L hotkey; returns the new state.
bool Toggle();

// Program Options/Lighting Strength, 0 to 100: how much the lights give and
// how much darker it is between them. 50 is as it was tuned, 1 here.
constexpr int kUsualStrength = 50;
void SetStrength(int percent);
float Strength();

}
