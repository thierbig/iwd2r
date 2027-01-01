// The picture's switches in a small panel over the running game
// (Ctrl+Shift+O): a row each, with what is on now and its key. A click on a row
// does what the key does (platform/window.cpp, Switch). The game goes on behind
// it and gets no click that is on the panel.
#pragma once

#include "platform/text_overlay.h"

#include <SDL3/SDL.h>

#include <functional>

namespace platform::options_panel {

// Main thread. Not in the replay mode.
void Toggle();
bool IsOpen();

// Main thread, an SDL event: true when it is the panel's and not the game's.
// press gets the key of the row that was clicked.
bool HandleEvent(const SDL_Event& event, SDL_Window* window, const std::function<void(SDL_Scancode)>& press);

// Any thread: whether the mouse's buttons are the panel's now.
bool HasMouse();

// The panel in an output of that size, null while it is closed. The
// presenter's.
const text::Overlay* Compose(int width, int height);

// The row's key at an output pixel, as last composed; unknown for none.
SDL_Scancode At(float x, float y);

}
