#define NOMINMAX
#include "platform/world_view.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <mutex>
#include <utility>

#include "platform/classic_look.h"
#include "platform/frame_times.h"
#include "platform/map_layer.h"
#include "platform/parallel.h"
#include "platform/pixel_rows.h"
#include "platform/present.h"
#include "platform/present_backend.h"
#include "platform/sprite_layer.h"
#include "platform/ui_layer.h"
#include "platform/ui_pack.h"

namespace platform::world_view {

namespace {

    const uint32_t kRgb = 0x00FFFFFF;
    // A picture this much smaller than what the output shows of it looks as
    // the finer one does.
    const double kRoom = 1.3;
    // SDL's sharp filter (the classic presenter) keeps a little more, and a
    // large picture costs that presenter more.
    const double kRoomClassic = 1.45;

    // A view and the small copy of it in the frame, row by row.
    struct Kept {
        View view;
        std::vector<uint32_t> copy;
    };

    std::mutex g_mutex; // a movie's frames flip on the engine's AI thread
    std::shared_ptr<Kept> g_put;
    std::shared_ptr<Kept> g_shown;
    std::shared_ptr<Kept> g_spare;
    std::atomic<double> g_scale { 1.0 };
    std::atomic<double> g_room { kRoom };

    // For the presenting thread only.
    text::Overlay g_over; // what lies over the world, the output's size
    RECT g_overDrawn = {};

    bool IsEmpty(const RECT& r) { return r.right <= r.left || r.bottom <= r.top; }

    RECT Cut(const RECT& a, const RECT& b)
    {
        return { std::max(a.left, b.left), std::max(a.top, b.top), std::min(a.right, b.right), std::min(a.bottom, b.bottom) };
    }

    void Grow(RECT* r, const RECT& add)
    {
        if (IsEmpty(add))
            return;
        *r = IsEmpty(*r) ? add : RECT { std::min(r->left, add.left), std::min(r->top, add.top), std::max(r->right, add.right), std::max(r->bottom, add.bottom) };
    }

    // The parts of the rectangles that hole does not cover.
    std::vector<RECT> Without(const std::vector<RECT>& rects, const RECT& hole)
    {
        std::vector<RECT> out;
        for (const RECT& r : rects) {
            const RECT h = Cut(r, hole);
            if (IsEmpty(h)) {
                out.push_back(r);
                continue;
            }
            for (const RECT& part : { RECT { r.left, r.top, r.right, h.top }, RECT { r.left, h.bottom, r.right, r.bottom },
                     RECT { r.left, h.top, h.left, h.bottom }, RECT { h.right, h.top, r.right, h.bottom } }) {
                if (!IsEmpty(part))
                    out.push_back(part);
            }
        }
        return out;
    }

    RECT OnOutput(const text::Placement& p, const RECT& r)
    {
        return { static_cast<LONG>(std::lround(p.x + static_cast<float>(r.left - p.frame.left) * p.sx)),
            static_cast<LONG>(std::lround(p.y + static_cast<float>(r.top - p.frame.top) * p.sy)),
            static_cast<LONG>(std::lround(p.x + static_cast<float>(r.right - p.frame.left) * p.sx)),
            static_cast<LONG>(std::lround(p.y + static_cast<float>(r.bottom - p.frame.top) * p.sy)) };
    }

    std::shared_ptr<Kept> ShownKept()
    {
        const std::lock_guard<std::mutex> lock(g_mutex);
        return g_shown;
    }

    bool LayersOn() { return (sprites::Enabled() || map_layer::Enabled()) && sprites::WorldLayer().Factor() > 1; }

    // How many pixels a world pixel gets along each axis of the picture, of
    // the layers' factor: as few as show all the output has room for at s
    // output pixels per world pixel.
    int Detail(int factor, double s)
    {
        int detail = factor;
        while (detail > 1 && s < g_room * (detail / 2))
            detail /= 2;
        return detail;
    }

