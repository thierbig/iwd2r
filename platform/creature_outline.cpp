#include "platform/creature_outline.h"

#include <algorithm>
#include <atomic>
#include <cctype>

namespace platform::creature_outline {

namespace {
    std::atomic<Mode> g_mode { Mode::Off };
}

bool ParseOption(const std::string& text, Mode* mode)
{
    std::string word(text);
    std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    for (const Mode one : { Mode::Off, Mode::Pointed, Mode::All }) {
        if (word == Name(one)) {
            *mode = one;
            return true;
        }
    }
    *mode = Mode::Off;
    return false;
}

const char* Name(Mode mode)
{
    switch (mode) {
    case Mode::Pointed:
        return "pointed";
    case Mode::All:
        return "all";
    default:
        return "off";
    }
}

void Set(Mode mode) { g_mode = mode; }

Mode Next()
{
    const Mode next = g_mode == Mode::Off ? Mode::Pointed : g_mode == Mode::Pointed ? Mode::All
                                                                                    : Mode::Off;
    g_mode = next;
    return next;
}

Mode Get() { return g_mode; }

}
