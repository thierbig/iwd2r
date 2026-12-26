#define NOMINMAX
#include "platform/backdrop.h"

#include "platform/png.h"
#include "platform/present.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <filesystem>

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
        // The output's, the same way.
        std::vector<uint32_t> fine;
        int fineW = 0;
        int fineH = 0;
        Rect fineArt;
        std::vector<int> columns;
        text::Overlay overlay;
    };

    State& S()
    {
        static State state;
        return state;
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

    bool Inside(const RECT& r, LONG x, LONG y) { return x >= r.left && x < r.right && y >= r.top && y < r.bottom; }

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
    Hide();
    s.name = wanted;
    std::error_code failed;
    for (std::filesystem::directory_iterator at(std::filesystem::path(s.folder) / "chapters", failed), end; !failed && at != end; at.increment(failed)) {
        if (Upper(at->path().filename().string()) != wanted + ".PNG")
            continue;
        if (!ReadPng(at->path().string().c_str(), &s.art, &s.width, &s.height)) {
            s.art.clear();
            std::fprintf(stderr, "iwd2r: HD Pack: %s is not an 8-bit RGB PNG\n", at->path().string().c_str());
        }
        break;
    }
    return !s.art.empty();
}

void Hide()
{
    State& s = S();
    s.name.clear();
    s.art.clear();
    s.coarse.clear();
    s.coarseW = 0;
    s.fine.clear();
    s.fineW = 0;
}

bool Shown() { return !S().art.empty(); }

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
    if (s.coarseW == width && s.coarseH == height && s.coarseArt == area)
        return s.coarse;
    s.coarseW = width;
    s.coarseH = height;
    s.coarseArt = area;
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
        if (s.fineW != w || s.fineH != h || !(s.fineArt == area)) {
            s.fineW = w;
            s.fineH = h;
            s.fineArt = area;
            s.fine.assign(static_cast<size_t>(w) * static_cast<size_t>(h), 0u);
            for (int y = top; y < bottom; y++)
                for (int x = left; x < right; x++)
                    s.fine[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)] = 0xFF000000u | At(s, area, (x + 0.5 - area.x) / area.w, (y + 0.5 - area.y) / area.h);
        }
        // The frame column each output column shows; -1 beside the region.
        s.columns.assign(static_cast<size_t>(w), -1);
        for (int x = left; x < right; x++) {
            const LONG fx = p.frame.left + static_cast<LONG>(std::floor((static_cast<float>(x) + 0.5f - p.x) / p.sx));
            if (Inside(p.frame, fx, p.frame.top))
                s.columns[static_cast<size_t>(x)] = static_cast<int>(fx);
        }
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
            }
        }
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
