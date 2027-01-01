// Smooth creatures (Program Options/Smooth Creatures=1, an iwd2r option, off
// by default): the creatures of the world view at more than the engine's own
// resolution, for World Scale 2 and up.
//
// The engine composes a creature (its body, weapon, shield, helmet, colour
// ranges, tints and the walls in front of it) in the FX surface and copies
// that onto the back buffer in one blit (CInfinity::FXBltFrom). The capture
// (src/render/smooth_creatures) hands the layer the back buffer's rectangle
// before and after that blit. What changed is the creature. The layer scales
// it with EPX/Scale2x, the rule the HD pack's creature baseline uses
// (iwd2r-hd-pack pipeline/sprite_baseline.py), run on the final colours
// instead of the palette indices, and keeps the finer pixels beside the
// frame. The frame itself is never changed.
//
// When the frame is presented, a frame pixel shows its finer pixels only
// while it still holds the colour the creature's blit left there. Whatever
// was drawn over it later (another creature, a spell, fog, a panel, the
// pointer) changed the colour, and that pixel is shown as the frame has it.
#pragma once

#include "compat/win_types.h"
#include "platform/creature_pack.h"
#include "platform/glow.h"
#include "platform/map_layer.h"
#include "platform/text_overlay.h"

#include <cstdint>
#include <vector>

namespace platform::sprites {

// One EPX/Scale2x pass over w x h keys: out is 2w x 2h. Outside is key 0.
void Epx(const std::vector<uint32_t>& in, int w, int h, std::vector<uint32_t>* out);

class Layer {
public:
    // Finer pixels per frame pixel and axis: 2 or 4 (4 is two EPX passes);
    // 0 at World Scale 1, where the option cannot be switched on.
    explicit Layer(int factor = 2);
    void SetFactor(int factor);
    int Factor() const { return m_factor; }
    // A new world frame: forgets every creature.
    void BeginFrame();
    // The HD map under the creatures (may be null): what shows behind them,
    // and what Compose draws first.
    void SetMap(const map_layer::Layer* map) { m_map = map; }
    // One creature: rect in frame pixels (inside frameW x frameH), its
    // pixels before and after the blit, row by row (XRGB8888, X ignored).
    void Add(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after);
    // The same creature from the pack: Factor() * Factor() paints per pixel of
    // rect and which pixels may show it (creature_pack::Fine and Visible).
    void AddPainted(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
        const std::vector<uint8_t>& visible, const std::vector<creature_pack::Paint>& fine);
    // The same for paints that say where they are; coarse is what visible is of.
    void AddPainted(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
        const std::vector<uint8_t>& visible, const creature_pack::Paints& coarse, const creature_pack::Paints& fine);
    // A line the engine drew in one colour, as the smooth line it stands for:
    // cover is that line's share of each finer pixel (smooth_line::Cover).
    // before and after are as for Add.
    void AddLine(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
        const std::vector<uint8_t>& cover, uint32_t colour);
    // Cells that are blended by their brightness: the pictures (Factor() times
    // the game's size, placed in rect) over what is there. The rest is as for
    // AddPainted.
    void AddGlow(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
        const std::vector<uint8_t>& visible, const std::vector<glow::Picture>& pictures);
    // Any other soft drawing (sparks, blood, a glow half in the fog): what it
    // added to each pixel, as a smooth curve from pixel to pixel.
    void AddChange(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after);
    // The see-through fill of a polygon (a door under the pointer): what was
    // there keeps its finer pixels, each filled as CVidPoly fills one.
    void AddTint(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, uint32_t colour);
    // The pixels of area got darker, as map_layer::Layer::Darken.
    void Darken(const RECT& area, const uint8_t* amounts, int pitch);
    // Draws what still shows of the layer over the frame into an overlay of
    // outW x outH, and text (may be null) over it. True when any creature
    // pixel was drawn.
    bool Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
        int outW, int outH, const text::Overlay* text, const RECT& textDrawn);
    const text::Overlay& Result() const { return m_overlay; }
    // The map and the creatures alone, over what out holds. Returns the
    // rectangle it drew in.
    RECT Draw(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements, text::Overlay* out) const;
    // The picture of part of the frame, as map_layer::Layer::Picture, with the
    // creatures; a large one on several threads.
    void Picture(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const RECT& part, int detail, uint32_t* out, int outPitch) const;

