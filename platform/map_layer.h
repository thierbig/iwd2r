// HD maps (platform/area_pack.h): the world's ground at more than the
// engine's own resolution, for World Scale 2 and up.
//
// The engine draws its map as always. When its tiles are down and before
// anything stands on them, src/render/hd_map hands the layer each tile the
// pack has. A frame pixel belongs to the map where it holds the tile's own
// colour under the light of the moment; where fog, a dither or water took its
// place it does not. When the frame is presented, a pixel of the map that
// still holds that colour is shown from the pack's tile, under the same light.
// Whatever was drawn over it changed the colour and is shown as it is.
#pragma once

#include "compat/win_types.h"
#include "platform/area_pack.h"
#include "platform/text_overlay.h"

#include <array>
#include <cstdint>
#include <memory>
#include <unordered_map>
#include <vector>

namespace platform::map_layer {

// What the light does to each channel: the lit value of 0 to 255.
struct Light {
    std::array<uint8_t, 256> r {};
    std::array<uint8_t, 256> g {};
    std::array<uint8_t, 256> b {};
    bool operator==(const Light& other) const { return r == other.r && g == other.g && b == other.b; }
    uint32_t On(uint32_t rgb) const { return static_cast<uint32_t>(r[rgb >> 16 & 0xFF]) << 16 | static_cast<uint32_t>(g[rgb >> 8 & 0xFF]) << 8 | b[rgb & 0xFF]; }
};

// rgb (XRGB8888, X kept) darker by amount: 0 leaves it, 255 makes it black.
inline uint32_t Darker(uint32_t rgb, uint32_t amount)
{
    const uint32_t keep = 256 - amount;
    return (rgb & 0xFF000000u) | ((rgb & 0x00FF00FFu) * keep >> 8 & 0x00FF00FFu) | ((rgb & 0x0000FF00u) * keep >> 8 & 0x0000FF00u);
}
// The same towards the black of the original's maps, RGB(3, 1, 3), which their
// darkest places and CInfTileSet::RenderBlack have: no edge shows between them.
inline uint32_t Blacker(uint32_t rgb, uint32_t amount)
{
    const uint32_t own = amount + 1;
    return Darker(rgb, amount) + ((0x00030003u * own >> 8 & 0x00FF00FFu) | (0x00000100u * own >> 8 & 0x0000FF00u));
}

class Layer {
public:
    // Finer pixels per frame pixel and axis (sprites::FactorFor); 0 for none.
    void SetFactor(int factor);
    int Factor() const { return m_factor; }

    // A new world frame of width x height: forgets the map.
    void BeginFrame(int frameW, int frameH, const Light& light);
    // Forgets the map until the next BeginFrame.
    void Clear()
    {
        m_cells.clear();
        m_shade.clear();
    }
    // The tile whose corner is at (x, y) of the frame, seen inside clip.
    // drawn is its 64x64 colours as the engine draws them (XRGB8888), kept
    // while the light and the view stay: null where Knows says so. frame is
    // the frame with the tiles down.
    void Add(int x, int y, const RECT& clip, const uint32_t* drawn, std::shared_ptr<const area_pack::Tile> tile, const uint32_t* frame, int pitchPixels);
    // Add for a frame that shows no more than one pixel a frame pixel
    // (sprites::Direct): the averages of the tile's finer pixels go into the
    // frame itself, where it holds the engine's colours. BeginFrame(0, 0, light)
    // comes first.
    void Lay(int x, int y, const RECT& clip, const uint32_t* drawn, std::shared_ptr<const area_pack::Tile> tile, uint32_t* frame, int pitchPixels);
    // The pixels of area (inside the frame) got darker where they are: amounts
    // has the amount for each, pitch values a row. Blacker before anything
    // stands on the map, Darker (late) once all does.
    void Darken(const RECT& area, const uint8_t* amounts, int pitch, bool late);
    // Whether the engine's colours of a tile are kept.
    bool Knows(const area_pack::Tile& tile) const;
    bool Empty() const { return m_cells.empty(); }

    // The factor x factor finer pixels of a frame pixel; false when it is not
    // the map's or the map did not leave this colour there.
    bool Under(int fx, int fy, uint32_t colour, uint32_t* fine) const;

    // Draws what still shows of the map into an overlay of the output's size
    // and returns the rectangle it drew in.
    RECT Draw(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements, text::Overlay* out) const;

    // The picture of part of the frame, detail x detail pixels a frame pixel
    // (detail divides the factor; the finer pixels are averaged down to it):
    // the map where it shows, else the frame. out has detail times part's
    // size, outPitch pixels a row; it is written only.
    void Picture(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const RECT& part, int detail, uint32_t* out, int outPitch) const;

private:
    // A tile of the view, kept while the view stays; what the light made of
    // it is made again when the light changes.
    struct Lit {
        std::shared_ptr<const area_pack::Tile> tile;
        std::vector<uint32_t> drawn; // the engine's own, 64x64
        std::vector<uint32_t> pixels; // the tile's, opaque, once asked for
        int detail = 0; // of the next two
        std::vector<uint32_t> averaged; // the tile's without the light
        std::vector<uint32_t> averagedLit; // opaque
        uint32_t frame = 0; // the last that used it
    };
    struct Cell {
        int x = 0;
        int y = 0;
        RECT rect {};
        Lit* lit = nullptr;
        // A bit for each pixel of the tile, a word a row: whether the tile
        // left its colour there.
        std::array<uint64_t, area_pack::kTile> left {};
    };
    // Whether frame pixel (fx, fy), inside the cell's rect, shows the tile
    // while it holds colour.
    bool Shows(const Cell& cell, LONG fx, LONG fy, uint32_t colour) const;
    // What Darken left for count pixels from (fx, fy) on; null for nothing.
    const uint16_t* Shade(LONG fx, LONG fy, size_t count) const;
    // The tile's entry with the engine's colours in it; null without them.
    Lit* Entry(const uint32_t* drawn, std::shared_ptr<const area_pack::Tile> tile);
    const std::vector<uint32_t>& LitPixels(Lit& lit) const;
    const std::vector<uint32_t>& Averaged(Lit& lit, int detail) const;

    void DrawCell(const Cell& cell, const uint32_t* frame, int pitchPixels, const std::vector<text::Placement>& placements, const text::Placement& p, text::Overlay* out, RECT* drawn) const;

    int m_factor = 0;
    int m_w = 0;
    int m_h = 0;
    uint32_t m_frame = 0;
    Light m_light;
    std::unordered_map<const area_pack::Tile*, Lit> m_lit; // its elements stay where they are
    std::vector<Cell> m_cells;
    // For each kTile x kTile square of the frame the cells that reach into it.
    std::vector<std::vector<uint16_t>> m_squares;
    int m_across = 0; // squares in a row
    // For each frame pixel the amounts of Darken, the late one in the high
    // byte; empty while nothing got darker.
    std::vector<uint16_t> m_shade;
};

// The world view's layer (one per process, for the main thread only).
Layer& World();

// The option's hotkey, Ctrl+Shift+M: on when a pack with maps is there.
// Toggle returns the new state.
void SetEnabled(bool enabled);
bool Enabled();
// Enabled, and this is the thread that set it, as sprites::Drawing.
bool Drawing();
bool Toggle();

}
