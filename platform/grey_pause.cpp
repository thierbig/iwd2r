#define NOMINMAX
#include "platform/grey_pause.h"

#include <algorithm>
#include <atomic>
#include <cctype>

namespace platform::grey_pause {

namespace {
    std::atomic<bool> g_on { false };
    const double kFadeMs = 200;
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
    const bool on = !g_on;
    g_on = on;
    return on;
}

bool On() { return g_on; }

double Fade::Next(bool grey, uint64_t ms)
{
    const double goal = grey ? 1 : 0;
    const double step = m_begun ? static_cast<double>(ms - std::min(m_last, ms)) / kFadeMs : 1;
    m_grey = goal > m_grey ? std::min(goal, m_grey + step) : std::max(goal, m_grey - step);
    m_last = ms;
    m_begun = true;
    return m_grey;
}

void Fill(const uint32_t* from, size_t count, double grey, uint32_t* to)
{
    // In 1/256; the weights of the channels are the eye's.
    const uint32_t most = static_cast<uint32_t>(std::clamp(grey, 0.0, 1.0) * 256 + 0.5);
    const uint32_t own = 256 - most;
    for (size_t i = 0; i < count; i++) {
        const uint32_t pixel = from[i];
        const uint32_t r = pixel >> 16 & 0xFF;
        const uint32_t g = pixel >> 8 & 0xFF;
        const uint32_t b = pixel & 0xFF;
        const uint32_t bright = ((77 * r + 150 * g + 29 * b + 128) >> 8) * most + 128;
        to[i] = (pixel & 0xFF000000) | ((r * own + bright) >> 8) << 16 | ((g * own + bright) >> 8) << 8 | ((b * own + bright) >> 8);
    }
}

void Fill(double grey, lighting::Map* map)
{
    const float most = static_cast<float>(std::clamp(grey, 0.0, 1.0));
    for (size_t i = 0; i + 3 < map->light.size(); i += 4) {
        uint16_t* const light = map->light.data() + i;
        const float r = lighting::FromHalf(light[0]);
        const float g = lighting::FromHalf(light[1]);
        const float b = lighting::FromHalf(light[2]);
        const float bright = 0.3f * r + 0.55f * g + 0.15f * b;
        light[0] = lighting::Half(r + (bright - r) * most);
        light[1] = lighting::Half(g + (bright - g) * most);
        light[2] = lighting::Half(b + (bright - b) * most);
        // The night has no blue to take back from a flame.
        uint16_t& bluer = map->from[i + 3];
        const float blue = lighting::FromHalf(bluer);
        bluer = lighting::Half(blue + (1 - blue) * most);
    }
}

}
