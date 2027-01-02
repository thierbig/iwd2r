// Grey When Paused (Program Options/Grey Pause, off by default; Ctrl+Shift+Y):
// the world loses its colour while the game is paused. The circles on the
// ground, the marks over the world (platform/world_marks.h), the panels, the
// texts and the pointer keep theirs. Only the picture that is shown changes
// (platform/world_view.h).
#pragma once

#include "platform/lighting.h"

#include <cstdint>
#include <string>
#include <vector>

namespace platform::grey_pause {

// on or off; false, and off, for anything else.
bool ParseOption(const std::string& text, bool* on);
void SetOn(bool on);
bool Toggle(); // the new state
bool On();

// How grey the world is, which comes and goes within a fifth of a second.
class Fade {
public:
    // At ms, a clock; the first call is there at once.
    double Next(bool grey, uint64_t ms);

private:
    double m_grey = 0;
    uint64_t m_last = 0;
    bool m_begun = false;
};

struct Scene {
    double grey = 0; // 0 to 1
    // Pixels of the world's surface that keep their colour, row by row, each
    // as y * width + x.
    std::vector<uint32_t> kept;
    int width = 0;
};

// The XRGB8888 pixels from on, to to.
void Fill(const uint32_t* from, size_t count, double grey, uint32_t* to);
// The light falls without its colours too.
void Fill(double grey, lighting::Map* map);

}
