// What the game printed, for the bug report (platform/bug_report.h).
#pragma once

#include <string>

namespace platform::log_tail {

// Process entry. The launcher sends stderr to a file, which Read reads back:
// nothing to do. When it goes elsewhere on Linux or macOS (a terminal, a
// pipe), every line is kept in memory on its way there.
void Start();

// The first `first` and the last `last` bytes of it, with a note between them
// when something is left out. why says so when nothing could be had.
std::string Read(size_t first, size_t last, std::string* why);

// The rule itself.
std::string Ends(const std::string& text, size_t first, size_t last);

}
