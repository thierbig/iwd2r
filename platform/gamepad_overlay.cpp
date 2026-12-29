#define NOMINMAX
#include "platform/gamepad_overlay.h"

#include "platform/gamepad.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace platform::gamepad_overlay {

namespace {

    using platform::gamepad::OverlayView;
    using platform::gamepad::Wheel;

    constexpr float kPi = 3.14159265358979323846f;
    constexpr uint64_t kFnvOffset = 14695981039346656037ull;
    constexpr uint64_t kFnvPrime = 1099511628211ull;

    const uint32_t kGold = 0xFFC94D;
    const uint32_t kCyan = 0x8FE7FF;
    const uint32_t kWhite = 0xFFFFFF;
    const uint32_t kDark = 0x080C14;
    const uint32_t kInk = 0x10141C;
    const uint32_t kRim = 0xC8D6E8;

    struct State {
        text::Overlay overlay;
        uint64_t signature = 0;
    };

    State& S()
    {
        static State state;
        return state;
    }

    uint64_t Mix(uint64_t hash, const void* data, size_t size)
    {
        const unsigned char* bytes = static_cast<const unsigned char*>(data);
        for (size_t i = 0; i < size; i++) {
            hash ^= bytes[i];
            hash *= kFnvPrime;
        }
        return hash;
    }

    template <typename T>
    uint64_t MixValue(uint64_t hash, const T& value)
    {
        return Mix(hash, &value, sizeof(value));
    }

    // 5x7 uppercase glyphs, one byte per row (bit 4 is the left column).
    const uint8_t* Glyph(char c)
    {
        static const uint8_t kLetters[26][7] = {
            { 0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11 }, // A
            { 0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E }, // B
            { 0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E }, // C
            { 0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E }, // D
            { 0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F }, // E
            { 0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10 }, // F
            { 0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F }, // G
            { 0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11 }, // H
            { 0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E }, // I
            { 0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C }, // J
            { 0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11 }, // K
            { 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F }, // L
            { 0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11 }, // M
            { 0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11 }, // N
            { 0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E }, // O
            { 0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10 }, // P
            { 0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D }, // Q
            { 0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11 }, // R
            { 0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E }, // S
            { 0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04 }, // T
            { 0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E }, // U
            { 0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04 }, // V
            { 0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A }, // W
            { 0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11 }, // X
            { 0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04 }, // Y
            { 0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F }, // Z
        };
        static const uint8_t kDigits[10][7] = {
            { 0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E }, // 0
            { 0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E }, // 1
            { 0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F }, // 2
            { 0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E }, // 3
            { 0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02 }, // 4
            { 0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E }, // 5
            { 0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E }, // 6
            { 0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08 }, // 7
            { 0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E }, // 8
            { 0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C }, // 9
        };
        static const uint8_t kSpace[7] = {};
        static const uint8_t kDash[7] = { 0, 0, 0, 0x1F, 0, 0, 0 };
        static const uint8_t kDot[7] = { 0, 0, 0, 0, 0, 0x06, 0x06 };
        if (c >= 'a' && c <= 'z')
            c = static_cast<char>(c - 'a' + 'A');
        if (c >= 'A' && c <= 'Z')
            return kLetters[c - 'A'];
        if (c >= '0' && c <= '9')
            return kDigits[c - '0'];
        if (c == '-')
            return kDash;
        if (c == '.')
            return kDot;
        return kSpace;
    }

    struct Canvas {
        std::vector<uint32_t>& pixels;
        int width;
        int height;

        void Blend(int x, int y, uint32_t rgb, float alpha)
        {
            if (x < 0 || y < 0 || x >= width || y >= height || alpha <= 0.0f)
                return;
            if (alpha > 1.0f)
                alpha = 1.0f;
            const uint32_t a = static_cast<uint32_t>(std::lround(alpha * 255.0f));
            if (a == 0)
                return;
            const uint32_t r = ((rgb >> 16) & 0xFF) * a / 255;
            const uint32_t g = ((rgb >> 8) & 0xFF) * a / 255;
            const uint32_t b = (rgb & 0xFF) * a / 255;
            const uint32_t src = (a << 24) | (r << 16) | (g << 8) | b;
            uint32_t& dst = pixels[static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x)];
            dst = text::Over(src, dst);
        }

