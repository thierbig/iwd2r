#include "platform/follow_camera.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cmath>

namespace platform::follow_camera {

namespace {
    std::atomic<bool> g_on { false };
    constexpr double kPart = 0.15; // of the way left, each tick
    constexpr double kNear = 16; // the view is where Glide left it, or a tick behind
    constexpr double kJump = 200; // more than a turn of the wheel moves it

    // Whether at is further than kJump from all between a and b.
    bool Jumped(double at, double a, double b) { return at < std::min(a, b) - kJump || at > std::max(a, b) + kJump; }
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

void Glide::ByHand()
{
    m_byHand = true;
    Rest();
}

bool Glide::Step(bool walking, Point from, Point to, Point* next)
{
    if (m_moved && (Jumped(from.x, m_from.x, m_at.x) || Jumped(from.y, m_from.y, m_at.y)))
        ByHand();
    if (walking) {
        if (m_byHand && m_stood >= kStood)
            m_byHand = false;
        m_stood = 0;
        m_settle = m_byHand ? 0 : kSettle;
    } else {
        m_stood = std::min(m_stood + 1, kStood);
        m_settle = std::max(m_settle - 1, 0);
    }
    m_moved = !m_byHand && m_settle > 0;
    if (!m_moved)
        return false;
    // The view is held on the map and in whole pixels; the fraction is kept
    // here as long as nothing else moved it.
    if (std::abs(m_at.x - from.x) > kNear)
        m_at.x = from.x;
    if (std::abs(m_at.y - from.y) > kNear)
        m_at.y = from.y;
    m_at.x += (to.x - m_at.x) * kPart;
    m_at.y += (to.y - m_at.y) * kPart;
    m_from = from;
    *next = m_at;
    return true;
}

}
