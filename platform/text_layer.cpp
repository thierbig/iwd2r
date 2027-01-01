#define NOMINMAX
#include "platform/text_layer.h"

#include <algorithm>
#include <cctype>
#include <cstdlib>
#include <cstring>
#include <iterator>
#include <string>
#include <utility>

namespace platform::text {

namespace {

    // A glyph not shown for this many presents is forgotten once the layer
    // holds more than kSoftLimit glyphs (about half a minute at 60 frames a
    // second: longer than the pointer rests over one character, whose
    // save-under brings the tags back when it moves).
    const uint32_t kForgetAfter = 1800;
    // A covered one: longer than the flip chain, whose surfaces show in turn.
    const uint32_t kForgetCoveredAfter = 8;
    const size_t kSoftLimit = 4096;
    // Above this, the glyphs not shown in the last present go too.
    const size_t kHardLimit = 32768;

    bool Empty(const RECT& r)
    {
        return r.right <= r.left || r.bottom <= r.top;
    }

    bool Overlap(const RECT& a, const RECT& b)
    {
        return a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
    }

    bool Contains(const RECT& outer, const RECT& inner)
    {
        return inner.left >= outer.left && inner.right <= outer.right && inner.top >= outer.top && inner.bottom <= outer.bottom;
    }

    bool Alike(const Glyph& a, const Glyph& b)
    {
        return EqualRect(&a.cell, &b.cell) && EqualRect(&a.box, &b.box) && EqualRect(&a.clip, &b.clip) && a.baseline == b.baseline
            && std::memcmp(&a.capHeight, &b.capHeight, sizeof(float)) == 0 && a.colour == b.colour && a.outline == b.outline
            && a.codepoint == b.codepoint && a.face == b.face && a.flags == b.flags;
    }

    struct Settings {
        std::mutex mutex;
        bool enabled = false;
        float fontScale = 1.0f;
        std::function<bool()> toggle;
    };

    Settings& S()
    {
        static Settings settings;
        return settings;
    }

