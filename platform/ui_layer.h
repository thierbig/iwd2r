// The interface at more than the engine's own resolution, from the HD pack's
// art (platform/ui_pack.h): a second frame beside the engine's, kScale times as
// fine, that has pixels only where a piece of the pack was drawn.
//
// The engine draws its interface as always. After each piece src/render/ui_art
// puts the pack's picture of it here, at the same place, in the same order and
// under the same light, and notes the colours the engine left. When the frame
// is presented, every pixel that still holds its colour is shown from here.
// What was drawn over it (a piece the pack lacks, a line, the area) is shown as
// the frame has it; text stays on top (its tags leave the colour).
//
// The panels are drawn only when something in them changes, so the layer keeps
// what it has from frame to frame, as the engine's back buffer does.
#pragma once

#include "compat/win_types.h"
#include "platform/text_overlay.h"

#include <array>
#include <cstdint>
#include <memory>
#include <mutex>
#include <vector>

namespace platform::ui_layer {

constexpr int kFine = 4; // finer pixels a frame pixel and axis

// What the engine's drawing does to a colour: with grey, first a quarter of the
// channels' sum, then a table for each channel.
struct Light {
    std::array<uint8_t, 256> r {};
    std::array<uint8_t, 256> g {};
    std::array<uint8_t, 256> b {};
    bool grey = false;
    bool plain = true; // none of it changes anything
};

struct Draw {
    const uint32_t* pixels = nullptr; // ARGB8888, kFine * width a row
    int width = 0; // frame pixels
    int height = 0;
    bool opaque = true;
    int x = 0; // of its corner in the frame
    int y = 0;
    RECT clip = {};
    const Light* light = nullptr; // null for none
    int alpha = 255; // of the whole piece
    bool pointer = false; // on the plane over everything else
};

// A colour half as bright. The byte above it (text's tags) stays.
inline uint32_t Half(uint32_t c) { return (c & 0xFF000000u) | (c >> 1 & 0x7F7F7Fu); }

// A picture w x h frame pixels large with its shadow at share of 255 of its
// strength. The game keeps a cell's shadow in one colour, shadow, and says where
// it is: at has 1 for a frame pixel of the shadow, 2 for one of the thing itself
// and 0 for an empty one. The finer pixels of that colour in and beside the
// shadow change; those of the thing do not.
std::vector<uint32_t> WithShadow(const uint32_t* pixels, int w, int h, const std::vector<uint8_t>& at, uint32_t shadow, int share);

class Layer {
public:
    // Forgets everything.
    void Clear();
    // Forgets what is in rect: something else is there.
    void Forget(const RECT& rect);
    // Forgets in rect what the engine left black: the unexplored part of an
    // area that is drawn there now is as black.
    void ForgetBlack(const RECT& rect);
    // The engine is about to darken rect of the frame by half: what shows here
    // gets as dark, and stays.
    void Shade(const RECT& rect, const uint32_t* frame, int pitch);
    // The pointer's plane alone.
    void ClearPointer();

    // Around the engine's drawing of a piece that is not opaque: what the frame
    // held in rect before it. frame is the whole frame, pitch in pixels.
    void Before(const RECT& rect, const uint32_t* frame, int frameW, int frameH, int pitch);
    // The piece, after the engine drew its own.
    void Put(const Draw& draw, const uint32_t* frame, int frameW, int frameH, int pitch);

    // This is the layer of a surface of w x h into which the engine copied the
    // part src of from's, to the corner to. What to had here is gone.
    void Copy(Layer& from, const RECT& src, POINT to, int w, int h);
    // The engine drew the part src of from's surface, fromPixels, into this
    // one's at to, all but the pixels in the colour key.
    void Take(Layer& from, const uint32_t* fromPixels, int fromPitch, uint32_t key, const RECT& src, POINT to, bool pointer);

    // The overlay for a frame, null when none of it shows. Only what changed
    // since the last one is made again.
    const text::Overlay* Compose(const uint32_t* frame, int frameW, int frameH, int pitch, const std::vector<text::Placement>& placements, int outW, int outH);

    // The world under the camera zoom (platform/world_view.h) was drawn over
    // that overlay. Draws into over, an overlay of the output's size, what of
    // the layer lies on the part of the frame that shows that world, soft edges
    // and all: under them the world is seen, not its small copy in the frame.
    // copy is that small copy, RGB only, of view, row by row; at is the
    // placement of the part, and nothing is drawn in hidden (output pixels).
    // drawn grows by what was.
    void DrawOver(const uint32_t* frame, int frameW, int frameH, int pitch, const std::vector<uint32_t>& copy, const RECT& view, const RECT& part,
        const text::Placement& at, const std::vector<RECT>& hidden, text::Overlay& over, RECT* drawn) const;

    size_t HeldBytes() const;

private:
    static constexpr int kBlock = 32;
    static constexpr uint32_t kNone = 0xFFFFFFFFu; // no frame pixel's RGB

    // The pieces themselves where they let something through: the colours
    // multiplied, and the frame's colour under them, kNone where they do not.
    struct Sheer {
        std::array<uint32_t, kBlock * kBlock> under;
        std::array<uint32_t, kBlock * kBlock * kFine * kFine> fine; // row by row
        Sheer() { under.fill(kNone); }
    };
    // kBlock x kBlock frame pixels.
    struct Block {
        std::array<uint32_t, kBlock * kBlock> left; // the RGB the engine left, or kNone
        std::array<uint32_t, kBlock * kBlock * kFine * kFine> fine; // row by row
        std::unique_ptr<Sheer> sheer; // of the pointer's plane only
        Block() { left.fill(kNone); }
    };
    // What the overlay shows of a block: a bit a pixel, a word a row.
    struct Seen {
        std::array<uint32_t, kBlock> shown {};
        std::array<uint32_t, kBlock> touched {}; // the finer pixels changed since
    };
    using Plane = std::vector<std::unique_ptr<Block>>;

    void Fit(int frameW, int frameH);
    void ClearPlane(Plane& plane);
    void Touch(size_t block, int row, uint32_t bits) { m_seen[block].touched[static_cast<size_t>(row)] |= bits; }
    void PutOpaque(Plane& plane, const Draw& draw, const RECT& part, const uint32_t* frame, int pitch);
    void PutOver(Plane& plane, const Draw& draw, const RECT& part, const uint32_t* frame, int pitch);
    void CopyPixel(const Plane& from, size_t fromBlock, size_t fromPixel, Plane& to, LONG x, LONG y);
    void Render(const RECT& part, const text::Placement& at, const uint32_t* frame, int pitch);

    mutable std::mutex m_mutex; // the loading screen draws on its own thread
    int m_w = 0;
    int m_h = 0;
    int m_across = 0; // blocks
    int m_down = 0;
    Plane m_panels;
    Plane m_pointer;
    std::vector<Seen> m_seen;
    RECT m_beforeRect = {};
    std::vector<uint32_t> m_before;
    std::vector<text::Placement> m_placements;
    text::Overlay m_overlay;
    RECT m_changed = {}; // of the overlay, in this Compose
    // Render's own.
    std::vector<uint32_t> m_local;
    std::vector<uint32_t> m_across4;
};

// The engine frame's layer, and that of the surface it puts small pictures
// together on (one each per process).
Layer& Frame();
Layer& Fx();

}
