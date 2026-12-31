// The HD pack's interface art (Program Options/HD Pack=<folder>, an iwd2r
// option): <folder>/ui/<NAME>.HDM for the game's <NAME>.MOS and
// <folder>/ui/<NAME>.HDB for its <NAME>.BAM, at 4x their size, made by the
// pack's pipeline/pack_ui.py.
//
// "HDU1", u16 pieces, u16 scale (4), u32 0, then per piece u16 width, u16
// height (the game's), u32 check, u32 offset, u32 size (0: the pack has no
// picture for it). Little-endian. The pieces are the mosaic's tiles or the
// BAM's frames, all of them, in the game's own order; two may share a picture.
// check is the CRC-32 of the game's piece (Check), so a mod's other picture of
// the same name keeps its own look. A picture is a zlib stream: a byte 3 or 4
// (bytes a pixel), then the rows, blue first, each but the first as the
// difference to the one above.
#pragma once

#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace platform::ui_pack {

constexpr int kScale = 4;

enum class Kind {
    Mosaic,
    Cell,
};

struct Picture {
    int width = 0; // the game's piece; the pixels are kScale times it
    int height = 0;
    bool opaque = true;
    std::vector<uint32_t> pixels; // ARGB8888, the colours not multiplied
};

// The pack's folder; empty (the default) for none. False, and none, when it
// has no ui/*.HDM or *.HDB. Only the names are read here.
bool SetFolder(const std::string& folder);
bool Available();
bool Has(Kind kind, const std::string& name);

// The CRC-32 of a piece as the game has it: width x height BGRA, all zero
// where it has a hole (a BAM's transparent index, a mosaic's pure green),
// alpha 255 elsewhere.
uint32_t Check(const std::vector<uint32_t>& argb);

// What the pack says of one piece. False when it has no picture for it.
struct Piece {
    int width = 0;
    int height = 0;
    uint32_t check = 0;
};
bool Find(Kind kind, const std::string& name, int index, Piece* piece);
// Its picture, read now unless it is among those kept; null when the file is
// damaged. Any thread, as all of these.
std::shared_ptr<const Picture> Load(Kind kind, const std::string& name, int index);

// Reads those of them that are not kept yet on several cores, for the Loads
// that follow.
void Prepare(Kind kind, const std::string& name, const std::vector<int>& indices);

// What the kept pictures take, and how many were read (tests, the debug line).
size_t HeldBytes();
int Reads();

}
