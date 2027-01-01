// The SDL video driver for tests of the gpu presenter: one whose hidden
// windows a GPU device can be made for.
#pragma once

#include <SDL3/SDL.h>

// SDL's offscreen driver: windows without a display, and Vulkan through
// VK_EXT_headless_surface. SDL makes a Metal device only with a driver that
// has Metal views, so on macOS it is the real one; the tests' windows are
// hidden, and the process takes neither the focus nor a place in the Dock.
#ifdef __APPLE__
constexpr const char* kGpuVideoDriver = "cocoa";
#else
constexpr const char* kGpuVideoDriver = "offscreen";
#endif

// SDL_Init(SDL_INIT_VIDEO) with it. SDL_ResetHint(SDL_HINT_VIDEO_DRIVER) after
// SDL_Quit. On a Mac without a screen session the gpu tests skip, as they do
// where there is no Vulkan.
inline bool InitGpuVideo()
{
    SDL_SetHint(SDL_HINT_MAC_BACKGROUND_APP, "1");
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, kGpuVideoDriver, SDL_HINT_OVERRIDE);
    if (SDL_Init(SDL_INIT_VIDEO))
        return true;
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "offscreen", SDL_HINT_OVERRIDE);
    return SDL_Init(SDL_INIT_VIDEO);
}
