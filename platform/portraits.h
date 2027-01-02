// The HD pack's portraits (Program Options/HD Pack=<folder>, an iwd2r
// option): <folder>/portraits/<NAME>_L.BMP, 420x660, and <NAME>_S.BMP, 168x168,
// 24-bit, twice and four times the size of the game's own <NAME>_L and
// <NAME>_S. Also <folder>/portraits/<PICTURE>_T.BMP, 24-bit and of any size up
// to kLargestSpeaker each way: who talks in a conversation
// (src/render/speaker_portrait). <folder>/portraits/speakers.txt says whom each
// one shows, a line each: PICTURE, the number of the creature's name in
// dialog.tlk, its dialogue file or "-", its animation in hex. A visited area
// keeps these of a creature, but not its file's name.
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
#include <memory>
#include <string>
#include <vector>

namespace platform::portraits {

struct Size {
    int width;
    int height;
};
constexpr Size kLarge = { 420, 660 };
constexpr Size kSmall = { 168, 168 };
constexpr int kLargestSpeaker = 2048;
// The game's own sizes of the two.
constexpr Size kGameLarge = { 210, 330 };
constexpr Size kGameSmall = { 42, 42 };

// What the engine's blit does to a pixel: with grey, first the original's
// quarter of the channels' sum, then a table for each channel.
struct Light {
    std::array<uint8_t, 256> r {};
    std::array<uint8_t, 256> g {};
    std::array<uint8_t, 256> b {};
    bool grey = false;
};

// The pack's folder; empty (the default) for none. False, and none, when it
// has no portraits/*_L.BMP or *_S.BMP. Only the names are read here, a picture when it is
// first shown.
bool SetFolder(const std::string& folder);
bool Available();
// Whether a portrait is on the frame, the pack's or PutPicture's.
bool Any();
// Whether the pack has a file for a resource name (any case).
bool Has(const std::string& name);
struct Speaker {
    uint32_t name = 0;
    std::string dialog; // any case
    uint32_t animation = 0;
    std::string itself; // what tells one of a crowd from the others
};
// The pack's picture of a creature that speaks; empty for none. It must have the
// name, and the dialogue file or the animation; those with more in common go
// first. Of several that fit as well, a creature always gets the same one.
std::string SpeakerFile(const Speaker& speaker);
// Whether a resource name is a small portrait's (it ends in S).
bool Small(const std::string& name);

// A 24-bit uncompressed BMP of exactly this size (its width a multiple of 4)
// as XRGB8888; false, and nothing read past the header, for anything else.
bool ReadBmp(const std::string& path, Size size, std::vector<uint32_t>* pixels);

// The same for one of any size up to largest each way; size gets it.
bool ReadAnyBmp(const std::string& path, int largest, Size* size, std::vector<uint32_t>* pixels);

// Something was drawn over rect of the frame: no portrait is there any more.
void Forget(const RECT& rect);
// The engine drew something over rect of frame that may have holes: a portrait
// of which more than half is as before is still there.
void Covered(const RECT& rect, const uint32_t* frame, int frameW, int frameH, int pitchPixels);
// The engine is about to darken rect of frame by half: the portraits there are
// as dark.
void Shade(const RECT& rect, const uint32_t* frame, int pitchPixels);
// The engine drew the portrait name over image (all of it, frame pixels), of
// which drawn is new; frame is the frame after that. light is what
// the engine did to the picture's colours. The portrait is gone once still()
// says no.
void Put(const std::string& name, const RECT& image, const RECT& drawn, const uint32_t* frame, int frameW, int frameH, int pitchPixels,
    const Light& light, bool (*still)());

// The same for a picture that is not the pack's, of any size (XRGB8888): a
// mod's. It is shown as it is.
void PutPicture(std::shared_ptr<const std::vector<uint32_t>> picture, Size size, const RECT& image, const RECT& drawn, const uint32_t* frame,
    int frameW, int frameH, int pitchPixels, bool (*still)());

// The colour of a picture of size from, shown at size to, for the part at
// (x, y) of to that is w wide and h high: the mean of the pixels it covers, and
// between them where the picture is enlarged. 0xFF in the top byte.
uint32_t Scaled(const std::vector<uint32_t>& picture, Size from, Size to, double x, double y, double w, double h);

// The overlay for a frame: the portraits where they show, text (may be null)
// over them; shown gets the part it covers. Null, and shown left alone, when none
// shows, or at one output pixel per frame pixel.
const text::Overlay* Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn, RECT* shown = nullptr);

}
