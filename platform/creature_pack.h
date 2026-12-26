// The HD pack's creatures (Program Options/Creature Pack=<folder>, an iwd2r
// option used with Smooth Creatures): one file per creature or equipment BAM
// with every frame drawn at 4x as palette indices, made by the pack's
// pipeline/pack_creatures.py (the format is described there).
//
// The engine still draws and composes the creature itself. While it does,
// src/render/smooth_creatures notes each cell it draws: the frame, the
// position and the palette after all the game's colour effects. Fine paints
// the same cells from the pack in the same order. The result is not a colour
// but what the creature does to the ground behind each finer pixel
// (ground * keep + add), so shadows and see-through creatures work too.
#pragma once

#include "compat/win_types.h"

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace platform::creature_pack {

// One frame of a pack file. Sizes and centres 1 are the original frame's.
struct Frame {
    int width1 = 0;
    int height1 = 0;
    int centerX1 = 0;
    int centerY1 = 0;
    int width = 0;
    int height = 0;
    int centerX = 0;
    int centerY = 0;
    uint32_t offset = 0;
    uint32_t size = 0;
};

class File {
public:
    // False (and empty) when the bytes are not a whole pack file.
    bool Parse(std::vector<uint8_t> bytes);
    int Scale() const { return m_scale; }
    uint8_t Transparent() const { return m_transparent; }
    const Frame* Find(size_t index) const { return index < m_frames.size() ? &m_frames[index] : nullptr; }
    // The frame's palette indices, row by row; empty when it has none or its
    // data is damaged.
    std::vector<uint8_t> Pixels(const Frame& frame) const;
    // Different for every file parsed in this run.
    uint64_t Id() const { return m_id; }

private:
    uint64_t m_id = 0;
    std::vector<uint8_t> m_bytes;
    std::vector<Frame> m_frames;
    int m_scale = 0;
    uint8_t m_transparent = 0;
};

// The folder; empty (the default) for no pack. False, and no pack, when
// there is no such folder or no pack file is in it.
bool SetFolder(const std::string& folder);
bool HasFolder();
// A new world frame: Open may read files again (see there).
void BeginFrame();
// Counts a creature drawn with the option on, from the pack or without it;
// Report is the sentence for the console (empty without a pack).
void Count(bool painted);
std::string Report();
// The pack's file for a BAM (its name without extension, any case), or null.
// Files stay in memory up to a limit, least recently used first out. When a
// frame has spent its time on reading files the rest are null until the next
// frame, so that a fight's first blow does not stop the game while a dozen
// files are read.
std::shared_ptr<const File> Open(const std::string& name);
// File::Pixels, kept in memory the same way; null when it has none or its data
// is damaged. A creature repeats the frames of its animation.
using Image = std::shared_ptr<const std::vector<uint8_t>>;
Image Decoded(const File& file, const Frame& frame);
// Bytes held by both.
size_t Held();

// How a cell's pixels meet the ground.
enum class Blend {
    Plain, // the palette's colours
    ClearShadow, // the same, and index 1 darkens the ground to half
    Translucent, // colour * (256 - trans) + ground * trans, over 256
};

// One cell the engine drew: its frame both ways, its centre in the FX
// rectangle's pixels, and its palette (XRGB8888) at that moment.
struct Cell {
    int x = 0;
    int y = 0;
    Frame frame;
    std::vector<uint8_t> original; // width1 * height1
    uint8_t transparent = 0;
    Image pixels; // width * height, from the pack
    uint8_t packTransparent = 0;
    std::vector<uint32_t> palette; // 256
    uint32_t key = 0; // the FX surface's transparent colour
    Blend blend = Blend::Plain;
    int trans = 0;
};

// What a creature does to a finer pixel: ground * keep / 256 + add. Channels
// are fixed point, 256 to one level.
struct Paint {
    uint16_t keep = 256;
    uint16_t r = 0;
    uint16_t g = 0;
    uint16_t b = 0;
    bool Nothing() const { return keep == 256; }
    uint32_t Over(uint32_t ground) const;
};

// The cells over a rectangle of width x height game pixels whose corner is at
// (left, top) of the FX rectangle: factor * factor paints per pixel. With a
// factor below the pack's scale the finer pixels are averaged.
std::vector<Paint> Fine(const std::vector<Cell>& cells, int scale, int factor, int left, int top, int width, int height);
// The same from the original frames, one paint per game pixel.
std::vector<Paint> Coarse(const std::vector<Cell>& cells, int left, int top, int width, int height);

// The FX rectangle's pixels the pack images can reach.
RECT Reach(const std::vector<Cell>& cells, int scale);

// Which game pixels may show the creature, from the ground before and after
// the engine's blit: 1 where it was drawn as coarse says, 0 where a wall in
// front removed it. Pixels the original frames do not cover take their nearest
// neighbour's answer. A pixel with some other colour in it (blood, a spell) is
// 2: it is left as the frame has it. Empty when too many pixels are; all 0
// when the frames have nothing to show (the MGENS* creatures are blank) and
// the ground did not change.
std::vector<uint8_t> Visible(const std::vector<Paint>& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height);

}
