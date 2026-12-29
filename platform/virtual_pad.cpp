#include "platform/virtual_pad.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <sstream>

namespace platform::virtual_pad {

namespace {

    SDL_JoystickID g_id = 0;
    SDL_Joystick* g_pad = nullptr;

    bool IsTrigger(SDL_GamepadAxis axis)
    {
        return axis == SDL_GAMEPAD_AXIS_LEFT_TRIGGER || axis == SDL_GAMEPAD_AXIS_RIGHT_TRIGGER;
    }

    // A trigger's axis runs from the lowest value at rest to the highest.
    bool SetAxis(SDL_GamepadAxis axis, float value)
    {
        value = std::clamp(value, IsTrigger(axis) ? 0.0f : -1.0f, 1.0f);
        const float raw = IsTrigger(axis) ? value * 65535.0f - 32768.0f : value * 32767.0f;
        return SDL_SetJoystickVirtualAxis(g_pad, axis, static_cast<Sint16>(std::lround(raw)));
    }

    bool Rest()
    {
        bool ok = true;
        for (int axis = 0; axis < SDL_GAMEPAD_AXIS_COUNT; ++axis)
            ok = SetAxis(static_cast<SDL_GamepadAxis>(axis), 0.0f) && ok;
        for (int button = 0; button < SDL_GAMEPAD_BUTTON_COUNT; ++button)
            ok = SDL_SetJoystickVirtualButton(g_pad, button, false) && ok;
        return ok;
    }

    void Unplug()
    {
        if (g_pad)
            SDL_CloseJoystick(g_pad);
        if (g_id)
            SDL_DetachVirtualJoystick(g_id);
        g_pad = nullptr;
        g_id = 0;
    }

    bool Plug()
    {
        if (g_pad)
            return true;
        // The hidden window may never have the keyboard's focus.
        SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
        if (!SDL_InitSubSystem(SDL_INIT_GAMEPAD))
            return false;
        SDL_VirtualJoystickDesc desc;
        SDL_INIT_INTERFACE(&desc);
        desc.type = SDL_JOYSTICK_TYPE_GAMEPAD;
        desc.naxes = SDL_GAMEPAD_AXIS_COUNT;
        desc.nbuttons = SDL_GAMEPAD_BUTTON_COUNT;
        desc.name = "iwd2r test pad";
        g_id = SDL_AttachVirtualJoystick(&desc);
        g_pad = g_id ? SDL_OpenJoystick(g_id) : nullptr;
        if (!g_pad || !Rest()) {
            Unplug();
            return false;
        }
        return true;
    }

    bool Set(const std::string& word)
    {
        const size_t equals = word.find('=');
        if (equals == std::string::npos || !g_pad)
            return false;
        const std::string name = word.substr(0, equals);
        char* end = nullptr;
        const float value = std::strtof(word.c_str() + equals + 1, &end);
        if (end == word.c_str() + equals + 1 || *end != '\0' || !std::isfinite(value))
            return false;
        const SDL_GamepadAxis axis = SDL_GetGamepadAxisFromString(name.c_str());
        if (axis != SDL_GAMEPAD_AXIS_INVALID)
            return SetAxis(axis, value);
        const SDL_GamepadButton button = SDL_GetGamepadButtonFromString(name.c_str());
        return button != SDL_GAMEPAD_BUTTON_INVALID && SDL_SetJoystickVirtualButton(g_pad, button, value != 0.0f);
    }

}

bool Request(const std::string& text, std::string& why)
{
    std::istringstream words(text);
    std::string word;
    while (words >> word) {
        bool ok = true;
        if (word == "plug")
            ok = Plug();
        else if (word == "unplug")
            Unplug();
        else if (word == "rest")
            ok = g_pad && Rest();
        else
            ok = Set(word);
        if (!ok) {
            why = word + (g_pad ? "" : " (no pad)");
            return false;
        }
    }
    return true;
}

}
