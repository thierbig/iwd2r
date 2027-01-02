// The HD pack's creatures (Program Options/Creature Pack=<folder>, an iwd2r
// option used with Smooth Creatures): one file per creature or equipment BAM
// with every frame at a multiple of its size, of one of two kinds:
//
// - "I2C1" (the pack's pipeline/pack_creatures.py): 4x palette indices.
// - "I2C2" (pipeline/i2c2.py): 2x or 4x, and each pixel is a mix of two of the
//   palette's colours that covers part of the ground. Three planes: the first
//   index, the second, and a byte with the second's share in the low four bits
//   and the coverage in the high four, both of 15. It holds soft edges, shading
//   finer than a colour range's twelve steps, and true-colour art of creatures
//   with a palette of their own, and still takes every colour effect.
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
    // The same from disk, where the images stay until Pixels asks for one.
    bool Load(const std::string& path);
    int Scale() const { return m_scale; }
    // Three planes an image ("I2C2") instead of one.
    bool Mixed() const { return m_mixed; }
    uint8_t Transparent() const { return m_transparent; }
    const Frame* Find(size_t index) const { return index < m_frames.size() ? &m_frames[index] : nullptr; }
    // The frame's planes, row by row; empty when it has none or its data is
    // damaged.
    std::vector<uint8_t> Pixels(const Frame& frame) const;
    size_t ImageBytes(const Frame& frame) const
    {
        return static_cast<size_t>(frame.width) * static_cast<size_t>(frame.height) * (m_mixed ? 3u : 1u);
    }
    // Different for every file parsed in this run.
    uint64_t Id() const { return m_id; }
    // The CRC-32 of its header and its frames' records, which say where each
    // image lies: the same for the same art, in every run.
    uint32_t Print() const { return m_print; }

private:
    // Frames and header from table, which begins a file of size bytes.
    bool ReadTable(const std::vector<uint8_t>& table, uint64_t size);

    uint64_t m_id = 0;
    uint32_t m_print = 0;
    std::vector<uint8_t> m_bytes; // empty after Load
    struct Disk; // the open file after Load
    std::shared_ptr<Disk> m_disk;
    std::vector<Frame> m_frames;
    int m_scale = 0;
    bool m_mixed = false;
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
// The last ones used stay open. When a frame has spent its time on opening
// files the rest are null until the next frame, so that a fight's first blow
// does not stop the game while a dozen files are opened.
std::shared_ptr<const File> Open(const std::string& name);
// File::Pixels, kept in memory up to a limit, least recently used first out;
// null when it has none or its data is damaged. A creature repeats the frames
// of its animation.
using Image = std::shared_ptr<const std::vector<uint8_t>>;
Image Decoded(const File& file, const Frame& frame);
// Bytes of images held.
size_t Held();

// How a cell's pixels meet the ground.
enum class Blend {
    Plain, // the palette's colours
    ClearShadow, // the same, and index 1 darkens the ground to half
    Translucent, // colour * (256 - trans) + ground * trans, over 256
    // By the colour's brightness, which only platform/glow draws: Fine and
    // Coarse take neither.
    Glow, // CVidCell::sub_7D1190: the brighter, the less of the ground is left
    Brightest, // the brighter of colour and ground, channel by channel
};

// One cell the engine drew: its frame both ways, its centre in the FX
// rectangle's pixels, and its palette (XRGB8888) at that moment.
struct Cell {
    int x = 0;
    int y = 0;
    Frame frame;
    std::vector<uint8_t> original; // width1 * height1
    uint8_t transparent = 0;
    Image pixels; // width * height, from the pack; three planes when mixed
    int scale = 4; // of the pack's image: 2 or 4
    bool mixed = false;
    uint8_t packTransparent = 0;
    std::vector<uint32_t> palette; // 256
    uint32_t key = 0; // the FX surface's transparent colour
    Blend blend = Blend::Plain;
    int trans = 0;
    uint64_t image = 0; // different for every image of the pack
    bool skipDark = false; // Brightest leaves out colours below 16
    // For limb_motion, instead of pixels: the image in its colours, as
    // glow::Picture has them.
    std::shared_ptr<const std::vector<uint32_t>> colours;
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

// Paints row by row, and for each row the columns that may have any: from
// from to to - 1. Everywhere else they do nothing. Used again and again, as a
// creature is far smaller than its rectangle.
struct Paints {
    struct Span {
        int from = 0;
        int to = 0;
    };
    std::vector<Paint> at; // at least width * rows.size()
    std::vector<Span> rows;
    int width = 0;
    void Reset(int w, int h);
};

// The cells over a rectangle of width x height game pixels whose corner is at
// (left, top) of the FX rectangle: factor (1, 2 or 4) squared paints per
// pixel. With a factor below the images' scale their pixels are averaged.
std::vector<Paint> Fine(const std::vector<Cell>& cells, int factor, int left, int top, int width, int height);
// The same from the original frames, one paint per game pixel.
std::vector<Paint> Coarse(const std::vector<Cell>& cells, int left, int top, int width, int height);

// Where in the FX surface the rectangle is that a creature is seen in, and
// whether it is seen mirrored there.
struct Place {
    int left = 0;
    int top = 0;
    int width = 0;
    int height = 0;
    bool mirrorX = false;
    bool mirrorY = false;
};
// Coarse and Fine of a creature as it is seen. Those of the last frames are
// kept: one that stands still is not painted again.
class Painted {
public:
    const Paints& CoarseOnes();
    const Paints& FineOnes(int factor);

private:
    friend Painted& KeepPainted(std::vector<Cell>& cells, const Place& place);
    bool Is(const std::vector<Cell>& cells, const Place& place, uint64_t hash) const;
    size_t Bytes() const;

    std::vector<Cell> m_cells;
    Place m_place;
    uint64_t m_hash = 0;
    uint64_t m_used = 0;
    Paints m_coarse;
    Paints m_fine;
    bool m_haveCoarse = false;
    int m_factor = 0; // of m_fine; 0 for none
};
// Those of cells, which may be taken. Good until the next call.
Painted& KeepPainted(std::vector<Cell>& cells, const Place& place);

// The FX rectangle's pixels the pack images can reach.
RECT Reach(const std::vector<Cell>& cells);

// Which game pixels may show the creature, from the ground before and after
// the engine's blit: 1 where it was drawn as coarse says, 0 where a wall in
// front removed it. Pixels the original frames do not cover take their nearest
// neighbour's answer. A pixel with some other colour in it (blood, a spell) is
// 2: it is left as the frame has it. One of a dither (a wall that a member of
// the party shows through) is 3: half of the creature is there. Empty when too many pixels are; all 0
// when the frames have nothing to show (the MGENS* creatures are blank) and
// the ground did not change.
std::vector<uint8_t> Visible(const std::vector<Paint>& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height);
// The same for paints that say where they are, into out; false for empty.
bool Visible(const Paints& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height, std::vector<uint8_t>* out);

// Visible in two steps, for less time. Judge finds what the original frames
// say: false when too many pixels have some other colour, and shown is whether
// any may show the creature. 0xFF in out are those they do not cover.
bool Judge(const Paints& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height, std::vector<uint8_t>* out, bool* shown);
// Of those the ones fine has something for (factor * factor paints a pixel)
// take their nearest neighbour's answer; the others may be left.
void Spread(const Paints& coarse, const Paints& fine, int factor, int width, int height, std::vector<uint8_t>* out);

}