    // The same without its colours, but for the pixels that keep them.
    void Grey(const View& view, int f, bool layers, uint32_t* out, int pitch)
    {
        const int w = (view.part.right - view.part.left) * f;
        const int h = (view.part.bottom - view.part.top) * f;
        // Out of memory that is only good for writing.
        static std::vector<uint32_t> finer; // the presenting thread's
        const auto at = [&](int y) { return view.world + static_cast<ptrdiff_t>(view.part.top + y) * view.pitch + view.part.left; };
        if (layers) {
            finer.resize(static_cast<size_t>(w) * static_cast<size_t>(h));
            sprites::WorldLayer().Picture(view.world, view.width, view.height, view.pitch, view.part, f, finer.data(), w);
        } else {
            finer.resize(static_cast<size_t>(w));
        }
        const int bands = std::clamp(parallel::Width(), 1, 8);
        if (layers || f == 1) {
            parallel::For(bands, [&](int band) {
                for (int y = h * band / bands; y < h * (band + 1) / bands; y++)
                    grey_pause::Fill(layers ? finer.data() + static_cast<ptrdiff_t>(y) * w : at(y), static_cast<size_t>(w), view.grey->grey, out + static_cast<ptrdiff_t>(y) * pitch);
            });
        } else {
            for (int y = 0; y < h; y++) {
                if (y % f == 0) {
                    for (int x = 0; x < w / f; x++)
                        std::fill_n(finer.data() + static_cast<ptrdiff_t>(x) * f, f, at(y / f)[x]);
                }
                grey_pause::Fill(finer.data(), static_cast<size_t>(w), view.grey->grey, out + static_cast<ptrdiff_t>(y) * pitch);
            }
        }
        for (const uint32_t kept : view.grey->kept) {
            const int x = static_cast<int>(kept) % view.grey->width - view.part.left;
            const int y = static_cast<int>(kept) / view.grey->width - view.part.top;
            if (x < 0 || y < 0 || x >= w / f || y >= h / f)
                continue;
            for (int row = y * f; row < (y + 1) * f; row++) {
                const uint32_t* const from = layers ? finer.data() + static_cast<ptrdiff_t>(row) * w + static_cast<ptrdiff_t>(x) * f : nullptr;
                for (int i = 0; i < f; i++)
                    out[static_cast<ptrdiff_t>(row) * pitch + static_cast<ptrdiff_t>(x) * f + i] = from != nullptr ? from[i] : at(y)[x];
            }
        }
    }

    // The world f times as large, with the finer pixels of the map and the
    // creatures where they show, for the presenter.
    void Upload(present::Backend& b, const View& view, int f, bool layers)
    {
        const frame_times::Scope timed(frame_times::Part::Picture);
        const int w = view.part.right - view.part.left;
        const int h = view.part.bottom - view.part.top;
        int pitch = 0;
        uint32_t* const out = b.OpenWorld(w * f, h * f, &pitch);
        if (out == nullptr)
            return;
        if (view.grey != nullptr && !classic_look::Shown()) {
            Grey(view, f, layers, out, pitch);
            b.CloseWorld();
            return;
        }
        if (layers) {
            sprites::WorldLayer().Picture(view.world, view.width, view.height, view.pitch, view.part, f, out, pitch);
            b.CloseWorld();
            return;
        }
        for (int y = 0; y < h * f; y++) {
            const uint32_t* const from = view.world + static_cast<ptrdiff_t>(view.part.top + y / f) * view.pitch + view.part.left;
            uint32_t* const to = out + static_cast<ptrdiff_t>(y) * pitch;
            if (f == 1) {
                std::copy_n(from, w, to);
            } else {
                for (int x = 0; x < w; x++)
                    std::fill_n(to + static_cast<ptrdiff_t>(x) * f, f, from[x]);
            }
        }
        b.CloseWorld();
    }

