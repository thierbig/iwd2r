#define NOMINMAX
#include "platform/backdrop.h"
#include "platform/parallel.h"

#include "platform/png.h"
#include "platform/present.h"
#include "platform/reel.h"

#include <algorithm>
#include <cctype>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <memory>
#include <mutex>
#include <optional>
#include <utility>

namespace platform::backdrop {

namespace {

    const uint32_t kRgb = 0xFFFFFFu;

    struct Rect {
        double x = 0.0;
        double y = 0.0;
        double w = 0.0;
        double h = 0.0;
        bool operator==(const Rect& o) const { return x == o.x && y == o.y && w == o.w && h == o.h; }
    };

    struct State {
        std::string folder;
        std::string name; // of the picture up, or of the one that is missing
        int width = 0;
        int height = 0;
        std::vector<uint32_t> art;
        // The frame's own version, and what it was made for.
        std::vector<uint32_t> coarse;
        int coarseW = 0;
        int coarseH = 0;
        Rect coarseArt;
        RECT coarseFrame {}; // the region it was made for, all 0 without one
        RECT coarseWindow {};
        // The output's, the same way.
        std::vector<uint32_t> fine;
        int fineW = 0;
        int fineH = 0;
        Rect fineArt;
        std::shared_ptr<const movie::Picture> finePicture; // of the film; null: the still one
        std::vector<int> columns;
        text::Overlay overlay;
        std::optional<Reel::Clock::time_point> due; // the film's last new picture
        // The output pixels what the engine drew over the picture took in the
        // last frame; -1 before the first.
        int64_t covered = -1;
        bool uneven = false;
        bool unevenSaid = false; // in the log, once for each picture
    };

    State& S()
    {
        static State state;
        return state;
    }

    // The film in the picture's place. The voice starts on the engine's timer
    // thread, and the engine may leave the screen on it.
    struct Film {
        std::mutex mutex;
        std::string file; // empty: there is none
        std::shared_ptr<Reel> reel;
        bool started = false;
        std::optional<Reel::Clock::time_point> voice; // not yet given to the reel
    };

    Film& F()
    {
        static Film film;
        return film;
    }

    // Takes the film down; with the voice's start too when the screen is left.
    void DropFilm(bool voice)
    {
        std::shared_ptr<Reel> last; // its thread ends outside the lock
        Film& f = F();
        std::lock_guard<std::mutex> lock(f.mutex);
        f.file.clear();
        last.swap(f.reel);
        f.started = false;
        if (voice)
            f.voice.reset();
    }

    std::shared_ptr<Reel> Running()
    {
        std::shared_ptr<Reel> last;
        Film& f = F();
        std::lock_guard<std::mutex> lock(f.mutex);
        if (f.file.empty() || !f.voice)
            return f.reel;
        // Heard again: from the beginning.
        if (f.started || !f.reel) {
            last.swap(f.reel);
            f.reel = Reel::Open(f.file);
        }
        if (f.reel)
            f.reel->Start(*f.voice);
        f.started = true;
        f.voice.reset();
        return f.reel;
    }

    std::string Upper(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
        return s;
    }

    // The colour at a point of the area the picture fills, u and v from 0 to
    // 1. The picture covers an area of another shape, cut evenly at both ends.
    uint32_t At(const State& s, const Rect& area, double u, double v)
    {
        const double scale = std::max(area.w / s.width, area.h / s.height);
        const double fx = std::clamp((u - 0.5) * area.w / scale + s.width / 2.0 - 0.5, 0.0, s.width - 1.0);
        const double fy = std::clamp((v - 0.5) * area.h / scale + s.height / 2.0 - 0.5, 0.0, s.height - 1.0);
        return Sample(s.art, s.width, s.height, fx, fy);
    }

