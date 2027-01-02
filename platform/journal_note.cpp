#define NOMINMAX
#include "platform/journal_note.h"

#include "platform/cards.h"
#include "platform/classic_look.h"

#include <algorithm>
#include <atomic>

namespace platform::journal_note {

namespace {
    constexpr double kSlides = 0.25; // seconds in, and out again
    constexpr double kStays = 7;
    constexpr size_t kLongest = 95;

    std::atomic<bool> g_held { false };
    std::atomic<Press> g_press { Press::None };
}

void Queue::Add(unsigned long entry, const std::string& text)
{
    m_count++;
    m_entry = entry;
    m_text = text;
    m_shown = std::min(m_shown, kSlides); // the time starts again, where the note is
}

bool Queue::Step(double seconds, bool may)
{
    if (m_count == 0 || !may)
        return false;
    // The world was away for a while: no reason to skip the note.
    m_shown += std::clamp(seconds, 0.0, 0.1);
    if (m_shown >= kStays)
        Clear();
    return m_count != 0;
}

double Queue::Slid() const
{
    const double way = std::clamp(std::min(m_shown, kStays - m_shown) / kSlides, 0.0, 1.0);
    return 1 - (1 - way) * (1 - way);
}

std::string FirstLine(const std::string& text)
{
    const size_t from = text.find_first_not_of(" \r\n\t");
    if (from == std::string::npos)
        return {};
    std::string line = text.substr(from, text.find_first_of("\r\n", from) - from);
    if (line.size() > kLongest) {
        line.resize(kLongest);
        line.resize(std::min(line.size(), line.find_last_of(' ')));
        line.resize(line.find_last_not_of(" ,.;:-") + 1);
        line += "...";
    }
    return line;
}

bool HandleEvent(const SDL_Event& event, SDL_Window* window)
{
    if (event.type == SDL_EVENT_MOUSE_BUTTON_UP && g_held) {
        g_held = SDL_GetMouseState(nullptr, nullptr) != 0;
        return true;
    }
    if (event.type != SDL_EVENT_MOUSE_BUTTON_DOWN || classic_look::Shown())
        return false;
    const RECT where = cards::Where(cards::Place::Journal);
    const float density = window ? SDL_GetWindowPixelDensity(window) : 1.0f;
    const LONG x = static_cast<LONG>(event.button.x * density);
    const LONG y = static_cast<LONG>(event.button.y * density);
    if (x < where.left || x >= where.right || y < where.top || y >= where.bottom)
        return false;
    g_held = true;
    g_press = event.button.button == SDL_BUTTON_LEFT ? Press::Open : Press::Close;
    return true;
}

bool HasMouse() { return g_held; }

Press Taken() { return g_press.exchange(Press::None); }

}