    // The frame's pixels that are not the small copy's, as squares; those it
    // has at half brightness (the box under a text) as a shade; and over them
    // the finer pixels of what the HD pack has (the pointer, the tooltip).
    void ComposeOver(const Kept& kept, const std::vector<text::Placement>& placed, const uint32_t* frame, int width, int height, int pitch,
        int outW, int outH, const text::Overlay* over, const RECT& overDrawn)
    {
        const frame_times::Scope timed(frame_times::Part::Compose);
        const RECT whole = { 0, 0, outW, outH };
        const bool resized = g_over.width != outW || g_over.height != outH;
        if (resized) {
            g_over.width = outW;
            g_over.height = outH;
            g_over.pixels.assign(static_cast<size_t>(outW) * static_cast<size_t>(outH), 0u);
            // Far from the other overlays' versions, as the sprite layer's.
            if (g_over.version == 0)
                g_over.version = 1ull << 41;
        } else {
            for (LONG y = g_overDrawn.top; y < g_overDrawn.bottom; y++)
                std::fill_n(g_over.pixels.begin() + static_cast<ptrdiff_t>(y) * outW + g_overDrawn.left, g_overDrawn.right - g_overDrawn.left, 0u);
        }

        RECT drawn = {};
        const View& view = kept.view;
        const LONG side = view.frame.right - view.frame.left;
        std::vector<RECT> hidden;
        for (const text::Placement& q : placed) {
            if (q.ui)
                hidden.push_back(q.clip);
        }
        for (const text::Placement& p : placed) {
            if (p.ui)
                continue;
            std::vector<RECT> parts = Without({ Cut(Cut(view.frame, p.frame), { 0, 0, width, height }) }, view.panels);
            for (const RECT& floating : view.floating)
                parts = Without(parts, floating);
            if (view.marks != nullptr && !classic_look::Shown()) {
                std::vector<RECT> clips;
                for (const RECT& part : parts) {
                    const RECT clip = Cut(Cut(OnOutput(p, part), p.clip), whole);
                    if (!IsEmpty(clip))
                        clips.push_back(clip);
                }
                for (const RECT& hole : hidden)
                    clips = Without(clips, hole);
                world_marks::Draw(*view.marks, { p.x + (view.frame.left - p.frame.left - view.left * view.zoom) * p.sx, p.y + (view.frame.top - p.frame.top - view.top * view.zoom) * p.sy, view.zoom * p.sx, view.zoom * p.sy, p.sy }, clips, &g_over, &drawn);
            }
            for (const RECT& part : parts) {
                for (LONG y = part.top; y < part.bottom; y++) {
                    const uint32_t* const is = frame + static_cast<ptrdiff_t>(y) * pitch;
                    const uint32_t* const was = kept.copy.data() + static_cast<ptrdiff_t>(y - view.frame.top) * side - view.frame.left;
                    for (LONG x = part.left; x < part.right; x++) {
                        // Nearly all of it is the copy still: 16 at a time.
                        for (uint32_t other = 0; x + 16 <= part.right; x += 16) {
                            for (LONG i = x; i < x + 16; i++)
                                other |= is[i] ^ was[i];
                            if ((other & kRgb) != 0)
                                break;
                        }
                        if (x == part.right)
                            break;
                        const uint32_t now = is[x] & kRgb;
                        if (now == was[x])
                            continue;
                        const RECT box = Cut(Cut(OnOutput(p, { x, y, x + 1, y + 1 }), p.clip), whole);
                        if (IsEmpty(box) || std::any_of(hidden.begin(), hidden.end(), [&box](const RECT& r) { return !IsEmpty(Cut(r, box)); }))
                            continue;
                        const uint32_t colour = now == (was[x] >> 1 & 0x007F7F7F) ? 0x80000000u : 0xFF000000u | now;
                        for (LONG oy = box.top; oy < box.bottom; oy++)
                            std::fill_n(g_over.pixels.begin() + static_cast<ptrdiff_t>(oy) * outW + box.left, box.right - box.left, colour);
                        Grow(&drawn, box);
                    }
                }
                if (ui_pack::Available() && !classic_look::Shown())
                    ui_layer::Frame().DrawOver(frame, width, height, pitch, kept.copy, view.frame, part, p, hidden, g_over, &drawn);
            }
        }

        if (over != nullptr && !over->empty && over->width == outW && over->height == outH) {
            for (LONG y = overDrawn.top; y < overDrawn.bottom; y++) {
                const ptrdiff_t at = static_cast<ptrdiff_t>(y) * outW + overDrawn.left;
                if (overDrawn.left < overDrawn.right)
                    pixel_rows::LayOver(g_over.pixels.data() + at, over->pixels.data() + at, static_cast<size_t>(overDrawn.right - overDrawn.left));
            }
            Grow(&drawn, overDrawn);
        }

        g_over.dirty = resized ? whole : drawn;
        Grow(&g_over.dirty, g_overDrawn);
        g_overDrawn = drawn;
        g_over.empty = IsEmpty(drawn);
        g_over.version++;
    }