        void Disc(float cx, float cy, float radius, uint32_t rgb, float alpha)
        {
            const int x0 = std::max(0, static_cast<int>(std::floor(cx - radius - 1.0f)));
            const int x1 = std::min(width, static_cast<int>(std::ceil(cx + radius + 1.0f)));
            const int y0 = std::max(0, static_cast<int>(std::floor(cy - radius - 1.0f)));
            const int y1 = std::min(height, static_cast<int>(std::ceil(cy + radius + 1.0f)));
            for (int y = y0; y < y1; y++) {
                for (int x = x0; x < x1; x++) {
                    const float d = std::sqrt((x + 0.5f - cx) * (x + 0.5f - cx) + (y + 0.5f - cy) * (y + 0.5f - cy));
                    const float cover = std::clamp(radius - d + 0.5f, 0.0f, 1.0f);
                    if (cover > 0.0f)
                        Blend(x, y, rgb, alpha * cover);
                }
            }
        }

        void Ring(float cx, float cy, float radius, float thickness, uint32_t rgb, float alpha)
        {
            const float outer = radius + thickness * 0.5f + 1.0f;
            const int x0 = std::max(0, static_cast<int>(std::floor(cx - outer)));
            const int x1 = std::min(width, static_cast<int>(std::ceil(cx + outer)));
            const int y0 = std::max(0, static_cast<int>(std::floor(cy - outer)));
            const int y1 = std::min(height, static_cast<int>(std::ceil(cy + outer)));
            const float half = thickness * 0.5f;
            for (int y = y0; y < y1; y++) {
                for (int x = x0; x < x1; x++) {
                    const float d = std::sqrt((x + 0.5f - cx) * (x + 0.5f - cx) + (y + 0.5f - cy) * (y + 0.5f - cy));
                    const float cover = std::clamp(half - std::fabs(d - radius) + 0.5f, 0.0f, 1.0f);
                    if (cover > 0.0f)
                        Blend(x, y, rgb, alpha * cover);
                }
            }
        }

        void Rect(float x, float y, float w, float h, uint32_t rgb, float alpha)
        {
            const int x0 = std::max(0, static_cast<int>(std::floor(x)));
            const int x1 = std::min(width, static_cast<int>(std::ceil(x + w)));
            const int y0 = std::max(0, static_cast<int>(std::floor(y)));
            const int y1 = std::min(height, static_cast<int>(std::ceil(y + h)));
            for (int py = y0; py < y1; py++)
                for (int px = x0; px < x1; px++)
                    Blend(px, py, rgb, alpha);
        }

        void RectOutline(float x, float y, float w, float h, float thickness, uint32_t rgb, float alpha)
        {
            if (w <= 0.0f || h <= 0.0f)
                return;
            Rect(x, y, w, thickness, rgb, alpha);
            Rect(x, y + h - thickness, w, thickness, rgb, alpha);
            Rect(x, y, thickness, h, rgb, alpha);
            Rect(x + w - thickness, y, thickness, h, rgb, alpha);
        }

        static float TextWidth(const char* text, float scale)
        {
            const int n = static_cast<int>(std::strlen(text));
            return n > 0 ? (n * 6 - 1) * scale : 0.0f;
        }

        void TextRun(const char* text, float x, float y, float scale, uint32_t rgb, float alpha)
        {
            for (const char* c = text; *c != '\0'; c++, x += 6.0f * scale) {
                const uint8_t* rows = Glyph(*c);
                for (int row = 0; row < 7; row++) {
                    for (int col = 0; col < 5; col++) {
                        if ((rows[row] & (0x10 >> col)) == 0)
                            continue;
                        const int px0 = static_cast<int>(std::lround(x + col * scale));
                        const int px1 = static_cast<int>(std::lround(x + (col + 1) * scale));
                        const int py0 = static_cast<int>(std::lround(y + row * scale));
                        const int py1 = static_cast<int>(std::lround(y + (row + 1) * scale));
                        for (int py = py0; py < py1; py++)
                            for (int px = px0; px < px1; px++)
                                Blend(px, py, rgb, alpha);
                    }
                }
            }
        }

