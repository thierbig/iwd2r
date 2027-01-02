#define NOMINMAX
#include "platform/options_panel.h"

#include "platform/classic_look.h"
#include "platform/creature_outline.h"
#include "platform/follow_camera.h"
#include "platform/grey_pause.h"
#include "platform/health_bars.h"
#include "platform/lighting.h"
#include "platform/limb_motion.h"
#include "platform/map_layer.h"
#include "platform/os_pointer.h"
#include "platform/player_options.h"
#include "platform/present.h"
#include "platform/quick_saves.h"
#include "platform/replay.h"
#include "platform/smooth_motion.h"
#include "platform/spell_area.h"
#include "platform/sprite_layer.h"
#include "platform/text_atlas.h"
#include "platform/text_fonts.h"
#include "platform/text_layer.h"
#include "platform/wasd.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <string>
#include <utility>
#include <vector>

namespace platform::options_panel {

namespace {

    constexpr uint32_t kPlain = 0xE8E8E8;
    constexpr uint32_t kOn = 0x8FE388;
    constexpr uint32_t kOff = 0xE39A88;
    constexpr uint32_t kFaint = 0x8C8C8C;

    struct Row {
        SDL_Scancode key = SDL_SCANCODE_UNKNOWN;
        std::string name;
        std::string state;
        std::string keyName;
        uint32_t color = kPlain; // the state's
        bool idle = false; // it changes nothing at the moment
        void (*click)(int) = nullptr; // for a row without a key
        int option = 0; // what click gets

        bool operator==(const Row& other) const
        {
            return key == other.key && name == other.name && state == other.state && keyName == other.keyName && color == other.color && idle == other.idle && click == other.click && option == other.option;
        }
    };

    std::atomic<bool> g_over { false };
    std::atomic<bool> g_held { false }; // a button went down on the panel

    // The main thread's.
    struct State {
        bool open = false;
        int hover = -1;
        std::vector<Row> drawn;
        int drawnHover = -1;
        float left = 0;
        float top = 0; // the first row's
        float wide = 0;
        float tall = 0; // one row
        text::Overlay overlay;
        uint64_t version = 1ull << 47; // far from the other overlays'
    };

    State& S()
    {
        static State state;
        return state;
    }

