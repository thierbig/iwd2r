// WASD Panning (Program Options/WASD Panning, off by default; Ctrl+Shift+W):
// W, A, S and D move the view of the world while they are held. Their own
// hotkeys in the world rest then, except with Shift. Typing and the other
// screens are not touched (src/render/wasd_panning.h).
#pragma once

#include <string>

namespace platform::wasd {

// on, 1, off or 0; false, and off, for anything else.
bool ParseOption(const std::string& text, bool* on);
// Any thread.
void SetOn(bool on);
bool Toggle(); // the new state
bool On();

// The keys as bits.
enum : unsigned {
    kUp = 1,
    kLeft = 2,
    kDown = 4,
    kRight = 8,
};
unsigned Bit(int vk); // 0 for another key
// The engine's scroll state (CGameArea::m_nKeyScrollState) for the keys that
// are down: 1 up and clockwise to 8 up left; 0 for none, and for two that
// cancel each other out.
int ScrollState(unsigned keys);

}
