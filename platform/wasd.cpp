#include "platform/wasd.h"

#include <algorithm>
#include <atomic>
#include <cctype>

namespace platform::wasd {

namespace {
    std::atomic<bool> g_on { false };
}

bool ParseOption(const std::string& text, bool* on)
{
    std::string word(text);
    std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    *on = word == "on" || word == "1";
    return *on || word == "off" || word == "0";
}

void SetOn(bool on) { g_on = on; }

bool Toggle()
{
    g_on = !g_on;
    return g_on;
}

bool On() { return g_on; }

unsigned Bit(int vk)
{
    switch (vk) {
    case 'W':
        return kUp;
    case 'A':
        return kLeft;
    case 'S':
        return kDown;
    case 'D':
        return kRight;
    default:
        return 0;
    }
}

int ScrollState(unsigned keys)
{
    const int x = ((keys & kRight) != 0 ? 1 : 0) - ((keys & kLeft) != 0 ? 1 : 0);
    const int y = ((keys & kDown) != 0 ? 1 : 0) - ((keys & kUp) != 0 ? 1 : 0);
    static constexpr int kStates[3][3] = {
        { 8, 1, 2 },
        { 7, 0, 3 },
        { 6, 5, 4 },
    };
    return kStates[y + 1][x + 1];
}

}