    std::string Trimmed(const char* text)
    {
        std::string s = text ? text : "";
        const size_t first = s.find_first_not_of(" \t");
        const size_t last = s.find_last_not_of(" \t");
        s = first == std::string::npos ? std::string() : s.substr(first, last - first + 1);
        for (char& c : s)
            c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        return s;
    }

}

bool IsTag(uint8_t value)
{
    return value > 0x01 && value != 0xFF && value != 0x7F && value != 0x80;
}

template <typename F>
void Layer::ForSquares(const RECT& box, F what)
{
    // Wider than high, as text is: 64 x 32 pixels.
    for (LONG y = box.top >> 5; y <= (box.bottom - 1) >> 5; y++) {
        for (LONG x = box.left >> 6; x <= (box.right - 1) >> 6; x++)
            what(m_squares[static_cast<size_t>(y * 61 + x) % m_squares.size()]);
    }
}

Glyph* Layer::Find(uint32_t serial)
{
    const auto it = std::lower_bound(m_glyphs.begin(), m_glyphs.end(), serial, [](const Glyph& g, uint32_t of) { return g.serial < of; });
    return it != m_glyphs.end() && it->serial == serial && it->tag != 0 ? &*it : nullptr;
}

void Layer::Erase(Glyph& g)
{
    const uint32_t serial = g.serial;
    ForSquares(g.box, [serial](std::vector<Near>& square) {
        square.erase(std::remove_if(square.begin(), square.end(), [serial](const Near& n) { return n.serial == serial; }), square.end());
    });
    g.tag = 0;
    m_erased++;
}

void Layer::Tidy()
{
    if (m_erased * 4 <= m_glyphs.size())
        return;
    m_glyphs.erase(std::remove_if(m_glyphs.begin(), m_glyphs.end(), [](const Glyph& g) { return g.tag == 0; }), m_glyphs.end());
    m_erased = 0;
}

uint8_t Layer::Add(const Glyph& g, std::vector<Glyph>* kept)
{
    std::lock_guard<std::mutex> lock(m_mutex);
    return AddLocked(g, kept);
}

uint8_t Layer::AddLocked(const Glyph& g, std::vector<Glyph>* kept)
{
    if (kept)
        kept->clear();
    if (Empty(g.box))
        return 0;
    const bool eachFrame = (g.flags & kEachFrame) != 0;
    uint8_t there = 0;
    bool again = false;
    bool used[256] = {};
    static thread_local std::vector<uint32_t> near;
    near.clear();
    uint32_t oldest = UINT32_MAX; // of all in the squares
    ForSquares(g.box, [&](const std::vector<Near>& square) {
        if (!square.empty())
            oldest = std::min(oldest, square.front().serial);
        for (const Near& n : square) {
            if (Overlap(n.box, g.box))
                near.push_back(n.serial);
        }
    });
    std::sort(near.begin(), near.end());
    near.erase(std::unique(near.begin(), near.end()), near.end());
    for (const uint32_t serial : near) {
        Glyph& e = *Find(serial);
        if (there == 0 && Alike(e, g)) {
            there = e.tag;
            e.seen = m_presents;
            if (e.covered) { // on top again, after the ones drawn since
                Erase(e);
                again = true;
            }
            continue;
        }
        if (!eachFrame && Contains(g.box, e.box)) {
            if (!e.covered) {
                e.covered = true;
                e.seen = m_presents;
            }
        }
        used[e.tag] = true;
        if (kept && !e.covered)
            kept->push_back(e);
    }
    if (there != 0 && !again)
        return there;
    int tag = there != 0 ? there : 1;
    while (there == 0 && tag < 255 && (!IsTag(static_cast<uint8_t>(tag)) || used[tag]))
        tag++;
    if (tag >= 255) {
        // More than 250 live glyphs overlap this one: only when much is drawn
        // without a present. The oldest one's tag, rather than none.
        tag = Find(oldest)->tag;
    }
    Glyph added = g;
    added.tag = static_cast<uint8_t>(tag);
    added.covered = false;
    added.serial = ++m_serial;
    added.seen = m_presents;
    Tidy();
    m_glyphs.push_back(added);
    ForSquares(added.box, [&](std::vector<Near>& square) { square.push_back({ added.serial, added.box }); });
    return added.tag;
}

void Layer::Clear()
{
    std::lock_guard<std::mutex> lock(m_mutex);
    m_glyphs.clear();
    m_erased = 0;
    for (std::vector<Near>& square : m_squares)
        square.clear();
}

void Layer::Shade(const RECT& rect, uint32_t* frame, int pitchPixels)
{
    std::lock_guard<std::mutex> lock(m_mutex);
    // Calls what with each of the glyph's pixels until it returns true.
    const auto any = [&](const Glyph& g, auto what) {
        for (LONG y = g.box.top; y < g.box.bottom; y++) {
            for (LONG x = g.box.left; x < g.box.right; x++) {
                uint32_t& pixel = frame[static_cast<ptrdiff_t>(y) * pitchPixels + x];
                if (TagOf(pixel) == g.tag && what(pixel))
                    return true;
            }
        }
        return false;
    };
    std::vector<Glyph> bright;
    for (const Glyph& g : m_glyphs) {
        if (g.tag != 0 && (g.flags & kShaded) == 0 && Contains(rect, g.box) && any(g, [](uint32_t) { return true; }))
            bright.push_back(g);
    }
    // All new tags first: a pixel that has one must not pass for another
    // glyph's that had it.
    std::vector<std::pair<uint32_t*, uint8_t>> tagged;
    for (const Glyph& g : bright) {
        Glyph dark = g;
        dark.flags |= kShaded;
        dark.colour = g.colour >> 1 & 0x7F7F7Fu;
        dark.outline = g.outline >> 1 & 0x7F7F7Fu;
        const uint8_t tag = AddLocked(dark, nullptr);
        any(g, [&](uint32_t& pixel) {
            tagged.emplace_back(&pixel, tag);
            return false;
        });
    }
    for (const auto& [pixel, tag] : tagged)
        *pixel = (*pixel & 0xFFFFFFu) | static_cast<uint32_t>(tag) << 24;
}

size_t Layer::Size() const
{
    std::lock_guard<std::mutex> lock(m_mutex);
    return m_glyphs.size() - m_erased;
}

std::vector<Glyph> Layer::Glyphs() const
{
    std::lock_guard<std::mutex> lock(m_mutex);
    std::vector<Glyph> out;
    out.reserve(m_glyphs.size() - m_erased);
    std::copy_if(m_glyphs.begin(), m_glyphs.end(), std::back_inserter(out), [](const Glyph& g) { return g.tag != 0; });
    return out;
}

void Layer::Presented(const std::vector<uint32_t>& visibleSerials)
{
    std::lock_guard<std::mutex> lock(m_mutex);
    m_presents++;
    for (uint32_t serial : visibleSerials) {
        if (Glyph* const g = Find(serial))
            g->seen = m_presents;
    }
    for (Glyph& g : m_glyphs) {
        const uint32_t age = m_presents - g.seen;
        if (g.tag != 0 && (((g.flags & kEachFrame) != 0 && age > 0) || (g.covered && age > kForgetCoveredAfter)))
            Erase(g);
    }
    const size_t live = m_glyphs.size() - m_erased;
    if (live > kSoftLimit) {
        const bool hard = live > kHardLimit;
        for (Glyph& g : m_glyphs) {
            const uint32_t age = m_presents - g.seen;
            if (g.tag != 0 && (age > kForgetAfter || (hard && age > 0)))
                Erase(g);
        }
    }
    Tidy();
}

uint32_t Layer::PresentCount() const
{
    std::lock_guard<std::mutex> lock(m_mutex);
    return m_presents;
}

Layer& BackLayer()
{
    static Layer layer;
    return layer;
}

void SetEnabled(bool enabled)
{
    std::lock_guard<std::mutex> lock(S().mutex);
    S().enabled = enabled;
}

bool Enabled()
{
    std::lock_guard<std::mutex> lock(S().mutex);
    return S().enabled;
}

void SetFontScale(float scale)
{
    std::lock_guard<std::mutex> lock(S().mutex);
    S().fontScale = std::min(2.0f, std::max(0.5f, scale));
}

float FontScale()
{
    std::lock_guard<std::mutex> lock(S().mutex);
    return S().fontScale;
}

bool ParseFontScale(const char* text, float* scale)
{
    const std::string s = Trimmed(text);
    if (s.empty())
        return false;
    char* end = nullptr;
    const float v = std::strtof(s.c_str(), &end);
    if (end != s.c_str() + s.size() || !(v >= 0.5f && v <= 2.0f))
        return false;
    *scale = v;
    return true;
}

bool ParseRenderer(const char* text, bool* scalable)
{
    const std::string s = Trimmed(text);
    if (s == "classic")
        *scalable = false;
    else if (s == "scalable")
        *scalable = true;
    else
        return false;
    return true;
}

void SetToggleHandler(std::function<bool()> handler)
{
    std::lock_guard<std::mutex> lock(S().mutex);
    S().toggle = std::move(handler);
}

bool Toggle()
{
    std::function<bool()> handler;
    {
        std::lock_guard<std::mutex> lock(S().mutex);
        handler = S().toggle;
    }
    return handler ? handler() : false;
}

}