    // The same for every pixel of columns left to right and rows top to bottom
    // of an output that is stride wide, for any picture.
    void Fill(std::vector<uint32_t>& out, int stride, const Rect& area, int left, int right, int top, int bottom, const uint32_t* art, int width, int height)
    {
        if (left >= right || top >= bottom)
            return;
        const double scale = std::max(area.w / width, area.h / height);
        struct Column {
            int x = 0;
            int x1 = 0;
            unsigned a = 0;
        };
        const size_t count = static_cast<size_t>(right - left);
        std::vector<Column> columns(count);
        for (size_t i = 0; i < count; i++) {
            const double u = (left + static_cast<double>(i) + 0.5 - area.x) / area.w;
            const double fx = std::clamp((u - 0.5) * area.w / scale + width / 2.0 - 0.5, 0.0, width - 1.0);
            const int x = std::min(static_cast<int>(fx), std::max(width - 2, 0));
            columns[i] = { x, std::min(x + 1, width - 1), static_cast<unsigned>((fx - x) * 256.0) };
        }
        auto band = [&](int from, int to) {
            // Two rows of the picture, spread over the columns: 3 x 16 bits a pixel.
            std::vector<uint16_t> rows[2] = { std::vector<uint16_t>(count * 3), std::vector<uint16_t>(count * 3) };
            int held[2] = { -1, -1 };
            auto spread = [&](int y) -> const uint16_t* {
                const size_t slot = static_cast<size_t>(y & 1);
                if (held[slot] != y) {
                    held[slot] = y;
                    const uint32_t* const row = art + static_cast<size_t>(y) * static_cast<size_t>(width);
                    uint16_t* to16 = rows[slot].data();
                    for (const Column& c : columns) {
                        const uint32_t p = row[c.x];
                        const uint32_t q = row[c.x1];
                        const unsigned b = 256 - c.a;
                        *to16++ = static_cast<uint16_t>((p & 0xFF) * b + (q & 0xFF) * c.a);
                        *to16++ = static_cast<uint16_t>(((p >> 8) & 0xFF) * b + ((q >> 8) & 0xFF) * c.a);
                        *to16++ = static_cast<uint16_t>(((p >> 16) & 0xFF) * b + ((q >> 16) & 0xFF) * c.a);
                    }
                }
                return rows[slot].data();
            };
            for (int oy = from; oy < to; oy++) {
                const double v = (oy + 0.5 - area.y) / area.h;
                const double fy = std::clamp((v - 0.5) * area.h / scale + height / 2.0 - 0.5, 0.0, height - 1.0);
                const int y = std::min(static_cast<int>(fy), std::max(height - 2, 0));
                const unsigned a = static_cast<unsigned>((fy - y) * 256.0);
                const unsigned b = 256 - a;
                const uint16_t* const upper = spread(y);
                const uint16_t* const lower = y + 1 < height ? spread(y + 1) : upper;
                uint32_t* const to32 = out.data() + static_cast<size_t>(oy) * static_cast<size_t>(stride) + static_cast<size_t>(left);
                for (size_t i = 0; i < count; i++) {
                    const uint32_t blue = (upper[i * 3] * b + lower[i * 3] * a + 32768) >> 16;
                    const uint32_t green = (upper[i * 3 + 1] * b + lower[i * 3 + 1] * a + 32768) >> 16;
                    const uint32_t red = (upper[i * 3 + 2] * b + lower[i * 3 + 2] * a + 32768) >> 16;
                    to32[i] = 0xFF000000u | red << 16 | green << 8 | blue;
                }
            }
        };
        // A film needs this 30 times a second.
        const int parts = (right - left) * static_cast<int64_t>(bottom - top) > 500000 ? parallel::Width() : 1;
        parallel::For(parts, [&](int i) { band(top + (bottom - top) * i / parts, top + (bottom - top) * (i + 1) / parts); });
    }

    bool Inside(const RECT& r, LONG x, LONG y) { return x >= r.left && x < r.right && y >= r.top && y < r.bottom; }

