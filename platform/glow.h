// The effects of the world view (spells, projectiles, explosions, area
// effects, the maps' fires and torches) at more than the engine's own
// resolution, with Smooth Creatures. Most are blended with the ground by their
// brightness, pixel by pixel, which creature_pack's Paint (ground * keep + add)
// cannot say. So such a drawing is done again over the finer pixels that are
// there, with the engine's own rule for each blend.
//
// The picture comes from the creature pack when it has a file for the BAM.
// Without one the game's own frame is enlarged as it is drawn with a smooth
// curve through its colours (Mitchell and Netravali's cubic): a glow has no
// outlines to follow, and looks better so than with the pack's rule for
// creatures. So the effects of mods are as smooth as the game's.
#pragma once

#include "platform/creature_pack.h"

#include <cstddef>
#include <cstdint>
#include <memory>
#include <vector>

namespace platform::glow {

// Whether this path must draw the cells: one is blended by its brightness, or
// is see-through and not in the pack.
bool Needed(const std::vector<creature_pack::Cell>& cells);

// The rectangle of the frame the cells are drawn in: its corner in the FX
// rectangle, its size, and whether the FX rectangle was mirrored into it.
struct View {
    int left = 0;
    int top = 0;
    int width = 0;
    int height = 0;
    bool mirrorX = false;
    bool mirrorY = false;
};

// One cell's picture. The top byte is how much of the pixel it covers; the
// colour is multiplied by that already.
struct Picture {
    // Its corner in the view, in its own pixels.
    int left = 0;
    int top = 0;
    int width = 0;
    int height = 0;
    bool mirrorX = false;
    bool mirrorY = false;
    creature_pack::Blend blend = creature_pack::Blend::Plain;
    int trans = 0;
    bool skipDark = false;
    std::shared_ptr<const std::vector<uint32_t>> pixels;

    uint32_t At(int x, int y) const
    {
        const int px = mirrorX ? width - 1 - (x - left) : x - left;
        const int py = mirrorY ? height - 1 - (y - top) : y - top;
        return (*pixels)[static_cast<size_t>(py) * static_cast<size_t>(width) + static_cast<size_t>(px)];
    }
    // What the engine makes of a pixel of the ground with this one over it.
    uint32_t Over(uint32_t ground, uint32_t pixel) const;
};

// The cells' pictures, factor (1, 2 or 4) times the game's size. Those of the
// last frames are kept, up to a limit.
std::vector<Picture> Pictures(const std::vector<creature_pack::Cell>& cells, const View& view, int factor);

// What the engine makes of the ground (width x height of the view): the game's
// own frames drawn over it.
std::vector<uint32_t> Coarse(const std::vector<creature_pack::Cell>& cells, const View& view, const std::vector<uint32_t>& ground);

// w x h pixels as Picture has them, one more on every side, times factor.
std::vector<uint32_t> Enlarge(const std::vector<uint32_t>& pixels, int w, int h, int factor);
// The same curve through what a drawing added to each of w x h pixels (red,
// green and blue, which may be negative), without the margin: factor x factor
// for each.
std::vector<int16_t> EnlargeChange(const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int w, int h, int factor);

// Bytes of pictures held.
size_t Held();

}
