// Creature Outline (Program Options/Creature Outline, off by default;
// Ctrl+Shift+U): a line around the creature under the pointer, or around that
// one and a thin dark one around everyone else. This is the option;
// src/render/creature_outline finds the shapes and platform/world_marks draws.
#pragma once

#include <string>

namespace platform::creature_outline {

enum class Mode {
    Off,
    Pointed, // the creature under the pointer
    All, // a thin dark line around the others too
};

// off, pointed or all; false, and off, for anything else.
bool ParseOption(const std::string& text, Mode* mode);
const char* Name(Mode mode);
// Any thread.
void Set(Mode mode);
Mode Next(); // the new one
Mode Get();

}