    // The averages of one creature's finer pixels, over before: what after
    // becomes where they show. The arguments are Add's and AddPainted's; fine
    // has one paint per pixel.
    static void Average(int factor, int w, int h, const std::vector<uint32_t>& before, std::vector<uint32_t>* after);
    static void AveragePainted(int w, int h, const std::vector<uint32_t>& before, std::vector<uint32_t>* after,
        const std::vector<uint8_t>& visible, const std::vector<creature_pack::Paint>& fine);
    static void AveragePainted(int w, int h, const std::vector<uint32_t>& before, std::vector<uint32_t>* after,
        const std::vector<uint8_t>& visible, const creature_pack::Paints& coarse, const creature_pack::Paints& fine);
    // The same for a line; cover is AddLine's, w pixels a row.
    static void AverageLine(int factor, const std::vector<uint32_t>& before, std::vector<uint32_t>* after,
        const std::vector<uint8_t>& cover, uint32_t colour, int w);

private:
    // Picture's creatures.
    void PictureCreatures(const uint32_t* frame, int pitchPixels, const RECT& part, int detail, uint32_t* out, int outPitch) const;
    void Fit(int frameW, int frameH);
    // Whether finer pixels are behind frame pixel p, which holds was: an
    // earlier creature's, left where they are, or the map's, put there.
    bool Behind(size_t p, uint32_t was);
    // AddPainted for the pixels from to to - 1 of row y of rect.
    void AddPaintedRow(const RECT& rect, int y, int from, int to, const uint32_t* before, const uint32_t* after, const uint8_t* visible, const creature_pack::Paint* fine);
    // Pixel p's finer pixels are of this frame and stand for colour.
    void Stamp(size_t p, uint32_t colour);

    const map_layer::Layer* m_map = nullptr;
    int m_factor;
    int m_w = 0;
    int m_h = 0;
    uint32_t m_stamp = 1;
    std::vector<uint32_t> m_stamps; // the frame a pixel's entry belongs to
    std::vector<uint32_t> m_expected; // the colour the blit left in it
    std::vector<uint32_t> m_fine; // factor x factor colours per frame pixel
    std::vector<uint32_t> m_touched; // the frame pixels with an entry
    // Of AddGlow, for the next.
    std::vector<uint32_t> m_rows;
    std::vector<uint32_t> m_mirrored;
    std::vector<uint32_t> m_blocks;
    std::vector<uint8_t> m_showing;
    std::vector<uint8_t> m_state;
    std::vector<uint8_t> m_changed;
    text::Overlay m_overlay;
    RECT m_drawn = {};
};

// The world view's layer (one per process, for the main thread only).
Layer& WorldLayer();

// The option, and the Ctrl+Shift+C hotkey. Toggle returns the new state (off
// with factor 0).
void SetEnabled(bool enabled);
bool Enabled();
// Enabled, and this is the thread that set it, the main thread: a save's
// picture is drawn on the AI thread (CInfGame::SynchronousUpdate) and must not
// touch the layer the main thread may be showing.
bool Drawing();
// While one lives on the main thread, Drawing says no, here and in
// map_layer.h: what is drawn meanwhile is not the world's, or too small to
// gain from finer pixels.
class Pause {
public:
    Pause();
    ~Pause();
    Pause(const Pause&) = delete;
    Pause& operator=(const Pause&) = delete;
};
bool Paused();
// While the world is drawn for an output that has no room for finer pixels
// (the widest views of the camera zoom), the map's and the creatures' averages
// go into the picture itself as it is drawn, and the layers stay empty.
void SetDirect(bool direct);
bool Direct();
bool Toggle();

// The factor for a World Scale: 2 at 2, 4 above. 0 at 1, where a frame
// pixel is one screen pixel and there is nothing finer to show.
int FactorFor(int worldScale);

}