    bool Whole(double v) { return std::fabs(v - std::round(v)) < 1e-4; }

}

bool Coarse(double zoom)
{
    return !classic_look::Drawn() && LayersOn() && Detail(sprites::WorldLayer().Factor(), zoom * OutputScale()) == 1;
}

double Snapped(double left, double zoom, double s)
{
    const double step = zoom * s;
    return std::round(left * step) / step;
}

void Put(const View& view, uint32_t* frame, int pitch)
{
    const frame_times::Scope timed(frame_times::Part::Put);
    const int w = view.frame.right - view.frame.left;
    const int h = view.frame.bottom - view.frame.top;
    if (w <= 0 || h <= 0 || view.world == nullptr)
        return;
    std::shared_ptr<Kept> kept;
    {
        const std::lock_guard<std::mutex> lock(g_mutex);
        kept = g_spare && g_spare.use_count() == 1 ? std::move(g_spare) : std::make_shared<Kept>();
        g_spare = nullptr;
    }
    kept->view = view;
    kept->copy.resize(static_cast<size_t>(w) * static_cast<size_t>(h));
    std::vector<int> columns(static_cast<size_t>(w));
    for (int x = 0; x < w; x++)
        columns[static_cast<size_t>(x)] = std::clamp(static_cast<int>(std::floor(view.left + (x + 0.5) / view.zoom)), 0, view.width - 1);
    for (int y = 0; y < h; y++) {
        const int row = std::clamp(static_cast<int>(std::floor(view.top + (y + 0.5) / view.zoom)), 0, view.height - 1);
        const uint32_t* const from = view.world + static_cast<ptrdiff_t>(row) * view.pitch;
        uint32_t* const copy = kept->copy.data() + static_cast<ptrdiff_t>(y) * w;
        for (int x = 0; x < w; x++)
            copy[x] = from[columns[static_cast<size_t>(x)]] & kRgb;
        std::copy_n(copy, w, frame + static_cast<ptrdiff_t>(view.frame.top + y) * pitch + view.frame.left);
    }
    const std::lock_guard<std::mutex> lock(g_mutex);
    g_put = std::move(kept);
}

void Clear()
{
    const std::lock_guard<std::mutex> lock(g_mutex);
    g_put = nullptr;
    g_shown = nullptr;
}

double OutputScale() { return g_scale; }

void SetOutputScale(double s) { g_scale = s; }

void NewFrame()
{
    const std::lock_guard<std::mutex> lock(g_mutex);
    if (g_shown)
        g_spare = std::move(g_shown);
    g_shown = std::move(g_put);
    g_put = nullptr;
}

std::shared_ptr<const View> Shown()
{
    const std::shared_ptr<Kept> kept = ShownKept();
    return kept ? std::shared_ptr<const View>(kept, &kept->view) : nullptr;
}

void Draw(present::Backend& b, const View& view, const uint32_t* frame, int width, int height, int pitch, const text::Overlay* over, const RECT& overDrawn)
{
    const std::shared_ptr<Kept> kept = ShownKept();
    int ow = 0;
    int oh = 0;
    if (!kept || &kept->view != &view || !b.OutputSize(&ow, &oh))
        return;
    const std::vector<text::Placement> placed = b.placed;
    const auto world = std::find_if(placed.begin(), placed.end(), [](const text::Placement& p) { return !p.ui; });
    if (world == placed.end())
        return;

    const double sx = view.zoom * world->sx;
    const double sy = view.zoom * world->sy;
    const bool even = Whole(sx) && Whole(sy);
    const bool layers = !view.direct && !classic_look::Shown() && LayersOn();
    // The classic presenter has no sharp filter: twice as large and then
    // smoothed looks the same.
    const bool classic = !b.Filters();
    g_room = classic ? kRoomClassic : kRoom;
    int f = 1;
    if (layers)
        f = Detail(sprites::WorldLayer().Factor(), std::max(sx, sy));
    else if (sx > 1.0001 && classic && !even && !view.direct)
        f = 2;
    present::Filter filter = b.chosen == present::Filter::Smooth ? present::Filter::Smooth : b.chosen == present::Filter::Nearest && even ? present::Filter::Nearest
                                                                                                                                          : present::Filter::Sharp;
    const LONG pw = view.part.right - view.part.left;
    const LONG ph = view.part.bottom - view.part.top;
    Upload(b, view, f, layers);
    if (f > 1 || layers)
        filter = present::Filter::Smooth;
    if (view.direct)
        filter = b.chosen == present::Filter::Smooth ? present::Filter::Smooth : present::Filter::Sharp;
    if (std::fabs(sx / f - 1) < 1e-4 && std::fabs(sy / f - 1) < 1e-4)
        filter = present::Filter::Nearest;
    if (view.light != nullptr && !classic_look::Shown()) {
        const frame_times::Scope timed(frame_times::Part::Light);
        static lighting::Map map; // the presenting thread's
        lighting::Draw(*view.light, view.part, &map);
        if (view.grey != nullptr)
            grey_pause::Fill(view.grey->grey, &map);
        b.LightWorld(map, f);
    }

    for (const text::Placement& p : placed) {
        const RECT part = Cut(view.frame, p.frame);
        if (p.ui || IsEmpty(part))
            continue;
        std::vector<RECT> clips = Without({ Cut(OnOutput(p, part), p.clip) }, OnOutput(p, view.panels));
        for (const RECT& floating : view.floating)
            clips = Without(clips, OnOutput(p, floating));
        for (const text::Placement& q : placed) {
            if (q.ui)
                clips = Without(clips, q.clip);
        }
        const double x = p.x + (view.frame.left - p.frame.left) * p.sx - (view.left - view.part.left) * view.zoom * p.sx;
        const double y = p.y + (view.frame.top - p.frame.top) * p.sy - (view.top - view.part.top) * view.zoom * p.sy;
        for (const RECT& clip : clips)
            b.DrawWorld({ static_cast<float>(x), static_cast<float>(y), static_cast<float>(pw * view.zoom * p.sx), static_cast<float>(ph * view.zoom * p.sy) }, clip, filter);
    }

    ComposeOver(*kept, placed, frame, width, height, pitch, ow, oh, over, overDrawn);
    b.DrawText(g_over);
}

}
