#define NOMINMAX
#include "platform/bug_report_panel.h"

#include "platform/text_fonts.h"

#include <algorithm>
#include <cmath>

namespace platform::bug_report {

namespace {

    constexpr int kBody = 0; // Crimson Pro, the game's running text
    constexpr int kCarved = 1; // Marcellus, its headings and buttons

    constexpr uint32_t kText = 0xE9E2D0;
    constexpr uint32_t kSoft = 0xB9B09C;
    constexpr uint32_t kGold = 0xE6C77C;
    constexpr uint32_t kBronze = 0x8E7546;
    constexpr uint32_t kDark = 0x0A0908;

    bool Tail(char c) { return (static_cast<unsigned char>(c) & 0xC0) == 0x80; }

    uint32_t Hash(int x, int y)
    {
        uint32_t h = static_cast<uint32_t>(x) * 374761393u + static_cast<uint32_t>(y) * 668265263u;
        h = (h ^ (h >> 13)) * 1274126177u;
        return h ^ (h >> 16);
    }

    // Smooth noise, 0 to 1, with a grain of `size`.
    float Noise(float x, float y, float size)
    {
        const float fx = x / size;
        const float fy = y / size;
        const int ix = static_cast<int>(std::floor(fx));
        const int iy = static_cast<int>(std::floor(fy));
        const auto at = [&](int dx, int dy) { return static_cast<float>(Hash(ix + dx, iy + dy) & 0xFFFF) / 65535.0f; };
        const auto ease = [](float t) { return t * t * (3.0f - 2.0f * t); };
        const float tx = ease(fx - static_cast<float>(ix));
        const float ty = ease(fy - static_cast<float>(iy));
        const float top = at(0, 0) + (at(1, 0) - at(0, 0)) * tx;
        const float bottom = at(0, 1) + (at(1, 1) - at(0, 1)) * tx;
        return top + (bottom - top) * ty;
    }