    std::vector<Row> Rows()
    {
        const bool classic = classic_look::Drawn();
        const bool gpu = present::ActiveBackend() == present::BackendKind::Gpu;
        std::vector<Row> rows;
        const auto add = [&](SDL_Scancode key, const char* name, const std::string& state, uint32_t color, bool idle) {
            rows.push_back({ key, name, state, std::string("Ctrl+Shift+") + SDL_GetScancodeName(key), idle ? kFaint : color, idle });
        };
        const auto onOff = [&](SDL_Scancode key, const char* name, bool on, const char* yes, const char* no, bool idle) {
            add(key, name, on ? yes : no, on ? kOn : kOff, idle);
        };
        onOff(SDL_SCANCODE_H, "Original look", classic, "on", "off", false);
        rows.back().keyName = classic_look::KeyName();
        onOff(SDL_SCANCODE_M, "Maps", map_layer::Enabled(), "HD", "original", classic);
        onOff(SDL_SCANCODE_C, "Creatures", sprites::Enabled(), "HD", "original", classic);
        onOff(SDL_SCANCODE_L, "Lighting", gpu && lighting::On(), "HD", gpu ? "original" : "gpu only", classic || !gpu);
        onOff(SDL_SCANCODE_T, "Lettering", text::Enabled(), "smooth", "original", classic);
        onOff(SDL_SCANCODE_S, "Smooth motion", smooth_motion::Chosen(), "on", "off", classic);
        onOff(SDL_SCANCODE_I, "Smooth limbs", limb_motion::Chosen(), "on", limb_motion::HasFolder() ? "off" : "no maps", classic || !limb_motion::HasFolder() || !smooth_motion::Chosen() || !sprites::Enabled());
        onOff(SDL_SCANCODE_P, "Smooth pointer", os_pointer::On(), "on", "off", classic);
        onOff(SDL_SCANCODE_R, "Presenter", gpu, "gpu", "classic", false);
        add(SDL_SCANCODE_F, "Scaling filter", gpu ? present::FilterName(present::CurrentFilter()) : "gpu only", kPlain, classic || !gpu);
        onOff(SDL_SCANCODE_V, "V-Sync", gpu && present::VSync(), "on", gpu ? "off" : "gpu only", !gpu);
        onOff(SDL_SCANCODE_W, "WASD panning", wasd::On(), "on", "off", false);
        onOff(SDL_SCANCODE_G, "Follow the group", follow_camera::On(), "on", "off", false);
        onOff(SDL_SCANCODE_J, "Health bars", health_bars::On(), "on", "off", classic);
        add(SDL_SCANCODE_U, "Creature outline", creature_outline::Name(creature_outline::Get()), creature_outline::Get() != creature_outline::Mode::Off ? kOn : kOff, classic);
        add(SDL_SCANCODE_Y, "Grey when paused", grey_pause::On() ? "on" : "off", grey_pause::On() ? kOn : kOff, classic);
        onOff(SDL_SCANCODE_K, "Spell area", spell_area::On(), "on", "off", classic);
        // Without a key: only here, in the launcher and in the INI.
        const auto keyless = [&](const char* name, const std::string& state, bool on, void (*click)(int), int option) {
            add(SDL_SCANCODE_UNKNOWN, name, state, on ? kOn : kOff, false);
            rows.back().keyName.clear();
            rows.back().click = click;
            rows.back().option = option;
        };
        for (int i = 0; i < static_cast<int>(player_options::Option::kCount); i++) {
            const auto option = static_cast<player_options::Option>(i);
            keyless(player_options::About(option).row, player_options::On(option) ? "on" : "off", player_options::On(option), [](int which) { player_options::Toggle(static_cast<player_options::Option>(which)); }, i);
        }
        const int keep = quick_saves::Keep();
        keyless("Quick saves kept", keep > 0 ? std::to_string(keep) : "off", keep > 0, [](int) { quick_saves::Toggle(); }, 0);
        add(SDL_SCANCODE_O, "Close", "", kPlain, false);
        return rows;
    }

    uint32_t Premultiplied(uint32_t rgb, uint32_t alpha)
    {
        const auto part = [&](int shift) { return (((rgb >> shift) & 0xFF) * alpha / 255) << shift; };
        return (alpha << 24) | part(16) | part(8) | part(0);
    }

    void Fill(text::Overlay& o, float x, float y, float w, float h, uint32_t pixel)
    {
        const int x0 = std::clamp(static_cast<int>(x), 0, o.width);
        const int x1 = std::clamp(static_cast<int>(x + w), 0, o.width);
        for (int row = std::max(0, static_cast<int>(y)); row < std::min(o.height, static_cast<int>(y + h)); row++) {
            const auto from = o.pixels.begin() + static_cast<ptrdiff_t>(row) * o.width;
            std::transform(from + x0, from + x1, from + x0, [&](uint32_t under) { return text::Over(pixel, under); });
        }
    }

    float Width(text::Atlas& atlas, const std::string& text)
    {
        float wide = 0;
        for (const char c : text)
            wide += atlas.Advance(static_cast<uint16_t>(c));
        return wide;
    }

    void Write(text::Overlay& o, text::Atlas& atlas, const std::string& text, float x, float base, uint32_t rgb)
    {
        for (const char c : text) {
            const text::GlyphBitmap& glyph = atlas.Glyph(static_cast<uint16_t>(c), 1.0f);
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
            x += atlas.Advance(static_cast<uint16_t>(c));
        }
    }

