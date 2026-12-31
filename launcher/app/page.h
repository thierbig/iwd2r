// What the pages in app.cpp and mods_page.cpp are made of.
#pragma once

#include "launcher/app/theme.h"

#include <cstdint>
#include <string>
#include <vector>

namespace launcher {

constexpr float kFooter = 68; // kept free at the bottom for the buttons

// The page's title with a small line at the right, then the part that
// scrolls when it is too long; footer is kept free below it.
void BeginPage(const char* title, const char* corner, float footer);
// The buttons' row at the bottom; what follows is at its right end.
void StartFooter(float buttonsWidth);
// A stand for one button of the width of Next, the same on every page.
ImVec2 WideButton();
void Gap(float size);

bool TextField(const char* id, std::string& text, const char* hint);
bool Combo(const char* id, const std::vector<std::string>& labels, int& chosen);

void OpenLink(const std::string& address);
// Opens a folder in the system's file manager, or a file.
void OpenFolder(const std::string& folder);

// "about 5 minutes".
std::string TimeText(double seconds);

// What a copy of the game takes.
constexpr uint64_t kVanillaSize = 1400000000;
constexpr uint64_t kIwd2eeSize = 2100000000;

}
