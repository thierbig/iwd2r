// The pictures on the pages: screenshots of iwd2r (launcher/app/art), built
// into the program.
#pragma once

#include "imgui.h"

struct SDL_Renderer;
struct SDL_Window;

namespace launcher::art {

struct Picture {
    ImTextureID texture = ImTextureID_Invalid;
    float width = 0;
    float height = 0;
};

// Once the renderer is there. A picture that can't be made stays empty, and
// the page is drawn without it.
void Load(SDL_Renderer* renderer);
// Before the renderer goes.
void Free();
// The window's icon; without it the window is as good.
void SetIcon(SDL_Window* window);
// By its file's name without ".png".
const Picture& Get(const char* name);

// Made by launcher/CMakeLists.txt.
struct File {
    const char* name;
    const unsigned char* bytes;
    size_t size;
};
const File* Files(int* count);

}