    bool Draw(State& s, const std::vector<Row>& rows, int width, int height)
    {
        text::Overlay& o = s.overlay;
        o.width = width;
        o.height = height;
        o.pixels.assign(static_cast<size_t>(width) * static_cast<size_t>(height), 0u);
        o.dirty = { 0, 0, width, height };
        o.version = ++s.version;
        o.empty = true;
        const float cap = std::max(8.0f, static_cast<float>(height) / 75.0f);
        text::Atlas atlas(text::FallbackFace(), cap);
        if (!atlas.Ok())
            return false;
        float names = 0;
        float states = Width(atlas, "gpu only");
        float keys = 0;
        for (const Row& row : rows) {
            names = std::max(names, Width(atlas, row.name));
            states = std::max(states, Width(atlas, row.state));
            keys = std::max(keys, Width(atlas, row.keyName));
        }
        // As wide whatever the states are, so that no row moves under the
        // pointer.
        states = std::max(states, Width(atlas, "original"));
        const float pad = cap;
        const float gap = 1.6f * cap;
        s.tall = std::floor(2.1f * cap);
        s.wide = pad + names + gap + states + gap + keys + pad;
        s.left = std::floor(1.5f * cap);
        s.top = std::floor(1.5f * cap);
        Fill(o, s.left, s.top, s.wide, s.tall * static_cast<float>(rows.size()), 0xC8000000u);
        for (size_t i = 0; i < rows.size(); i++) {
            const Row& row = rows[i];
            const float y = s.top + s.tall * static_cast<float>(i);
            if (static_cast<int>(i) == s.hover)
                Fill(o, s.left, y, s.wide, s.tall, Premultiplied(0xFFFFFF, 0x38));
            const float base = y + (s.tall + cap) / 2;
            Write(o, atlas, row.name, s.left + pad, base, row.idle ? kFaint : kPlain);
            Write(o, atlas, row.state, s.left + pad + names + gap, base, row.color);
            Write(o, atlas, row.keyName, s.left + pad + names + gap + states + gap, base, kFaint);
        }
        o.empty = false;
        return true;
    }

    int RowAt(const State& s, float x, float y)
    {
        if (!s.open || s.tall <= 0 || x < s.left || x >= s.left + s.wide || y < s.top)
            return -1;
        const int row = static_cast<int>((y - s.top) / s.tall);
        return row < static_cast<int>(s.drawn.size()) ? row : -1;
    }

    void Hover(State& s, int row)
    {
        g_over = row >= 0;
        if (row == s.hover)
            return;
        s.hover = row;
        present::MarkPrimaryDirty();
    }

}

void Toggle()
{
    State& s = S();
    if (!s.open && replay::Active())
        return;
    s.open = !s.open;
    s.hover = -1;
    s.drawn.clear();
    s.overlay = {};
    g_over = false;
    present::MarkPrimaryDirty();
}

bool IsOpen() { return S().open; }

bool HandleEvent(const SDL_Event& event, SDL_Window* window, const std::function<void(SDL_Scancode)>& press)
{
    State& s = S();
    // The button that closed the panel is let go after it.
    if (event.type == SDL_EVENT_MOUSE_BUTTON_UP && g_held) {
        g_held = SDL_GetMouseState(nullptr, nullptr) != 0;
        return true;
    }
    if (!s.open)
        return false;
    const float density = window ? SDL_GetWindowPixelDensity(window) : 1.0f;
    if (event.type == SDL_EVENT_MOUSE_MOTION) {
        Hover(s, RowAt(s, event.motion.x * density, event.motion.y * density));
        return false; // the game's pointer moves on
    }
    if (event.type != SDL_EVENT_MOUSE_BUTTON_DOWN)
        return false;
    const int at = RowAt(s, event.button.x * density, event.button.y * density);
    if (at < 0)
        return false;
    g_held = true;
    if (event.button.button == SDL_BUTTON_LEFT) {
        // A copy: press can close the panel.
        const Row row = s.drawn[static_cast<size_t>(at)];
        if (row.click)
            row.click(row.option);
        else
            press(row.key);
        present::MarkPrimaryDirty();
    }
    return true;
}

bool HasMouse() { return g_over || g_held; }

const text::Overlay* Compose(int width, int height)
{
    State& s = S();
    if (!s.open || width <= 0 || height <= 0)
        return nullptr;
    std::vector<Row> rows = Rows();
    if (rows != s.drawn || s.hover != s.drawnHover || s.overlay.width != width || s.overlay.height != height) {
        if (!Draw(s, rows, width, height))
            return nullptr;
        s.drawn = std::move(rows);
        s.drawnHover = s.hover;
    }
    return &s.overlay;
}

SDL_Scancode At(float x, float y)
{
    const State& s = S();
    const int row = RowAt(s, x, y);
    return row >= 0 ? s.drawn[static_cast<size_t>(row)].key : SDL_SCANCODE_UNKNOWN;
}

}