    void Clear()
    {
        State& s = S();
        s.name.clear();
        s.art.clear();
        s.coarse.clear();
        s.coarseW = 0;
        s.fine.clear();
        s.fineW = 0;
        s.finePicture.reset();
        s.due.reset();
        s.covered = -1;
        s.uneven = false;
        s.unevenSaid = false;
    }

}

uint32_t Sample(const std::vector<uint32_t>& art, int width, int height, double fx, double fy)
{
    const int x = std::min(static_cast<int>(fx), std::max(width - 2, 0));
    const int y = std::min(static_cast<int>(fy), std::max(height - 2, 0));
    const int x1 = std::min(x + 1, width - 1);
    const int y1 = std::min(y + 1, height - 1);
    const unsigned ax = static_cast<unsigned>((fx - x) * 256.0);
    const unsigned ay = static_cast<unsigned>((fy - y) * 256.0);
    auto pixel = [&](int px, int py) { return art[static_cast<size_t>(py) * static_cast<size_t>(width) + static_cast<size_t>(px)]; };
    const uint32_t p00 = pixel(x, y);
    const uint32_t p10 = pixel(x1, y);
    const uint32_t p01 = pixel(x, y1);
    const uint32_t p11 = pixel(x1, y1);
    uint32_t out = 0;
    for (int shift = 0; shift <= 16; shift += 8) {
        const unsigned top = ((p00 >> shift) & 0xFF) * (256 - ax) + ((p10 >> shift) & 0xFF) * ax;
        const unsigned low = ((p01 >> shift) & 0xFF) * (256 - ax) + ((p11 >> shift) & 0xFF) * ax;
        out |= ((top * (256 - ay) + low * ay + 32768) >> 16) << shift;
    }
    return out;
}

bool SetFolder(const std::string& folder)
{
    Hide();
    State& s = S();
    s.folder.clear();
    if (folder.empty())
        return true;
    std::error_code failed;
    for (std::filesystem::directory_iterator at(std::filesystem::path(folder) / "chapters", failed), end; !failed && at != end; at.increment(failed)) {
        if (Upper(at->path().extension().string()) == ".PNG") {
            s.folder = folder;
            return true;
        }
    }
    return false;
}

bool Available() { return !S().folder.empty(); }

bool Show(const std::string& name)
{
    State& s = S();
    if (s.folder.empty() || name.empty())
        return false;
    const std::string wanted = Upper(name);
    if (s.name == wanted)
        return !s.art.empty();
    Clear();
    DropFilm(false);
    s.name = wanted;
    std::error_code failed;
    for (std::filesystem::directory_iterator at(std::filesystem::path(s.folder) / "chapters", failed), end; !failed && at != end; at.increment(failed)) {
        const std::string file = Upper(at->path().filename().string());
        if (file == wanted + ".MPG") {
            Film& f = F();
            std::lock_guard<std::mutex> lock(f.mutex);
            f.file = at->path().string();
            f.reel = Reel::Open(f.file);
            if (!f.reel)
                f.file.clear();
        }
        if (file != wanted + ".PNG")
            continue;
        if (!ReadPng(at->path().string().c_str(), &s.art, &s.width, &s.height)) {
            s.art.clear();
            std::fprintf(stderr, "iwd2r: HD Pack: %s is not an 8-bit RGB PNG\n", at->path().string().c_str());
        }
    }
    return !s.art.empty();
}

void Hide()
{
    Clear();
    DropFilm(true);
}

void VoiceStarts()
{
    Film& f = F();
    std::lock_guard<std::mutex> lock(f.mutex);
    f.voice = Reel::Clock::now();
}

bool TakeDue()
{
    const std::shared_ptr<Reel> reel = Running();
    const Reel::Clock::time_point now = Reel::Clock::now();
    if (!reel || !reel->TakeDue(now))
        return false;
    S().due = now;
    return true;
}

bool Paces()
{
    // Longer without one: it is over, or late.
    const State& s = S();
    return Shown() && s.due && Reel::Clock::now() - *s.due < std::chrono::milliseconds(80);
}

bool Shown() { return !S().art.empty(); }

bool TakeUneven() { return std::exchange(S().uneven, false); }

const std::vector<uint32_t>& Coarse(int width, int height)
{
    State& s = S();
    // The area is the whole screen at the world's scale, centred where the
    // UI's region is (ScreenLayout.h, RegionsFor), in window pixels.
    const auto regions = present::Regions();
    const compose::Region* r = regions->empty() ? nullptr : &regions->front();
    const double world = r ? present::WindowScale() : 1.0;
    Rect area { 0.0, 0.0, width * world, height * world };
    if (r) {
        area.x = (r->window.left + r->window.right) / 2.0 - area.w / 2.0;
        area.y = (r->window.top + r->window.bottom) / 2.0 - area.h / 2.0;
    }
    const RECT frame = r ? r->frame : RECT {};
    const RECT window = r ? r->window : RECT {};
    if (s.coarseW == width && s.coarseH == height && s.coarseArt == area && EqualRect(&frame, &s.coarseFrame) && EqualRect(&window, &s.coarseWindow))
        return s.coarse;
    // The regions follow a change of screens a little later: what was drawn for
    // the former ones, maybe in one of the two swapped buffers only, no longer
    // counts as the picture and would cover the film.
    if (s.coarseW != 0)
        s.uneven = true;
    s.coarseW = width;
    s.coarseH = height;
    s.coarseArt = area;
    s.coarseFrame = frame;
    s.coarseWindow = window;
    s.coarse.assign(static_cast<size_t>(std::max(width, 0)) * static_cast<size_t>(std::max(height, 0)), 0u);
    if (s.art.empty())
        return s.coarse;
    for (int y = 0; y < height; y++) {
        const double wy = r ? r->window.top + (y + 0.5 - r->frame.top) * r->scale : y + 0.5;
        for (int x = 0; x < width; x++) {
            const double wx = r ? r->window.left + (x + 0.5 - r->frame.left) * r->scale : x + 0.5;
            s.coarse[static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x)] = At(s, area, (wx - area.x) / area.w, (wy - area.y) / area.h);
        }
    }
    return s.coarse;
}

