// The HD pack's area maps (Program Options/HD Pack=<folder>, an iwd2r
// option): <folder>/areas/<TILESET>.HDT, one picture per 64x64 tile of the
// game's .TIS, 4x its size, made by the pack's pipeline/pack_areas.py.
//
// HDT1: "HDT1", u16 tile count, u16 scale (4), u32 0, then per tile u32
// offset, u32 size (0: the pack has no picture for it) of a PNG file of
// 256x256, 8-bit RGB. Little-endian; the numbers are the .TIS's own, so doors
// and animated tiles are ordinary tiles.
//
// A map is hundreds of megabytes: tiles are read when the view needs them, on
// a thread of their own. Until one is there the game's tile is shown.
#pragma once

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace platform::area_pack {

constexpr int kTile = 64;
constexpr int kScale = 4;

// A tile at factor times the game's size: (64 * factor)^2, XRGB8888.
struct Tile {
    int factor = 0;
    std::vector<uint32_t> pixels;
};

// The pack's folder; empty (the default) for none. False, and none, when it
// has no areas/*.HDT.
bool SetFolder(const std::string& folder);
bool Available();

// The tile, or null when the pack has none or it is not read yet; then it is
// asked for. factor is 1, 2 or 4. Main thread only, as all of these.
std::shared_ptr<const Tile> Find(const std::string& tileset, int index, int factor);
// A new world frame: what the last one asked for and did not get is dropped
// unless it is asked for again.
void BeginFrame();
// Waits until everything asked for is read (tests).
void Finish();
size_t Held();

}
