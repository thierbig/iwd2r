// A key of iwd2r's own as icewind2.ini has it (Bug Report Key, Classic Look
// Key): "Ctrl+Shift+B", "Alt+F9", "Insert" or "off".
#pragma once

#include <SDL3/SDL.h>

namespace platform {

struct Hotkey {
    SDL_Keycode code = SDLK_UNKNOWN; // unknown: off
    bool ctrl = false;
    bool shift = false;
    bool alt = false;
};

// False, and no change, for anything that is no key, and for a key that types
// without Ctrl or Alt. "off", "none" and nothing are off.
bool ParseHotkey(const char* text, Hotkey* key);
// Whether the event is that key with those modifiers and no other.
bool IsHotkey(const Hotkey& key, const SDL_KeyboardEvent& event);

}
