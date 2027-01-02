// Follow Camera (Program Options/Follow Camera, off by default; Ctrl+Shift+G):
// while they walk, the view stays over the characters that are selected, or
// over the whole party when none is. The world's side is
// src/render/follow_camera.h.
#pragma once

#include <string>

namespace platform::follow_camera {

// on, 1, off or 0; false, and off, for anything else.
bool ParseOption(const std::string& text, bool* on);
// Any thread.
void SetOn(bool on);
bool Toggle(); // the new state
bool On();

struct Point {
    double x = 0;
    double y = 0;
};

// One follower: where the view goes from tick to tick, 30 of them a second.
class Glide {
public:
    // The player moved the view: it is theirs until the walkers have stood
    // still and walk again. Step sees a jump of the view (a click on the map)
    // by itself.
    void ByHand();
    // Something else has the view (a fight, a scene) or the option is off.
    void Rest()
    {
        m_settle = 0;
        m_moved = false;
    }
    // from is where the view is, to where the walkers are in its middle. True
    // when the view moves, to *next.
    bool Step(bool walking, Point from, Point to, Point* next);

private:
    bool m_byHand = false;
    int m_stood = kStood; // ticks since the last step
    int m_settle = 0; // ticks the view still has to arrive
    bool m_moved = false; // by the last Step
    Point m_from; // the view before it
    Point m_at; // and after it, with its fraction
    static constexpr int kStood = 10;
    static constexpr int kSettle = 45;
};

}
