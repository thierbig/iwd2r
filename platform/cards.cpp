#define NOMINMAX
#include "platform/cards.h"

#include "platform/classic_look.h"
#include "platform/present.h"
#include "platform/replay.h"
#include "platform/text_atlas.h"
#include "platform/text_fonts.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <memory>
#include <mutex>
#include <utility>

namespace platform::cards {

namespace {

    using Clock = std::chrono::steady_clock;
    constexpr size_t kPlaces = static_cast<size_t>(Place::kCount);
    constexpr auto kStays = std::chrono::milliseconds(250);

    struct Shown {
        Card card;
        bool on = false;
        uint64_t change = 0;
        Clock::time_point last;
        RECT where {}; // on the output
    };

    // Any thread's, under the mutex.
    struct Wanted {
        std::mutex mutex;
        std::array<Shown, kPlaces> cards;
        uint64_t changes = 0;
    };

    Wanted& W()
    {
        static Wanted wanted;
        return wanted;
    }

    // The presenter's thread's.
    struct Drawn {
        std::array<uint64_t, kPlaces> change {};
        std::array<RECT, kPlaces> about {};
        std::array<float, kPlaces> unit {};
        RECT rect {}; // what the overlay holds
        text::Overlay overlay;
        uint64_t overVersion = 0; // of what lies over them in merged
        uint64_t cardsVersion = 0;
        text::Overlay merged;
        std::unique_ptr<text::Atlas> atlas;
    };

    Drawn& D()
    {
        static Drawn drawn;
        return drawn;
    }

    uint32_t Premultiplied(uint32_t rgb, uint32_t alpha)
    {
        const auto part = [&](int shift) { return (((rgb >> shift) & 0xFF) * alpha / 255) << shift; };
        return (alpha << 24) | part(16) | part(8) | part(0);
    }

    bool Empty(const RECT& r) { return r.left >= r.right || r.top >= r.bottom; }

    RECT Join(const RECT& a, const RECT& b)
    {
        if (Empty(a))
            return b;
        if (Empty(b))
            return a;
        return { std::min(a.left, b.left), std::min(a.top, b.top), std::max(a.right, b.right), std::max(a.bottom, b.bottom) };
    }

    void Fill(text::Overlay& o, const RECT& r, uint32_t pixel)
    {
        const LONG x0 = std::clamp<LONG>(r.left, 0, o.width);
        const LONG x1 = std::clamp<LONG>(r.right, 0, o.width);
        for (LONG y = std::max<LONG>(r.top, 0); y < std::min<LONG>(r.bottom, o.height); y++) {
            const auto from = o.pixels.begin() + static_cast<ptrdiff_t>(y) * o.width;
            std::transform(from + x0, from + x1, from + x0, [&](uint32_t under) { return text::Over(pixel, under); });
        }
    }

    uint16_t Code(char c) { return text::Substitute(text::DecodeCp1252(static_cast<uint8_t>(c))); }

    float Width(text::Atlas& atlas, const std::string& text)
    {
        float wide = 0;
        for (const char c : text)
            wide += atlas.Advance(Code(c));
        return wide;
    }

    void Write(text::Overlay& o, text::Atlas& atlas, const std::string& text, float x, float base, uint32_t rgb)
    {
        for (const char c : text) {
            const text::GlyphBitmap& glyph = atlas.Glyph(Code(c), 1.0f);
            for (int gy = 0; gy < glyph.h; gy++) {
                for (int gx = 0; gx < glyph.w; gx++) {
                    const int px = static_cast<int>(std::lround(x)) + glyph.x0 + gx;
                    const int py = static_cast<int>(std::lround(base)) + glyph.y0 + gy;
                    if (px < 0 || py < 0 || px >= o.width || py >= o.height)
                        continue;
                    uint32_t& to = o.pixels[static_cast<size_t>(py) * static_cast<size_t>(o.width) + static_cast<size_t>(px)];
                    to = text::Over(Premultiplied(rgb, glyph.coverage[static_cast<size_t>(gy) * static_cast<size_t>(glyph.w) + static_cast<size_t>(gx)]), to);
                }
            }
            x += glyph.advance;
        }
    }