        void Text(const char* text, float cx, float cy, float scale, uint32_t rgb, float alpha, bool outline)
        {
            const float w = TextWidth(text, scale);
            const float x = cx - w * 0.5f;
            const float y = cy - 3.5f * scale;
            if (outline) {
                const float o = std::max(1.0f, scale * 0.75f);
                static const float kOffsets[8][2] = { { -1, 0 }, { 1, 0 }, { 0, -1 }, { 0, 1 }, { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } };
                for (const auto& offset : kOffsets)
                    TextRun(text, x + offset[0] * o, y + offset[1] * o, scale, kInk, 0.9f * alpha);
            }
            TextRun(text, x, y, scale, rgb, alpha);
        }
    };

    bool MapPoint(const std::vector<text::Placement>& placements, float ex, float ey, float* ox, float* oy, float* scale)
    {
        if (placements.empty())
            return false;
        RECT cell;
        cell.left = static_cast<LONG>(std::floor(ex));
        cell.top = static_cast<LONG>(std::floor(ey));
        cell.right = cell.left + 1;
        cell.bottom = cell.top + 1;
        const int found = text::PlacementFor(placements, cell);
        if (found < 0)
            return false;
        const text::Placement& p = placements[static_cast<size_t>(found)];
        *ox = p.x + (ex - static_cast<float>(p.frame.left)) * p.sx;
        *oy = p.y + (ey - static_cast<float>(p.frame.top)) * p.sy;
        if (scale)
            *scale = p.sx;
        return true;
    }

    const char* TargetLabel(platform::gamepad::TargetKind kind)
    {
        using platform::gamepad::TargetKind;
        switch (kind) {
        case TargetKind::Door:
            return "DOOR";
        case TargetKind::Container:
            return "CONTAINER";
        case TargetKind::Trigger:
            return "TRIGGER";
        case TargetKind::Loot:
            return "LOOT";
        default:
            return "NPC";
        }
    }

    void DrawFocus(Canvas& c, const OverlayView& view, const std::vector<text::Placement>& placements)
    {
        if (placements.empty())
            return;
        RECT cell;
        cell.left = view.focusX;
        cell.top = view.focusY;
        cell.right = cell.left + 1;
        cell.bottom = cell.top + 1;
        const int found = text::PlacementFor(placements, cell);
        if (found < 0)
            return;
        const text::Placement& at = placements[static_cast<size_t>(found)];
        const float x0 = at.x + (static_cast<float>(view.focusX) - static_cast<float>(at.frame.left)) * at.sx;
        const float y0 = at.y + (static_cast<float>(view.focusY) - static_cast<float>(at.frame.top)) * at.sy;
        const float w = static_cast<float>(view.focusWidth) * at.sx;
        const float h = static_cast<float>(view.focusHeight) * at.sy;
        const float scale = at.sx;
        if (w <= 0.0f || h <= 0.0f)
            return;
        c.Rect(x0, y0, w, h, kGold, 0.12f);
        const float t = std::max(2.0f, 3.0f * scale);
        c.RectOutline(x0 - t, y0 - t, w + 2.0f * t, h + 2.0f * t, t, kInk, 0.75f);
        c.RectOutline(x0, y0, w, h, t, kGold, 0.95f);
    }

    void DrawTarget(Canvas& c, const OverlayView& view, const std::vector<text::Placement>& placements)
    {
        float px = 0.0f;
        float py = 0.0f;
        float scale = 1.0f;
        if (!MapPoint(placements, static_cast<float>(view.targetX), static_cast<float>(view.targetY), &px, &py, &scale))
            return;
        if (scale < 1.0f)
            scale = 1.0f;
        const float radius = 20.0f * scale;
        c.Ring(px, py, radius + 2.0f * scale, 5.0f * scale, kInk, 0.65f);
        c.Ring(px, py, radius, 3.0f * scale, kCyan, 0.95f);
        c.Disc(px, py, 3.0f * scale, kCyan, 0.9f);

        const char* label = TargetLabel(view.targetKind);
        const float ts = std::max(1.2f, 1.25f * scale);
        const float radiusChip = 9.0f * scale;
        const float gap = 6.0f * scale;
        const float textW = Canvas::TextWidth(label, ts);
        const float total = radiusChip * 2.0f + gap + textW;
        const float labelY = py + radius + 16.0f * scale;
        const float left = px - total * 0.5f;
        c.Rect(left - 6.0f * scale, labelY - 11.0f * scale, total + 12.0f * scale, 22.0f * scale, kDark, 0.72f);
        const float chipX = left + radiusChip;
        c.Disc(chipX, labelY, radiusChip, kGold, 0.95f);
        c.Text("A", chipX, labelY, std::max(1.0f, 1.2f * scale), kInk, 1.0f, false);
        c.Text(label, chipX + radiusChip + gap + textW * 0.5f, labelY, ts, kWhite, 0.96f, true);
    }

    void DrawWheel(Canvas& c, const OverlayView& view, int outW, int outH)
    {
        const int count = platform::gamepad::WheelCount(view.wheel);
        if (count <= 0)
            return;
        const float cx = static_cast<float>(outW) * 0.5f;
        const float cy = static_cast<float>(outH) * 0.5f;
        const float s = std::max(1.0f, std::min(static_cast<float>(outW) / 800.0f, static_cast<float>(outH) / 600.0f));
        const float radius = std::min(outW, outH) * 0.23f;
        c.Disc(cx, cy, radius + 6.0f * s, kDark, 0.45f);
        c.Disc(cx, cy, radius, 0x0B1424, 0.74f);
        c.Ring(cx, cy, radius, 3.0f * s, kRim, 0.9f);
        c.Ring(cx, cy, radius * 0.30f, 1.5f * s, kRim, 0.4f);

        const float ts = std::max(1.2f, 1.2f * s);
        for (int i = 0; i < count; i++) {
            const float angle = -kPi / 2.0f + static_cast<float>(i) * 2.0f * kPi / static_cast<float>(count);
            const float dx = std::cos(angle);
            const float dy = std::sin(angle);
            const bool selected = i == view.wheelSelection;
            const float dotX = cx + dx * radius * 0.87f;
            const float dotY = cy + dy * radius * 0.87f;
            if (selected)
                c.Disc(dotX, dotY, 6.0f * s, kGold, 0.98f);
            else
                c.Disc(dotX, dotY, 3.0f * s, kRim, 0.65f);

            const platform::gamepad::WheelItem item = platform::gamepad::WheelEntry(view.wheel, i);
            const float lx = cx + dx * radius * 0.58f;
            const float ly = cy + dy * radius * 0.58f;
            if (selected) {
                const float tw = Canvas::TextWidth(item.label, ts);
                const float padX = 5.0f * s;
                const float padY = 4.0f * s;
                c.Rect(lx - tw * 0.5f - padX, ly - 3.5f * ts - padY, tw + 2.0f * padX, 7.0f * ts + 2.0f * padY, kGold, 0.94f);
                c.Text(item.label, lx, ly, ts, kInk, 1.0f, false);
            } else {
                c.Text(item.label, lx, ly, ts, kWhite, 0.93f, true);
            }
        }
        const char* title = view.wheel == Wheel::QuickAction ? "QUICK ACTIONS" : "SCREENS";
        c.Text(title, cx, cy - radius - 19.0f * s, std::max(1.2f, 1.35f * s), kWhite, 0.95f, true);
    }

}

