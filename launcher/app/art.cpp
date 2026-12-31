#include "launcher/app/art.h"

#include <SDL3/SDL.h>

#include <cstdint>
#include <cstring>
#include <iterator>

namespace launcher::art {

namespace {

    struct Loaded {
        const char* name;
        SDL_Texture* texture;
        Picture picture;
    };
    Loaded g_loaded[16] = {};
    int g_count = 0;

}

void Load(SDL_Renderer* renderer)
{
    Free();
    int count = 0;
    const File* const files = Files(&count);
    for (int i = 0; i < count && g_count < static_cast<int>(std::size(g_loaded)); ++i) {
        SDL_Surface* const surface = SDL_LoadPNG_IO(SDL_IOFromConstMem(files[i].bytes, files[i].size), true);
        SDL_Texture* const texture = surface != nullptr ? SDL_CreateTextureFromSurface(renderer, surface) : nullptr;
        if (texture != nullptr) {
            SDL_SetTextureScaleMode(texture, SDL_SCALEMODE_LINEAR);
            g_loaded[g_count++] = { files[i].name, texture, { static_cast<ImTextureID>(reinterpret_cast<uintptr_t>(texture)), static_cast<float>(surface->w), static_cast<float>(surface->h) } };
        }
        SDL_DestroySurface(surface);
    }
}

void Free()
{
    for (int i = 0; i < g_count; ++i)
        SDL_DestroyTexture(g_loaded[i].texture);
    g_count = 0;
}

void SetIcon(SDL_Window* window)
{
    int count = 0;
    const File* const files = Files(&count);
    for (int i = 0; i < count; ++i) {
        if (std::strcmp(files[i].name, "icon") == 0) {
            SDL_Surface* const surface = SDL_LoadPNG_IO(SDL_IOFromConstMem(files[i].bytes, files[i].size), true);
            if (surface != nullptr)
                SDL_SetWindowIcon(window, surface);
            SDL_DestroySurface(surface);
        }
    }
}

const Picture& Get(const char* name)
{
    static const Picture kNone;
    for (int i = 0; i < g_count; ++i) {
        if (std::strcmp(g_loaded[i].name, name) == 0)
            return g_loaded[i].picture;
    }
    return kNone;
}

}