    // text in lines no wider than room, broken at spaces.
    std::vector<std::string> Broken(text::Atlas& atlas, const std::string& text, float room)
    {
        std::vector<std::string> lines;
        std::string line;
        size_t at = 0;
        while (at <= text.size()) {
            const size_t end = std::min(text.find(' ', at), text.size());
            const std::string word = text.substr(at, end - at);
            const std::string longer = line.empty() ? word : line + " " + word;
            if (!line.empty() && Width(atlas, longer) > room) {
                lines.push_back(line);
                line = word;
            } else {
                line = longer;
            }
            at = end + 1;
        }
        lines.push_back(line);
        return lines;
    }

    bool Same(const RECT& a, const RECT& b) { return a.left == b.left && a.top == b.top && a.right == b.right && a.bottom == b.bottom; }

    bool Same(const Card& a, const Card& b) { return a.lines == b.lines && a.widest == b.widest && a.inside == b.inside && Same(a.about, b.about); }

    // Draws the card beside about (output pixels), unit output pixels to one
    // of the interface's, and says where.
    RECT DrawCard(Drawn& d, const Card& card, const RECT& about, float unit)
    {
        text::Overlay& o = d.overlay;
        const float cap = std::max(8.5f, 7.5f * unit);
        if (!d.atlas || std::fabs(d.atlas->CapPx() - cap) > 0.01f)
            d.atlas = std::make_unique<text::Atlas>(text::FallbackFace(), cap);
        text::Atlas& atlas = *d.atlas;
        if (!atlas.Ok())
            return {};
        const float pad = std::round(1.1f * cap);
        const float gap = 1.8f * cap;
        const float tall = std::round(1.85f * cap);
        const float room = std::min(static_cast<float>(card.widest) * unit, static_cast<float>(o.width) - 2 * pad);
        float values = 0;
        for (const Line& line : card.lines)
            values = std::max(values, line.value.empty() ? 0.0f : gap + Width(atlas, line.value));
        std::vector<std::pair<const Line*, std::vector<std::string>>> rows;
        float wide = 0;
        int count = 0;
        int rules = 0;
        for (const Line& line : card.lines) {
            rows.emplace_back(&line, Broken(atlas, line.text, room - (line.value.empty() ? 0.0f : values)));
            for (const std::string& part : rows.back().second)
                wide = std::max(wide, Width(atlas, part) + (line.value.empty() ? 0.0f : values));
            count += static_cast<int>(rows.back().second.size());
            rules += line.rule ? 1 : 0;
        }
        const float ruleTall = std::round(0.7f * cap);
        const int cardW = static_cast<int>(std::ceil(wide + 2 * pad));
        const int cardH = static_cast<int>(std::ceil(static_cast<float>(count) * tall + static_cast<float>(rules) * ruleTall + 1.3f * pad));
        const int edge = std::max(1, static_cast<int>(std::lround(unit)));
        const int away = static_cast<int>(std::lround(4 * unit));
        RECT r = Beside(about, cardW, cardH, o.width, o.height, away);
        if (card.inside) {
            r.left = std::max<LONG>(0, (about.left + about.right - cardW) / 2);
            r.top = about.top + away;
            r.right = r.left + cardW;
            r.bottom = r.top + cardH;
        }
        Fill(o, { r.left - edge, r.top - edge, r.right + edge, r.bottom + edge }, Premultiplied(0x000000, 0xB0));
        Fill(o, r, 0xFF000000u | 0x8A744Au);
        Fill(o, { r.left + edge, r.top + edge, r.right - edge, r.bottom - edge }, 0xFF000000u | 0x17130Eu);
        float y = static_cast<float>(r.top) + 0.65f * pad;
        const float x = static_cast<float>(r.left) + pad;
        for (const auto& [line, parts] : rows) {
            if (line->rule) {
                const LONG at = static_cast<LONG>(y + ruleTall / 2);
                Fill(o, { static_cast<LONG>(x), at, static_cast<LONG>(static_cast<float>(r.right) - pad), at + std::max(1, edge / 2) }, Premultiplied(0x8A744A, 0xA0));
                y += ruleTall;
            }
            for (size_t i = 0; i < parts.size(); i++) {
                const float base = y + (tall + cap) / 2;
                Write(o, atlas, parts[i], x, base, line->color);
                if (i == 0 && !line->value.empty())
                    Write(o, atlas, line->value, static_cast<float>(r.right) - pad - Width(atlas, line->value), base, line->valueColor);
                y += tall;
            }
        }
        return { r.left - edge, r.top - edge, r.right + edge, r.bottom + edge };
    }

