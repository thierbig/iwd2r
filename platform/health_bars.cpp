#include "platform/health_bars.h"

#include <algorithm>
#include <atomic>
#include <cctype>

namespace platform::health_bars {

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

double Filled(int hitPoints, int most)
{
    return most > 0 ? std::clamp(static_cast<double>(hitPoints) / most, 0.0, 1.0) : 0;
}

int PiecesFilled(int hitPoints, int most)
{
    if (most <= 0)
        return 1;
    if (hitPoints == most)
        return kPieces;
    // As CGameSprite::SetCharacterToolTip has it.
    const long long percent = 100LL * hitPoints / most;
    return percent > 75 ? 4 : percent > 50 ? 3
        : percent > 25                     ? 2
                                           : 1;
}

double Height::Next(double top, bool calm)
{
    if (m_shown == 0) {
        m_lowest = top;
        m_shown = top;
        m_calm = calm;
        return m_shown;
    }
    if (calm) {
        m_lowest = m_calm ? std::min(m_lowest, top) : top;
        m_calm = true;
    }
    m_shown += (m_lowest - m_shown) * 0.2;
    return m_shown;
}

}