bool Active()
{
    OverlayView view;
    platform::gamepad::OverlayViewSnapshot(&view);
    return view.active && (view.hasTarget || view.hasFocus || view.wheel != Wheel::None);
}

const text::Overlay* Compose(const std::vector<text::Placement>& placements, int outW, int outH)
{
    if (outW <= 0 || outH <= 0)
        return nullptr;
    OverlayView view;
    platform::gamepad::OverlayViewSnapshot(&view);
    if (!view.active || (!view.hasTarget && !view.hasFocus && view.wheel == Wheel::None))
        return nullptr;

    uint64_t signature = kFnvOffset;
    signature = MixValue(signature, outW);
    signature = MixValue(signature, outH);
    for (const text::Placement& p : placements) {
        signature = MixValue(signature, p.frame);
        signature = MixValue(signature, p.x);
        signature = MixValue(signature, p.y);
        signature = MixValue(signature, p.sx);
        signature = MixValue(signature, p.sy);
        signature = MixValue(signature, p.clip);
        signature = MixValue(signature, p.ui);
    }
    signature = MixValue(signature, view.active);
    signature = MixValue(signature, view.hasTarget);
    signature = MixValue(signature, view.targetX);
    signature = MixValue(signature, view.targetY);
    signature = MixValue(signature, view.targetKind);
    signature = MixValue(signature, view.hasFocus);
    signature = MixValue(signature, view.focusX);
    signature = MixValue(signature, view.focusY);
    signature = MixValue(signature, view.focusWidth);
    signature = MixValue(signature, view.focusHeight);
    signature = MixValue(signature, view.wheel);
    signature = MixValue(signature, view.wheelSelection);

    State& s = S();
    if (s.signature == signature && s.overlay.width == outW && s.overlay.height == outH)
        return &s.overlay;
    s.signature = signature;

    text::Overlay& o = s.overlay;
    o.width = outW;
    o.height = outH;
    o.pixels.assign(static_cast<size_t>(outW) * static_cast<size_t>(outH), 0u);
    o.version = o.version == 0 ? (1ull << 43) : o.version + 1;
    o.dirty = { 0, 0, outW, outH };
    o.empty = false;

    Canvas canvas { o.pixels, outW, outH };
    if (view.hasFocus)
        DrawFocus(canvas, view, placements);
    if (view.hasTarget)
        DrawTarget(canvas, view, placements);
    if (view.wheel != Wheel::None)
        DrawWheel(canvas, view, outW, outH);
    return &o;
}

}
