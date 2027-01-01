#define NOMINMAX
#include "platform/os_pointer.h"

#include "platform/classic_look.h"
#include "platform/gamepad.h"
#include "platform/present.h"
#include "platform/replay.h"
#include "platform/script.h"

#include <SDL3/SDL.h>

#include <atomic>
#include <cstdio>
#include <list>

namespace platform::os_pointer {

namespace {

    // Pictures the system has, the last used first: animations come round again.
    constexpr size_t kHeld = 48;

    struct Held {
        Image image;
        SDL_Cursor* cursor = nullptr;
    };

    std::atomic<bool> g_on { false };
    std::atomic<bool> g_shown { false };
    std::atomic<bool> g_hide { false }; // asked for by another thread

    // The main thread's.
    std::list<Held>& All()
    {
        static std::list<Held> all;
        return all;
    }

    bool Same(const Image& a, const Image& b)
    {
        return a.width == b.width && a.height == b.height && a.hotX == b.hotX && a.hotY == b.hotY && a.pixels == b.pixels;
    }

    SDL_Cursor* CursorOf(const Image& image)
    {
        std::list<Held>& all = All();
        for (auto it = all.begin(); it != all.end(); ++it) {
            if (Same(it->image, image)) {
                all.splice(all.begin(), all, it);
                return it->cursor;
            }
        }
        std::vector<uint32_t> pixels = image.pixels;
        SDL_Surface* const surface = SDL_CreateSurfaceFrom(image.width, image.height, SDL_PIXELFORMAT_ARGB8888, pixels.data(), image.width * 4);
        SDL_Cursor* const cursor = surface ? SDL_CreateColorCursor(surface, image.hotX, image.hotY) : nullptr;
        SDL_DestroySurface(surface);
        if (cursor)
            all.push_front({ image, cursor });
        return cursor;
    }

}

void SetOn(bool on) { g_on = on; }

bool Toggle()
{
    g_on = !g_on;
    return g_on;
}

bool On() { return g_on; }

bool Ready(SDL_Window* window)
{
    POINT point;
    // The original's moves with its frames (platform/classic_look.h).
    return g_on && !classic_look::Drawn() && window && SDL_GetMouseFocus() == window && !replay::Active() && !script::InjectedCursor(&point) && !gamepad::VirtualCursor(&point);
}

bool Show(const Image& image)
{
    if (image.width <= 0 || image.height <= 0 || image.pixels.size() != static_cast<size_t>(image.width) * static_cast<size_t>(image.height))
        return false;
    SDL_Cursor* const cursor = CursorOf(image);
    if (!cursor || !SDL_SetCursor(cursor)) {
        std::fprintf(stderr, "pointer: the system can't show the game's (%s), the game draws it\n", SDL_GetError());
        g_on = false;
        Release();
        SDL_HideCursor();
        return false;
    }
    g_hide = false;
    g_shown = true;
    SDL_ShowCursor();
    // The one shown is the first.
    while (All().size() > kHeld) {
        SDL_DestroyCursor(All().back().cursor);
        All().pop_back();
    }
    return true;
}

bool Shown() { return g_shown; }

void Hide()
{
    if (!g_shown)
        return;
    if (!present::OnPresentThread()) {
        g_hide = true;
        return;
    }
    g_hide = false;
    g_shown = false;
    SDL_HideCursor();
}

void Pump()
{
    if (g_hide.exchange(false))
        Hide();
}

void Release()
{
    g_hide = false;
    if (g_shown.exchange(false))
        SDL_SetCursor(SDL_GetDefaultCursor());
}

}