    // The cards with over on top, as one picture.
    const text::Overlay* Merge(Drawn& d, const text::Overlay& over)
    {
        text::Overlay& m = d.merged;
        if (m.width != d.overlay.width || m.height != d.overlay.height || d.overVersion != over.version || d.cardsVersion != d.overlay.version) {
            m = d.overlay;
            for (size_t i = 0; i < m.pixels.size(); i++) {
                if (over.pixels[i] != 0)
                    m.pixels[i] = text::Over(over.pixels[i], m.pixels[i]);
            }
            static uint64_t version = 1ull << 49;
            m.version = version += 2; // all of it is new
            m.dirty = { 0, 0, m.width, m.height };
            m.empty = false;
            d.overVersion = over.version;
            d.cardsVersion = d.overlay.version;
        }
        return &m;
    }

}

void Show(Place place, const Card& card)
{
    if (replay::Active())
        return;
    Wanted& w = W();
    const std::lock_guard<std::mutex> lock(w.mutex);
    Shown& s = w.cards[static_cast<size_t>(place)];
    s.last = Clock::now();
    if (s.on && Same(s.card, card))
        return;
    s.card = card;
    s.on = !card.lines.empty();
    s.change = ++w.changes;
    present::MarkPrimaryDirty();
}

void Hide(Place place)
{
    Wanted& w = W();
    const std::lock_guard<std::mutex> lock(w.mutex);
    Shown& s = w.cards[static_cast<size_t>(place)];
    if (!s.on)
        return;
    s.on = false;
    s.change = ++w.changes;
    present::MarkPrimaryDirty();
}

bool Any()
{
    Wanted& w = W();
    const std::lock_guard<std::mutex> lock(w.mutex);
    return std::any_of(w.cards.begin(), w.cards.end(), [](const Shown& s) { return s.on; });
}

bool On(Place place)
{
    Wanted& w = W();
    const std::lock_guard<std::mutex> lock(w.mutex);
    return w.cards[static_cast<size_t>(place)].on;
}

void Expire()
{
    Wanted& w = W();
    const std::lock_guard<std::mutex> lock(w.mutex);
    for (Shown& s : w.cards) {
        if (s.on && Clock::now() - s.last > kStays) {
            s.on = false;
            s.change = ++w.changes;
            present::MarkPrimaryDirty();
        }
    }
}

RECT Where(Place place)
{
    Wanted& w = W();
    const std::lock_guard<std::mutex> lock(w.mutex);
    const Shown& s = w.cards[static_cast<size_t>(place)];
    return s.on ? s.where : RECT {};
}

const text::Overlay* Compose(const std::vector<text::Placement>& placements, int width, int height, const text::Overlay* over)
{
    if (width <= 0 || height <= 0 || classic_look::Shown())
        return over;
    Wanted& w = W();
    std::array<Shown, kPlaces> cards;
    {
        const std::lock_guard<std::mutex> lock(w.mutex);
        cards = w.cards;
    }
    Drawn& d = D();
    std::array<uint64_t, kPlaces> change {};
    std::array<RECT, kPlaces> about {};
    std::array<float, kPlaces> unit {};
    bool any = false;
    for (size_t i = 0; i < kPlaces; i++) {
        const int at = cards[i].on ? text::PlacementFor(placements, cards[i].card.about) : -1;
        if (at < 0)
            continue;
        const text::Placement& p = placements[static_cast<size_t>(at)];
        const RECT& r = cards[i].card.about;
        change[i] = cards[i].change;
        unit[i] = p.sx;
        const auto ui = std::find_if(placements.begin(), placements.end(), [](const text::Placement& q) { return q.ui; });
        if (cards[i].card.inside && ui != placements.end())
            unit[i] = ui->sx;
        const auto px = [&](LONG x) { return static_cast<LONG>(std::lround(p.x + static_cast<float>(x - p.frame.left) * p.sx)); };
        const auto py = [&](LONG y) { return static_cast<LONG>(std::lround(p.y + static_cast<float>(y - p.frame.top) * p.sy)); };
        about[i] = { px(r.left), py(r.top), px(r.right), py(r.bottom) };
        any = true;
    }
    if (!any)
        return over;
    text::Overlay& o = d.overlay;
    const bool sized = o.width == width && o.height == height;
    if (!sized || change != d.change || unit != d.unit || !std::equal(about.begin(), about.end(), d.about.begin(), [](const RECT& a, const RECT& b) { return Same(a, b); })) {
        const RECT before = d.rect;
        if (!sized) {
            o.width = width;
            o.height = height;
            o.pixels.assign(static_cast<size_t>(width) * static_cast<size_t>(height), 0u);
        } else {
            for (LONG y = std::max<LONG>(before.top, 0); y < std::min<LONG>(before.bottom, height); y++) {
                const auto row = o.pixels.begin() + static_cast<ptrdiff_t>(y) * width;
                std::fill(row + std::clamp<LONG>(before.left, 0, width), row + std::clamp<LONG>(before.right, 0, width), 0u);
            }
        }
        d.rect = {};
        for (size_t i = 0; i < kPlaces; i++) {
            const RECT where = change[i] != 0 ? DrawCard(d, cards[i].card, about[i], unit[i]) : RECT {};
            d.rect = Join(d.rect, where);
            const std::lock_guard<std::mutex> lock(w.mutex);
            w.cards[i].where = where;
        }
        const RECT both = sized ? Join(before, d.rect) : RECT { 0, 0, width, height };
        o.dirty = { std::clamp<LONG>(both.left, 0, width), std::clamp<LONG>(both.top, 0, height), std::clamp<LONG>(both.right, 0, width), std::clamp<LONG>(both.bottom, 0, height) };
        o.version = o.version == 0 ? 1ull << 48 : o.version + 1; // far from the other overlays'
        o.empty = Empty(d.rect);
        d.change = change;
        d.about = about;
        d.unit = unit;
    }
    if (over != nullptr && !over->empty && over->width == width && over->height == height)
        return Merge(d, *over);
    return &o;
}

RECT Beside(const RECT& about, int cardW, int cardH, int width, int height, int gap)
{
    const LONG middle = (about.left + about.right - cardW) / 2;
    const LONG x = std::clamp<LONG>(middle, gap, std::max(gap, width - gap - cardW));
    const LONG y = std::clamp<LONG>(about.top, gap, std::max(gap, height - gap - cardH));
    POINT at = { x, std::max<LONG>(gap, about.top - gap - cardH) };
    if (about.top - gap - cardH >= gap)
        ;
    else if (about.left - gap - cardW >= gap)
        at = { about.left - gap - cardW, y };
    else if (about.right + gap + cardW + gap <= width)
        at = { about.right + gap, y };
    else if (about.bottom + gap + cardH + gap <= height)
        at = { x, about.bottom + gap };
    return { at.x, at.y, at.x + cardW, at.y + cardH };
}

}
