#define NOMINMAX
#include "platform/classic_look.h"

#include "platform/backdrop.h"
#include "platform/present.h"
#include "platform/replay.h"
#include "platform/text_atlas.h"
#include "platform/text_fonts.h"
#include "platform/text_layer.h"
#include "platform/ui_pack.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <string>
#include <utility>

namespace platform::classic_look {

namespace {

    using Clock = std::chrono::steady_clock;

    constexpr auto kWait = std::chrono::milliseconds(80);
    constexpr auto kNote = std::chrono::milliseconds(1000);
    constexpr auto kSaid = std::chrono::milliseconds(2000);
    constexpr auto kHint = std::chrono::seconds(10);
    constexpr auto kFree = std::chrono::seconds(1);

    std::atomic<bool> g_drawn { false };
    std::atomic<bool> g_shown { false };
    std::atomic<bool> g_noting { false };
    std::atomic<bool> g_hint { false }; // asked for, not on the screen yet

    // The main thread's.
    struct State {
        Hotkey key { SDLK_INSERT };
        std::function<void()> redraw;
        std::function<bool()> free;
        Clock::time_point busy; // when free last said no
        Clock::time_point pressed;
        bool note = false;
        bool noteDrawn = false;
        bool hint = false; // the note is the hint
        std::string said; // the note is Say's
        text::Overlay overlay;
        uint64_t version = 1ull << 46; // far from the other overlays'
    };

    State& S()
    {
        static State state;
        return state;
    }

    uint32_t White(uint32_t alpha) { return alpha * 0x01010101u; }

    void DrawNote(State& s, int width, int height)
    {
        text::Overlay& o = s.overlay;
        o.width = width;
        o.height = height;
        o.pixels.assign(static_cast<size_t>(width) * static_cast<size_t>(height), 0u);
        o.dirty = { 0, 0, width, height };
        o.version = ++s.version;
        o.empty = true;
        const float cap = std::max(8.0f, static_cast<float>(height) / 50.0f);
        text::Atlas atlas(text::FallbackFace(), cap);
        if (!atlas.Ok())
            return;
        const std::string word = !s.said.empty() ? s.said : s.hint ? "Press the " + HotkeyName(s.key) + " key to see the original look, and again for HD"
            : g_drawn                                              ? "Classic"
                                                                   : "HD";
        float wide = 0;
        for (const char c : word)
            wide += atlas.Advance(static_cast<uint16_t>(c));
        const int pad = static_cast<int>(cap * 0.8f);
        const int left = std::max(0, (width - static_cast<int>(wide)) / 2);
        const int top = 2 * pad;
        const int base = top + pad + static_cast<int>(cap);
        for (int y = top; y < std::min(height, base + pad); y++)
            std::fill(o.pixels.begin() + static_cast<ptrdiff_t>(y) * width + std::max(0, left - pad),
                o.pixels.begin() + static_cast<ptrdiff_t>(y) * width + std::min(width, left + static_cast<int>(wide) + pad), 0xA0000000u);
        float x = static_cast<float>(left);
        for (const char c : word) {
            const text::GlyphBitmap& glyph = atlas.Glyph(static_cast<uint16_t>(c), 1.0f);
            for (int gy = 0; gy < glyph.h; gy++) {
                for (int gx = 0; gx < glyph.w; gx++) {
                    const int px = static_cast<int>(std::lround(x)) + glyph.x0 + gx;
                    const int py = base + glyph.y0 + gy;
                    if (px < 0 || py < 0 || px >= width || py >= height)
                        continue;
                    uint32_t& to = o.pixels[static_cast<size_t>(py) * static_cast<size_t>(width) + static_cast<size_t>(px)];
                    to = text::Over(White(glyph.coverage[static_cast<size_t>(gy) * static_cast<size_t>(glyph.w) + static_cast<size_t>(gx)]), to);
                }
            }
            x += atlas.Advance(static_cast<uint16_t>(c));
        }
        o.empty = false;
    }

}

bool SetKey(const char* text) { return ParseHotkey(text, &S().key); }

bool IsKey(const SDL_KeyboardEvent& event) { return IsHotkey(S().key, event); }

std::string KeyName() { return HotkeyName(S().key); }

void SetRedraw(std::function<void()> redraw) { S().redraw = std::move(redraw); }

void Redraw()
{
    if (S().redraw)
        S().redraw();
}

void Toggle()
{
    State& s = S();
    g_drawn = !g_drawn;
    s.pressed = Clock::now();
    s.note = !replay::Active(); // whose pictures are compared
    s.noteDrawn = false;
    s.hint = false;
    s.said.clear();
    g_hint = false;
    Redraw();
    std::fprintf(stderr, "look: %s\n", g_drawn ? "classic" : "HD");
}

void Reset()
{
    g_drawn = false;
    g_shown = false;
    g_hint = false;
    S().note = false;
    S().hint = false;
    S().said.clear();
}

void Say(const std::string& text)
{
    if (replay::Active())
        return;
    State& s = S();
    s.pressed = Clock::now();
    s.note = true;
    s.noteDrawn = false;
    s.hint = false;
    s.said = text;
    present::MarkPrimaryDirty();
}

void Hint() { g_hint = true; }

void SetHintWhen(std::function<bool()> free) { S().free = std::move(free); }

bool Drawn() { return g_drawn; }

bool Shown() { return g_shown; }

void NewFrame()
{
    const bool classic = g_drawn;
    // The glyphs of the frames before: their places hold bitmap ones now. A
    // film's frames come from the engine's other thread; the screen after it is
    // drawn anew.
    if (g_shown.exchange(classic) != classic && classic && present::OnPresentThread())
        text::BackLayer().Clear();
}

void Pump()
{
    State& s = S();
    const Clock::time_point now = Clock::now();
    if (g_shown != g_drawn && now - s.pressed > kWait) {
        NewFrame();
        present::MarkPrimaryDirty();
    }
    if (g_hint && s.free && !s.free())
        s.busy = now;
    if (g_hint && (!s.free || now - s.busy > kFree) && g_hint.exchange(false) && !g_drawn && !HotkeyName(s.key).empty() && !replay::Active() && (backdrop::Available() || ui_pack::Available())) {
        s.pressed = now;
        s.note = true;
        s.noteDrawn = false;
        s.hint = true;
        s.said.clear();
        std::fprintf(stderr, "look: the hint about the key is shown\n");
        present::MarkPrimaryDirty();
    }
    if (s.note && now - s.pressed > (s.hint ? Clock::duration(kHint) : s.said.empty() ? Clock::duration(kNote)
                                                                                      : Clock::duration(kSaid))) {
        s.note = false;
        s.hint = false;
        s.said.clear();
        s.overlay = {};
        present::MarkPrimaryDirty();
    }
    g_noting = s.note;
}

bool Noting() { return g_noting; }

const text::Overlay* Note(int width, int height)
{
    State& s = S();
    if (!s.note || g_shown != g_drawn || width <= 0 || height <= 0)
        return nullptr;
    if (!s.noteDrawn || s.overlay.width != width || s.overlay.height != height) {
        DrawNote(s, width, height);
        s.noteDrawn = true;
    }
    return &s.overlay;
}

}
