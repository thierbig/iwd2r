#include "platform/hotkey.h"

#include <string>

namespace platform {

bool ParseHotkey(const char* text, Hotkey* out)
{
    std::string rest = text ? text : "";
    const auto trim = [](std::string part) {
        const size_t first = part.find_first_not_of(" \t");
        return first == std::string::npos ? std::string() : part.substr(first, part.find_last_not_of(" \t") - first + 1);
    };
    const auto same = [](const std::string& a, const char* b) { return SDL_strcasecmp(a.c_str(), b) == 0; };
    rest = trim(rest);
    Hotkey key;
    if (rest.empty() || same(rest, "off") || same(rest, "none")) {
        *out = key;
        return true;
    }
    for (size_t plus = rest.find('+'); plus != std::string::npos && plus + 1 < rest.size(); plus = rest.find('+')) {
        const std::string part = trim(rest.substr(0, plus));
        if (same(part, "ctrl") || same(part, "control"))
            key.ctrl = true;
        else if (same(part, "shift"))
            key.shift = true;
        else if (same(part, "alt"))
            key.alt = true;
        else
            return false;
        rest = trim(rest.substr(plus + 1));
    }
    key.code = SDL_GetKeyFromName(rest.c_str());
    // Letters, digits and the like are typed; the others have no character.
    const bool types = (key.code & SDLK_SCANCODE_MASK) == 0;
    if (key.code == SDLK_UNKNOWN || (types && !key.ctrl && !key.alt))
        return false;
    *out = key;
    return true;
}

std::string HotkeyName(const Hotkey& key)
{
    if (key.code == SDLK_UNKNOWN)
        return {};
    return std::string(key.ctrl ? "Ctrl+" : "") + (key.shift ? "Shift+" : "") + (key.alt ? "Alt+" : "") + SDL_GetKeyName(key.code);
}

bool IsHotkey(const Hotkey& key, const SDL_KeyboardEvent& event)
{
    if (key.code == SDLK_UNKNOWN)
        return false;
    const auto held = [&](SDL_Keymod mod) { return (event.mod & mod) != 0; };
    // AltGr types: on Windows it is Ctrl and the right Alt.
    return held(SDL_KMOD_CTRL) == key.ctrl && held(SDL_KMOD_SHIFT) == key.shift && held(SDL_KMOD_ALT) == key.alt && !held(SDL_KMOD_GUI)
        && (event.key == key.code || SDL_GetKeyFromScancode(event.scancode, SDL_KMOD_NONE, false) == key.code);
}

}
