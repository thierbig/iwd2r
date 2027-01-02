#include "platform/highlight_key.h"

#include "platform/win32_api.h"
#include "platform/window.h"

#include <SDL3/SDL.h>

#include <atomic>

namespace platform::highlight_key {

namespace {
    std::atomic<int> g_vk { VK_MENU };
}

bool ParseOption(const std::string& text, int* vk)
{
    const size_t first = text.find_first_not_of(" \t");
    const std::string name = first == std::string::npos ? std::string() : text.substr(first, text.find_last_not_of(" \t") - first + 1);
    const auto same = [&](const char* word) { return SDL_strcasecmp(name.c_str(), word) == 0; };
    int key = 0;
    if (same("Alt"))
        key = VK_MENU;
    else if (same("Ctrl") || same("Control"))
        key = VK_CONTROL;
    else if (same("Shift"))
        key = VK_SHIFT;
    else
        key = platform::window::VKForScancode(SDL_GetScancodeFromName(name.c_str()));
    // These two answer and leave.
    if (key == 0 || key == VK_RETURN || key == VK_ESCAPE)
        return false;
    *vk = key;
    return true;
}

void Set(int vk) { g_vk = vk; }

int Get() { return g_vk; }

}
