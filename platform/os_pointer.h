// The pointer drawn by the system instead of into the game's frame, with the
// game's own picture (render/mouse_pointer.h). It then follows the hand at
// once; in the frame it moves only as often as the game draws one.
#pragma once

#include <cstdint>
#include <vector>

struct SDL_Window;

namespace platform::os_pointer {

struct Image {
    std::vector<uint32_t> pixels; // ARGB8888, straight alpha
    int width = 0;
    int height = 0;
    int hotX = 0;
    int hotY = 0;
};

// Program Options/Smooth Pointer.
void SetOn(bool on);
// The Ctrl+Shift+P hotkey. Returns the new state.
bool Toggle();
bool On();

// Whether the pointer in window is the player's own mouse, over the window:
// not a script's, a replay's or a controller's, and not outside. Main thread.
bool Ready(SDL_Window* window);

// Main thread. False when the system has no such pointer; it is not asked
// again then.
bool Show(const Image& image);
bool Shown();

// From any thread; another one's takes effect in Pump.
void Hide();
void Pump();

// Someone else needs the system's own arrow.
void Release();

}
