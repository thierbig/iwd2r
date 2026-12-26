// The HD pack's portraits (Program Options/HD Pack=<folder>, an iwd2r
// option): <folder>/portraits/<NAME>_L.BMP, 420x660, 24-bit, twice the size of
// the game's own <NAME>_L.
//
// The engine draws its portrait as always; src/render/portrait_art hands over
// where, and the colours it left there. When the frame is presented at more
// than one output pixel per frame pixel, every pixel that still holds its
// colour is shown from the pack's picture. What was drawn over it (a popup, the
// dither of a panel that is off, the pointer) is shown as the frame has it.
#pragma once

#include "compat/win_types.h"
#include "platform/text_overlay.h"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace platform::portraits {

constexpr int kWidth = 420;
constexpr int kHeight = 660;

// The pack's folder; empty (the default) for none. False, and none, when it
// has no portraits/*_L.BMP. Only the names are read here, a picture when it is
// first shown.
bool SetFolder(const std::string& folder);
bool Available();
// Whether the pack has a file for a resource name (any case).
bool Has(const std::string& name);

// A 24-bit uncompressed BMP of exactly kWidth x kHeight as XRGB8888; false,
// and nothing read past the header, for anything else.
bool ReadBmp(const std::string& path, std::vector<uint32_t>* pixels);

// Something was drawn over rect of the frame: no portrait is there any more.
void Forget(const RECT& rect);
// The engine drew the portrait name over image (all of it, frame pixels), of
// which drawn is new; frame is the frame after that. light is what the
// brightness setting does to a channel. The portrait is gone once still()
// says no.
void Put(const std::string& name, const RECT& image, const RECT& drawn, const uint32_t* frame, int frameW, int frameH, int pitchPixels,
    const std::array<uint8_t, 256>& light, bool (*still)());

// The overlay for a frame: the portraits where they show, text (may be null)
// over them. Null when none shows, or at one output pixel per frame pixel.
const text::Overlay* Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn);

}