const text::Overlay& Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn)
{
    State& s = S();
    text::Overlay& o = s.overlay;
    const int w = std::max(outW, 0);
    const int h = std::max(outH, 0);
    o.width = w;
    o.height = h;
    o.pixels.assign(static_cast<size_t>(w) * static_cast<size_t>(h), 0u);
    // Far from the other overlays' versions, as in sprite_layer.cpp.
    o.version = o.version == 0 ? 1ull << 41 : o.version + 1;
    o.dirty = { 0, 0, w, h };
    o.empty = false;

    if (frame != nullptr && !placements.empty() && s.coarseW == frameW && s.coarseH == frameH && !s.art.empty()) {
        const text::Placement& p = placements.front();
        const bool whole = p.frame.right - p.frame.left == frameW && p.frame.bottom - p.frame.top == frameH;
        Rect area;
        if (whole) {
            area = { p.x, p.y, static_cast<double>(frameW) * p.sx, static_cast<double>(frameH) * p.sy };
        } else {
            const double world = present::WindowScale();
            area.w = frameW * world;
            area.h = frameH * world;
            area.x = p.x + (p.frame.right - p.frame.left) * p.sx / 2.0 - area.w / 2.0;
            area.y = p.y + (p.frame.bottom - p.frame.top) * p.sy / 2.0 - area.h / 2.0;
        }
        const int left = std::clamp(static_cast<int>(std::lround(area.x)), 0, w);
        const int right = std::clamp(static_cast<int>(std::lround(area.x + area.w)), 0, w);
        const int top = std::clamp(static_cast<int>(std::lround(area.y)), 0, h);
        const int bottom = std::clamp(static_cast<int>(std::lround(area.y + area.h)), 0, h);
        const std::shared_ptr<Reel> reel = Running();
        const std::shared_ptr<const movie::Picture> picture = reel ? reel->At(Reel::Clock::now()) : nullptr;
        if (s.fineW != w || s.fineH != h || !(s.fineArt == area) || s.finePicture != picture) {
            if (s.fineW != w || s.fineH != h || !(s.fineArt == area))
                s.fine.assign(static_cast<size_t>(w) * static_cast<size_t>(h), 0u);
            s.fineW = w;
            s.fineH = h;
            s.fineArt = area;
            s.finePicture = picture;
            if (picture)
                Fill(s.fine, w, area, left, right, top, bottom, picture->pixels.data(), picture->width, picture->height);
            else
                Fill(s.fine, w, area, left, right, top, bottom, s.art.data(), s.width, s.height);
        }
        // The frame column each output column shows; -1 beside the region.
        s.columns.assign(static_cast<size_t>(w), -1);
        for (int x = left; x < right; x++) {
            const LONG fx = p.frame.left + static_cast<LONG>(std::floor((static_cast<float>(x) + 0.5f - p.x) / p.sx));
            if (Inside(p.frame, fx, p.frame.top))
                s.columns[static_cast<size_t>(x)] = static_cast<int>(fx);
        }
        int64_t covered = 0;
        for (int y = top; y < bottom; y++) {
            const size_t row = static_cast<size_t>(y) * static_cast<size_t>(w);
            const LONG fy = p.frame.top + static_cast<LONG>(std::floor((static_cast<float>(y) + 0.5f - p.y) / p.sy));
            const bool beside = !Inside(p.frame, p.frame.left, fy);
            const uint32_t* const shown = beside ? nullptr : frame + static_cast<size_t>(fy) * static_cast<size_t>(pitchPixels);
            const uint32_t* const drawn = beside ? nullptr : s.coarse.data() + static_cast<size_t>(fy) * static_cast<size_t>(frameW);
            for (int x = left; x < right; x++) {
                const int fx = s.columns[static_cast<size_t>(x)];
                if (beside || fx < 0 || (shown[fx] & kRgb) == drawn[fx])
                    o.pixels[row + static_cast<size_t>(x)] = s.fine[row + static_cast<size_t>(x)];
                else
                    covered++;
            }
        }
        // The narrator's text moves, but not a twentieth of the screen at once.
        const int64_t all = static_cast<int64_t>(right - left) * (bottom - top);
        if (s.covered >= 0 && std::abs(covered - s.covered) > all / 20) {
            s.uneven = true;
            if (!std::exchange(s.unevenSaid, true))
                std::fprintf(stderr, "chapter picture: %d%% of it was covered, then %d%%; drawn again\n", static_cast<int>(s.covered * 100 / all), static_cast<int>(covered * 100 / all));
        }
        s.covered = covered;
    }

    if (text != nullptr && !text->empty && text->width == w && text->height == h) {
        for (LONG y = textDrawn.top; y < textDrawn.bottom; y++) {
            const size_t row = static_cast<size_t>(y) * static_cast<size_t>(w);
            for (LONG x = textDrawn.left; x < textDrawn.right; x++) {
                const uint32_t t = text->pixels[row + static_cast<size_t>(x)];
                if (t != 0)
                    o.pixels[row + static_cast<size_t>(x)] = text::Over(t, o.pixels[row + static_cast<size_t>(x)]);
            }
        }
    }
    return o;
}

}
