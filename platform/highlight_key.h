// Highlight Key (Program Options, an iwd2r key, Alt by default): the key that
// shows doors, containers and piles on the ground while it is held
// (src/render/highlight_key.h).
#pragma once

#include <string>

namespace platform::highlight_key {

// A key's name ("Alt", "Tab", "H", "F9") as its virtual key. False, and no
// change, for anything else and for a key the game can't read.
bool ParseOption(const std::string& text, int* vk);
// Any thread. VK_MENU is Alt.
void Set(int vk);
int Get();

}