    uint32_t Premultiplied(uint32_t rgb, float alpha)
    {
        const uint32_t a = static_cast<uint32_t>(std::lround(std::clamp(alpha, 0.0f, 1.0f) * 255.0f));
        const auto part = [&](int shift) { return ((rgb >> shift) & 0xFF) * a / 255; };
        return (a << 24) | (part(16) << 16) | (part(8) << 8) | part(0);
    }

}

uint16_t Next(const std::string& text, size_t* at)
{
    const unsigned char c = static_cast<unsigned char>(text[(*at)++]);
    if (c < 0x80)
        return c;
    uint32_t code = c >= 0xF0 ? c & 0x07u : c >= 0xE0 ? c & 0x0Fu
                                                      : c & 0x1Fu;
    while (*at < text.size() && Tail(text[*at]))
        code = (code << 6) | (static_cast<unsigned char>(text[(*at)++]) & 0x3Fu);
    return code > 0xFFFF ? uint16_t { '?' } : static_cast<uint16_t>(code);
}

void TextBox::Insert(const std::string& utf8)
{
    std::string add;
    for (const char c : utf8) {
        // Line ends stay; other control characters do not.
        if (c == '\n' || c == '\t' || static_cast<unsigned char>(c) >= ' ')
            add += c == '\t' ? ' ' : c;
    }
    if (add.size() > kMost - std::min(kMost, m_text.size())) {
        add.resize(kMost - std::min(kMost, m_text.size()));
        // Not half a letter.
        while (!add.empty() && Tail(add.back()))
            add.pop_back();
        if (!add.empty() && static_cast<unsigned char>(add.back()) >= 0xC0)
            add.pop_back();
    }
    m_text.insert(m_caret, add);
    m_caret += add.size();
}

void TextBox::Left()
{
    while (m_caret > 0 && Tail(m_text[--m_caret])) { }
}

void TextBox::Right()
{
    if (m_caret < m_text.size())
        m_caret++;
    while (m_caret < m_text.size() && Tail(m_text[m_caret]))
        m_caret++;
}

void TextBox::Backspace()
{
    const size_t end = m_caret;
    Left();
    m_text.erase(m_caret, end - m_caret);
}

void TextBox::Delete()
{
    const size_t begin = m_caret;
    Right();
    m_text.erase(begin, m_caret - begin);
    m_caret = begin;
}

void TextBox::MoveTo(size_t caret)
{
    m_caret = std::min(caret, m_text.size());
    while (m_caret > 0 && m_caret < m_text.size() && Tail(m_text[m_caret]))
        m_caret--;
}

void TextBox::Clear()
{
    m_text.clear();
    m_caret = 0;
}

float Panel::Advance(uint16_t code, const Style& style)
{
    text::Atlas* atlas = m_atlases.Get(style.face, style.cap);
    if (atlas && !atlas->Has(code) && atlas->Has(text::Substitute(code)))
        code = text::Substitute(code);
    if (atlas && !atlas->Has(code))
        atlas = m_atlases.Get(text::FallbackFace(), style.cap);
    if (!atlas)
        return style.cap;
    return atlas->Advance(atlas->Has(code) ? code : uint16_t { '?' });
}

float Panel::Width(const std::string& text, const Style& style)
{
    float width = 0;
    for (size_t at = 0; at < text.size();)
        width += Advance(Next(text, &at), style);
    return width;
}

std::vector<Panel::Line> Panel::Wrap(const std::string& text, const Style& style, float width)
{
    std::vector<Line> lines;
    size_t begin = 0;
    size_t space = std::string::npos; // the last place to break,
    size_t next = 0; // and where the line after it starts
    float used = 0;
    for (size_t at = 0; at < text.size();) {
        const size_t here = at;
        const uint16_t code = Next(text, &at);
        if (code == '\n') {
            lines.push_back({ begin, here });
            begin = at;
            space = std::string::npos;
            used = 0;
            continue;
        }
        used += Advance(code, style);
        if (code == ' ') {
            space = here;
            next = at;
        } else if (used > width && here > begin) {
            // Inside a word longer than the line when there is no space.
            const bool found = space != std::string::npos;
            lines.push_back({ begin, found ? space : here });
            begin = found ? next : here;
            space = std::string::npos;
            used = Width(text.substr(begin, at - begin), style);
        }
        // A path breaks behind its slashes.
        if (code == '/' || code == '\\') {
            space = at;
            next = at;
        }
    }
    lines.push_back({ begin, text.size() });
    return lines;
}

void Panel::Fill(const Box& box, uint32_t rgb, float alpha)
{
    const int x0 = std::clamp(static_cast<int>(std::lround(box.x)), 0, m_overlay.width);
    const int x1 = std::clamp(static_cast<int>(std::lround(box.x + box.w)), 0, m_overlay.width);
    const int y0 = std::clamp(static_cast<int>(std::lround(box.y)), 0, m_overlay.height);
    const int y1 = std::clamp(static_cast<int>(std::lround(box.y + box.h)), 0, m_overlay.height);
    const uint32_t src = Premultiplied(rgb, alpha);
    for (int y = y0; y < y1; y++) {
        uint32_t* const row = m_overlay.pixels.data() + static_cast<size_t>(y) * static_cast<size_t>(m_overlay.width);
        for (int x = x0; x < x1; x++)
            row[x] = text::Over(src, row[x]);
    }
}

// Slate: broad clouds, a finer grain and a few pale flecks, lit from above.
void Panel::Stone(const Box& box, float light)
{
    const int x0 = std::clamp(static_cast<int>(std::lround(box.x)), 0, m_overlay.width);
    const int x1 = std::clamp(static_cast<int>(std::lround(box.x + box.w)), 0, m_overlay.width);
    const int y0 = std::clamp(static_cast<int>(std::lround(box.y)), 0, m_overlay.height);
    const int y1 = std::clamp(static_cast<int>(std::lround(box.y + box.h)), 0, m_overlay.height);
    for (int y = y0; y < y1; y++) {
        uint32_t* const row = m_overlay.pixels.data() + static_cast<size_t>(y) * static_cast<size_t>(m_overlay.width);
        const float v = static_cast<float>(y) / m_unit;
        const float down = (static_cast<float>(y) - box.y) / std::max(box.h, 1.0f);
        for (int x = x0; x < x1; x++) {
            const float u = static_cast<float>(x) / m_unit;
            float n = Noise(u, v, 46) * 0.5f + Noise(u + 31, v * 1.6f + 7, 13) * 0.3f + Noise(u, v, 3.1f) * 0.2f;
            const float grain = static_cast<float>(Hash(x, y) & 0xFF) / 255.0f - 0.5f;
            n = (n - 0.5f) * 30.0f + grain * 5.0f + (0.5f - down) * 8.0f;
            const auto channel = [&](float base) { return static_cast<uint32_t>(std::clamp((base + n) * light, 0.0f, 255.0f)); };
            row[x] = 0xFF000000u | (channel(44) << 16) | (channel(43) << 8) | channel(43);
        }
    }
}

void Panel::Edge(const Box& box, float thick, uint32_t topLeft, uint32_t bottomRight, float alpha)
{
    Fill({ box.x, box.y, box.w, thick }, topLeft, alpha);
    Fill({ box.x, box.y + thick, thick, box.h - 2 * thick }, topLeft, alpha);
    Fill({ box.x, box.y + box.h - thick, box.w, thick }, bottomRight, alpha);
    Fill({ box.x + box.w - thick, box.y + thick, thick, box.h - 2 * thick }, bottomRight, alpha);
}

void Panel::Write(const std::string& text, float x, float baseline, const Style& style, const Box& clip)
{
    const int left = std::max(0, static_cast<int>(clip.x));
    const int right = std::min(m_overlay.width, static_cast<int>(clip.x + clip.w));
    const int top = std::max(0, static_cast<int>(clip.y));
    const int bottom = std::min(m_overlay.height, static_cast<int>(clip.y + clip.h));
    for (size_t at = 0; at < text.size();) {
        uint16_t code = Next(text, &at);
        const float advance = Advance(code, style);
        text::Atlas* atlas = m_atlases.Get(style.face, style.cap);
        if (atlas && !atlas->Has(code) && atlas->Has(text::Substitute(code)))
            code = text::Substitute(code);
        if (atlas && !atlas->Has(code))
            atlas = m_atlases.Get(text::FallbackFace(), style.cap);
        if (!atlas)
            return;
        const text::GlyphBitmap& glyph = atlas->Glyph(atlas->Has(code) ? code : uint16_t { '?' }, 1.0f);
        const int ox = static_cast<int>(std::lround(x)) + glyph.x0;
        const int oy = static_cast<int>(std::lround(baseline)) + glyph.y0;
        for (int gy = std::max(0, top - oy); gy < glyph.h && oy + gy < bottom; gy++) {
            uint32_t* const row = m_overlay.pixels.data() + static_cast<size_t>(oy + gy) * static_cast<size_t>(m_overlay.width);
            for (int gx = std::max(0, left - ox); gx < glyph.w && ox + gx < right; gx++) {
                const size_t i = static_cast<size_t>(gy) * static_cast<size_t>(glyph.w) + static_cast<size_t>(gx);
                uint32_t& pixel = row[ox + gx];
                if (glyph.outline[i] > 0)
                    pixel = text::Over(Premultiplied(kDark, 0.7f * static_cast<float>(glyph.outline[i]) / 255.0f), pixel);
                if (glyph.coverage[i] > 0)
                    pixel = text::Over(Premultiplied(style.color, static_cast<float>(glyph.coverage[i]) / 255.0f), pixel);
            }
        }
        x += advance;
    }
}

const text::Overlay& Panel::Compose(const View& view, const TextBox& box, int width, int height)
{
    text::Overlay& o = m_overlay;
    const bool resized = o.width != width || o.height != height;
    // 1 at 800x600: the panel takes three quarters of that, and as much of
    // any other window.
    const float unit = std::max(0.5f, std::min(static_cast<float>(width) / 800.0f, static_cast<float>(height) / 600.0f));
    m_unit = unit;
    const float inner = 552 * unit;
    const Style title { kCarved, 15 * unit, kGold };
    const Style body { kBody, 9 * unit, kText };
    const Style soft { kBody, 9 * unit, kSoft };
    const Style button { kCarved, 9.5f * unit, kText };
    const float line = 18 * unit;
    m_lineHeight = line;

    // The height first, from what is in it.
    std::vector<std::vector<Line>> paragraphs;
    float tall = (26 + 15 + 22) * unit;
    if (view.field)
        tall += 20 * unit + 7 * line + 12 * unit + 16 * unit;
    for (const std::string& text : view.lines) {
        paragraphs.push_back(Wrap(text, view.field ? soft : body, inner));
        tall += static_cast<float>(paragraphs.back().size()) * line + 8 * unit;
    }
    tall += view.buttons.empty() ? 14 * unit : (6 + 30 + 26) * unit;
    const float wide = inner + 48 * unit;
    Box panel;
    panel.w = std::round(wide);
    panel.h = std::round(tall);
    panel.x = std::round((static_cast<float>(width) - panel.w) / 2);
    panel.y = std::round(std::max(0.0f, (static_cast<float>(height) - panel.h) * 0.45f));

    const bool newStone = resized || m_stoneWidth != width || m_stoneHeight != height || panel.w != m_panel.w || panel.h != m_panel.h;
    if (resized) {
        o.width = width;
        o.height = height;
    }
    const size_t pitch = static_cast<size_t>(width);
    const int px0 = std::max(0, static_cast<int>(panel.x));
    const int px1 = std::min(width, static_cast<int>(panel.x + panel.w));
    const int py0 = std::max(0, static_cast<int>(panel.y));
    const int py1 = std::min(height, static_cast<int>(panel.y + panel.h));
    const size_t across = static_cast<size_t>(std::max(0, px1 - px0));
    if (newStone) {
        o.pixels.assign(pitch * static_cast<size_t>(height), Premultiplied(0, 0.55f));
        m_panel = panel;
        m_stoneWidth = width;
        m_stoneHeight = height;
        // A shadow round it, the slate, and a rim of worn bronze.
        for (int i = 6; i > 0; i--) {
            const float grow = static_cast<float>(i) * 2 * unit;
            Fill({ panel.x - grow, panel.y - grow, panel.w + 2 * grow, panel.h + 2 * grow }, 0, 0.09f);
        }
        Stone(panel, 1.0f);
        const float t = std::max(1.0f, std::round(unit));
        Edge(panel, t, kDark, kDark, 1.0f);
        const auto in = [&](float by) { return Box { panel.x + by, panel.y + by, panel.w - 2 * by, panel.h - 2 * by }; };
        Edge(in(t), 2 * t, 0xB79A62, 0x5A4828, 1.0f);
        Edge(in(3 * t), t, 0x5A4828, 0x9C8250, 1.0f);
        Edge(in(4 * t), t, kDark, kDark, 0.9f);
        Edge(in(5 * t), t, 0x000000, 0x8A8680, 0.35f);
        m_stone.assign(across * static_cast<size_t>(std::max(0, py1 - py0)), 0u);
        for (int y = py0; y < py1; y++) {
            const auto from = o.pixels.begin() + static_cast<ptrdiff_t>(static_cast<size_t>(y) * pitch) + px0;
            std::copy(from, from + static_cast<ptrdiff_t>(across), m_stone.begin() + static_cast<ptrdiff_t>(static_cast<size_t>(y - py0) * across));
        }
    } else {
        for (int y = py0; y < py1; y++) {
            const auto from = m_stone.begin() + static_cast<ptrdiff_t>(static_cast<size_t>(y - py0) * across);
            std::copy(from, from + static_cast<ptrdiff_t>(across), o.pixels.begin() + static_cast<ptrdiff_t>(static_cast<size_t>(y) * pitch) + px0);
        }
    }

    const float x = panel.x + 24 * unit;
    float y = panel.y + (26 + 15) * unit;
    Write(view.title, panel.x + (panel.w - Width(view.title, title)) / 2, y, title, panel);
    y += 11 * unit;
    const float hair = std::max(1.0f, std::round(unit));
    Fill({ x, y, inner, hair }, kBronze, 0.8f);
    Fill({ x, y + hair, inner, hair }, kDark, 0.8f);
    y += 11 * unit;

    m_field = Box();
    m_fieldLines.clear();
    if (view.field) {
        y += 11 * unit;
        Write(view.question, x, y, body, panel);
        const Style small { kBody, 7.5f * unit, kSoft };
        Write(view.hint, x + inner - Width(view.hint, small), y, small, panel);
        y += 9 * unit;
        m_field = { x, y, inner, 7 * line + 12 * unit };
        m_fieldStyle = body;
        Fill(m_field, 0x050505, 0.62f);
        Edge(m_field, hair, 0x000000, 0x77736B, 0.8f);
        if (view.focus < 0)
            Edge({ x - hair, y - hair, m_field.w + 2 * hair, m_field.h + 2 * hair }, hair, kGold, kGold, 0.75f);
        const float pad = 8 * unit;
        m_fieldLines = Wrap(box.Text(), body, inner - 2 * pad);
        const size_t current = LineOf(box.Caret());
        if (current < m_firstLine)
            m_firstLine = current;
        if (current >= m_firstLine + 7)
            m_firstLine = current - 6;
        if (m_fieldLines.size() <= 7)
            m_firstLine = 0;
        for (size_t i = m_firstLine; i < m_fieldLines.size() && i < m_firstLine + 7; i++) {
            const Line& l = m_fieldLines[i];
            const float base = y + 6 * unit + static_cast<float>(i - m_firstLine) * line + 13 * unit;
            Write(box.Text().substr(l.begin, l.end - l.begin), x + pad, base, body, m_field);
            if (i == current && view.caret && view.focus < 0) {
                const float at = Width(box.Text().substr(l.begin, std::min(box.Caret(), l.end) - l.begin), body);
                Fill({ x + pad + at, base - 11.5f * unit, std::max(1.0f, std::round(1.3f * unit)), 14 * unit }, kGold, 1.0f);
            }
        }
        // More above or below: a bar at the right.
        if (m_fieldLines.size() > 7) {
            const float all = static_cast<float>(m_fieldLines.size());
            const float track = m_field.h - 4 * unit;
            Fill({ x + inner - 5 * unit, y + 2 * unit + track * static_cast<float>(m_firstLine) / all, 3 * unit, track * 7 / all }, kBronze, 0.9f);
        }
        y += m_field.h + 16 * unit;
    }

    for (size_t i = 0; i < paragraphs.size(); i++) {
        for (const Line& l : paragraphs[i]) {
            Write(view.lines[i].substr(l.begin, l.end - l.begin), x, y + 13 * unit, view.field ? soft : body, panel);
            y += line;
        }
        y += 8 * unit;
    }

    m_buttons.clear();
    if (!view.buttons.empty()) {
        y += 6 * unit;
        const float gap = 14 * unit;
        const float n = static_cast<float>(view.buttons.size());
        const float each = std::min(172 * unit, (inner - gap * (n - 1)) / n);
        float left = panel.x + (panel.w - each * n - gap * (n - 1)) / 2;
        for (size_t i = 0; i < view.buttons.size(); i++) {
            const Box b { std::round(left), std::round(y), std::round(each), std::round(30 * unit) };
            m_buttons.push_back(b);
            const bool on = static_cast<int>(i) == view.focus;
            Stone(b, static_cast<int>(i) == view.hover ? 1.9f : on ? 1.6f
                                                                   : 1.35f);
            Edge(b, hair, kDark, kDark, 1.0f);
            Edge({ b.x + hair, b.y + hair, b.w - 2 * hair, b.h - 2 * hair }, hair, 0x9A958B, 0x24211D, 0.8f);
            if (on)
                Edge({ b.x - hair, b.y - hair, b.w + 2 * hair, b.h + 2 * hair }, 2 * hair, kGold, 0xB8944C, 1.0f);
            const Style style { button.face, button.cap, on ? kGold : kText };
            Write(view.buttons[i], b.x + (b.w - Width(view.buttons[i], style)) / 2, b.y + b.h / 2 + style.cap / 2, style, b);
            left += each + gap;
        }
    }

    // Far from the controller overlay's versions, whose texture it shares.
    o.version = o.version == 0 ? (1ull << 44) : o.version + 1;
    o.dirty = newStone ? RECT { 0, 0, width, height } : RECT { px0, py0, px1, py1 };
    o.empty = false;
    m_atlases.Trim(++m_frame);
    return o;
}

int Panel::At(float x, float y) const
{
    const auto in = [&](const Box& b) { return x >= b.x && x < b.x + b.w && y >= b.y && y < b.y + b.h; };
    for (size_t i = 0; i < m_buttons.size(); i++) {
        if (in(m_buttons[i]))
            return static_cast<int>(i);
    }
    return in(m_field) ? kField : kNothing;
}

size_t Panel::LineOf(size_t caret) const
{
    for (size_t i = m_fieldLines.size(); i > 0; i--) {
        if (caret >= m_fieldLines[i - 1].begin)
            return i - 1;
    }
    return 0;
}

size_t Panel::CaretAt(float x, float y, const TextBox& box) const
{
    if (m_fieldLines.empty() || m_lineHeight <= 0)
        return box.Caret();
    const float down = (y - m_field.y - 6 * m_unit) / m_lineHeight;
    const size_t row = std::min(m_fieldLines.size() - 1, m_firstLine + static_cast<size_t>(std::max(0.0f, down)));
    const Line& l = m_fieldLines[row];
    float left = m_field.x + 8 * m_unit;
    // Measuring only fills the glyph cache.
    Panel& self = const_cast<Panel&>(*this);
    for (size_t at = l.begin; at < l.end;) {
        const size_t here = at;
        const float wide = self.Advance(Next(box.Text(), &at), m_fieldStyle);
        if (x < left + wide / 2)
            return here;
        left += wide;
    }
    return l.end;
}

size_t Panel::CaretByLines(int lines, const TextBox& box) const
{
    if (m_fieldLines.empty())
        return box.Caret();
    const size_t from = LineOf(box.Caret());
    const int to = static_cast<int>(from) + lines;
    if (to < 0)
        return 0;
    if (to >= static_cast<int>(m_fieldLines.size()))
        return box.Text().size();
    Panel& self = const_cast<Panel&>(*this);
    const float wide = self.Width(box.Text().substr(m_fieldLines[from].begin, box.Caret() - m_fieldLines[from].begin), m_fieldStyle);
    const float down = (static_cast<float>(to) - static_cast<float>(m_firstLine) + 0.5f) * m_lineHeight;
    if (down < 0) {
        // Above what is shown: the line's start, near enough.
        return m_fieldLines[static_cast<size_t>(to)].begin;
    }
    return CaretAt(m_field.x + 8 * m_unit + wide, m_field.y + 6 * m_unit + down, box);
}

size_t Panel::LineStart(const TextBox& box) const
{
    return m_fieldLines.empty() ? 0 : m_fieldLines[LineOf(box.Caret())].begin;
}

size_t Panel::LineEnd(const TextBox& box) const
{
    return m_fieldLines.empty() ? box.Text().size() : m_fieldLines[LineOf(box.Caret())].end;
}

}
