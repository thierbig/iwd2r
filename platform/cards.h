// Small cards of text over the picture, drawn by the presenter at the
// window's resolution in the running text's face: what is active on a
// character (src/PortraitStatus.h) and the other player's options that show
// something more. They stand beside what they are about and never take the
// mouse, unless one has a click of its own. In the original's look
// (platform/classic_look.h) none is drawn.
#pragma once

#include "compat/win_types.h"
#include "platform/text_overlay.h"

#include <SDL3/SDL.h>

#include <cstdint>
#include <functional>
#include <string>
#include <vector>

namespace platform::cards {

constexpr uint32_t kPlain = 0xE6E0D2;
constexpr uint32_t kTitle = 0xE3C77A;
constexpr uint32_t kFaint = 0xA39B8B;
constexpr uint32_t kGood = 0x8FE388;
constexpr uint32_t kBad = 0xF09A86;

struct Line {
    std::string text; // Windows-1252, as the game's own
    std::string value; // at the right end
    uint32_t color = kPlain;
    uint32_t valueColor = kPlain;
    bool rule = false; // a thin line over it

    bool operator==(const Line& o) const { return text == o.text && value == o.value && color == o.color && valueColor == o.valueColor && rule == o.rule; }
};

struct Card {
    std::vector<Line> lines;
    RECT about = {}; // what it stands beside, in pixels of the engine's frame
    bool inside = false; // at the top of about, in its middle, and not beside it; in the interface's size over the world too
    int widest = 260; // in pixels of the original's interface; longer lines are broken
};

// The places for a card, each with one at most.
enum class Place {
    Hover, // beside what the mouse is on
    Journal, // at the top of the world (platform/journal_note.h)
    Achievement, // at the top of the world (src/render/achievements.h)
    kCount,
};

// Any thread. A card goes when nobody has shown it again for a quarter of a
// second, so a screen that is left takes its cards along.
void Show(Place place, const Card& card);
void Hide(Place place);
bool Any();
// Whether somebody shows the card of that place. Any thread.
bool On(Place place);
// Takes the cards nobody shows any more off the picture. The presenter's.
void Expire();
// Where the card lies in the window's pixels; empty, when it isn't shown. For
// one that can be clicked. Any thread.
RECT Where(Place place);

// The cards on an output of that size, and under over (may be null) when
// there is one. Null, when there is nothing to draw. The presenter's.
const text::Overlay* Compose(const std::vector<text::Placement>& placements, int width, int height, const text::Overlay* over);

// Where a card of that size goes: over, left of, right of or under about,
// whichever fits first, and inside the output.
RECT Beside(const RECT& about, int cardW, int cardH, int width, int height, int gap);

}
