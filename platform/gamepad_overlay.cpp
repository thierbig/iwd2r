#define NOMINMAX
#include "platform/gamepad_overlay.h"

#include "platform/gamepad.h"
#include "platform/text_atlas.h"
#include "platform/text_fonts.h"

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

    bool Empty(const RECT& r)
    {
        return r.left >= r.right || r.top >= r.bottom;
    }

    RECT Union(const RECT& a, const RECT& b)
    {
        if (Empty(a))
            return b;
        if (Empty(b))
            return a;
        return { std::min(a.left, b.left), std::min(a.top, b.top),
            std::max(a.right, b.right), std::max(a.bottom, b.bottom) };
    }

    struct State {
        text::Overlay overlay;
        uint64_t signature = 0;
        text::Atlases atlases;
        uint32_t frames = 0;
        RECT drawn = { 0, 0, 0, 0 };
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

    // The embedded display face (Marcellus) draws the labels; its capitals
    // match the HD interface's carved headings better than the old 5x7 font.
    int LabelFace()
    {
        static const int face = text::FaceAt(1) != nullptr ? 1 : text::FallbackFace();
        return face;
    }

    struct Canvas {
        std::vector<uint32_t>& pixels;
        int width;
        int height;
        text::Atlases& atlases;
        RECT drawn = { 0, 0, 0, 0 };

        void Touch(int x, int y)
        {
            if (Empty(drawn))
                drawn = { x, y, x + 1, y + 1 };
            else {
                drawn.left = std::min<LONG>(drawn.left, x);
                drawn.top = std::min<LONG>(drawn.top, y);
                drawn.right = std::max<LONG>(drawn.right, x + 1);
                drawn.bottom = std::max<LONG>(drawn.bottom, y + 1);
            }
        }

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
            Touch(x, y);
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

        text::Atlas* AtlasFor(uint16_t codepoint, float capPx, int* faceUsed = nullptr)
        {
            int face = LabelFace();
            text::Atlas* atlas = atlases.Get(face, capPx);
            if (atlas != nullptr && !atlas->Has(codepoint) && text::FallbackFace() != face) {
                face = text::FallbackFace();
                atlas = atlases.Get(face, capPx);
            }
            if (faceUsed)
                *faceUsed = face;
            return atlas;
        }

        // The width of text at a cap height (the height of 'H') in output
        // pixels, measured from the embedded TrueType faces.
        float TextWidth(const char* text, float capPx)
        {
            if (!text)
                return 0.0f;
            float widthPx = 0.0f;
            for (const unsigned char* c = reinterpret_cast<const unsigned char*>(text); *c != '\0'; ++c) {
                uint16_t codepoint = text::DecodeCp1252(*c);
                text::Atlas* atlas = AtlasFor(codepoint, capPx);
                if (atlas == nullptr)
                    return 0.0f;
                if (!atlas->Has(codepoint))
                    codepoint = text::Substitute(codepoint);
                widthPx += atlas->Advance(codepoint);
            }
            return widthPx;
        }

        void TextRun(const char* text, float x, float baseline, float capPx, uint32_t rgb, float alpha, bool outline)
        {
            if (!text)
                return;
            for (const unsigned char* c = reinterpret_cast<const unsigned char*>(text); *c != '\0'; ++c) {
                uint16_t codepoint = text::DecodeCp1252(*c);
                text::Atlas* atlas = AtlasFor(codepoint, capPx);
                if (atlas == nullptr)
                    return;
                if (!atlas->Has(codepoint))
                    codepoint = text::Substitute(codepoint);
                const float advance = atlas->Advance(codepoint);
                const text::GlyphBitmap& bitmap = atlas->Glyph(codepoint, 1.0f);
                if (bitmap.w > 0 && bitmap.h > 0) {
                    const int ox = static_cast<int>(std::lround(x)) + bitmap.x0;
                    const int oy = static_cast<int>(std::lround(baseline)) + bitmap.y0;
                    for (int gy = 0; gy < bitmap.h; ++gy) {
                        const int py = oy + gy;
                        if (py < 0 || py >= height)
                            continue;
                        for (int gx = 0; gx < bitmap.w; ++gx) {
                            const int px = ox + gx;
                            if (px < 0 || px >= width)
                                continue;
                            const size_t bi = static_cast<size_t>(gy) * static_cast<size_t>(bitmap.w) + static_cast<size_t>(gx);
                            const uint32_t coverage = bitmap.coverage[bi];
                            const uint32_t edge = outline ? bitmap.outline[bi] : 0;
                            if (coverage == 0 && edge == 0)
                                continue;
                            if (outline && edge > 0)
                                Blend(px, py, kInk, alpha * 0.9f * (static_cast<float>(edge) / 255.0f));
                            if (coverage > 0)
                                Blend(px, py, rgb, alpha * (static_cast<float>(coverage) / 255.0f));
                        }
                    }
                }
                x += advance;
            }
        }

        void Text(const char* text, float cx, float cy, float capPx, uint32_t rgb, float alpha, bool outline)
        {
            const float w = TextWidth(text, capPx);
            const float x = cx - w * 0.5f;
            const float baseline = cy + capPx * 0.5f;
            TextRun(text, x, baseline, capPx, rgb, alpha, outline);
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
        case TargetKind::TravelTrigger:
            return "EXIT";
        case TargetKind::InfoTrigger:
            return "LOOK";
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
        const char* chipText = "A";
        const float labelCap = std::max(10.0f, 10.0f * scale);
        const float chipCap = std::max(9.0f, 9.0f * scale);
        const float chipRadius = std::max(9.0f * scale, chipCap * 0.72f);
        const float gap = 6.0f * scale;
        const float textW = c.TextWidth(label, labelCap);
        const float total = chipRadius * 2.0f + gap + textW;
        const float labelY = py + radius + 16.0f * scale;
        const float left = px - total * 0.5f;
        const float boxH = std::max(22.0f * scale, labelCap + 10.0f * scale);
        c.Rect(left - 6.0f * scale, labelY - boxH * 0.5f, total + 12.0f * scale, boxH, kDark, 0.72f);
        const float chipX = left + chipRadius;
        c.Disc(chipX, labelY, chipRadius, kGold, 0.95f);
        c.Text(chipText, chipX, labelY, chipCap, kInk, 1.0f, false);
        c.Text(label, chipX + chipRadius + gap + textW * 0.5f, labelY, labelCap, kWhite, 0.96f, true);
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

        const float labelCap = std::max(10.0f, 10.0f * s);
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
                const float tw = c.TextWidth(item.label, labelCap);
                const float padX = 5.0f * s;
                const float padY = 4.0f * s;
                const float boxH = labelCap + 2.0f * padY;
                c.Rect(lx - tw * 0.5f - padX, ly - boxH * 0.5f, tw + 2.0f * padX, boxH, kGold, 0.94f);
                c.Text(item.label, lx, ly, labelCap, kInk, 1.0f, false);
            } else {
                c.Text(item.label, lx, ly, labelCap, kWhite, 0.93f, true);
            }
        }
        const char* title = view.wheel == Wheel::QuickAction ? "QUICK ACTIONS" : "SCREENS";
        c.Text(title, cx, cy - radius - 19.0f * s, std::max(12.0f, 12.0f * s), kWhite, 0.95f, true);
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
    s.frames++;

    text::Overlay& o = s.overlay;
    const bool resized = o.width != outW || o.height != outH;
    if (resized) {
        o.width = outW;
        o.height = outH;
        o.pixels.assign(static_cast<size_t>(outW) * static_cast<size_t>(outH), 0u);
        s.drawn = RECT { 0, 0, 0, 0 };
    } else if (!Empty(s.drawn)) {
        // Clear only the rectangle drawn last time; the new shapes paint over
        // an otherwise transparent overlay.
        for (LONG y = s.drawn.top; y < s.drawn.bottom; y++)
            std::fill(o.pixels.begin() + static_cast<ptrdiff_t>(y) * outW + s.drawn.left,
                o.pixels.begin() + static_cast<ptrdiff_t>(y) * outW + s.drawn.right, 0u);
    }
    const RECT oldDrawn = s.drawn;

    Canvas canvas { o.pixels, outW, outH, s.atlases };
    if (view.hasFocus)
        DrawFocus(canvas, view, placements);
    if (view.hasTarget)
        DrawTarget(canvas, view, placements);
    if (view.wheel != Wheel::None)
        DrawWheel(canvas, view, outW, outH);

    const RECT full { 0, 0, outW, outH };
    o.dirty = resized ? full : Union(oldDrawn, canvas.drawn);
    s.drawn = canvas.drawn;
    o.empty = Empty(canvas.drawn);
    o.version = o.version == 0 ? (1ull << 43) : o.version + 1;
    s.atlases.Trim(s.frames);
    return &o;
}

}
