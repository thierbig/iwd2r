// The fast paths of the HD world view against the plain way of doing the same:
// not one pixel may differ. The references are the first versions of
// creature_pack's Fine, Coarse and Visible, map_layer's Lay and the text
// layer's search, written out here.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/creature_pack.h"
#include "platform/map_layer.h"
#include "platform/pixel_rows.h"
#include "platform/smooth_line.h"
#include "platform/sprite_layer.h"
#include "platform/text_layer.h"
#include "platform/text_overlay.h"

#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <map>
#include <memory>
#include <random>

namespace pack = platform::creature_pack;
namespace rows = platform::pixel_rows;
namespace map = platform::map_layer;
namespace text = platform::text;
using platform::sprites::Layer;

namespace platform::creature_pack {
static bool operator==(const Paint& a, const Paint& b) { return a.keep == b.keep && a.r == b.r && a.g == b.g && a.b == b.b; }
}

namespace {

const uint32_t kRgb = 0x00FFFFFF;

struct Dice {
    std::mt19937 engine { 20261227 };
    uint32_t operator()(uint32_t below) { return static_cast<uint32_t>(engine() % below); }
    uint32_t Colour() { return static_cast<uint32_t>(engine()); }
    bool Often(uint32_t percent) { return (*this)(100) < percent; }
};

// --- the plain way

void PutPlain(pack::Paint* p, const pack::Cell& c, uint8_t transparent, uint8_t index)
{
    const uint32_t under = c.blend == pack::Blend::Translucent ? static_cast<uint32_t>(std::clamp(c.trans, 0, 256)) : 0u;
    const uint32_t rgb = c.palette[index] & kRgb;
    if (index == transparent)
        return;
    if (c.blend == pack::Blend::ClearShadow && index == 1) {
        *p = { static_cast<uint16_t>(p->keep / 2), static_cast<uint16_t>(p->r / 2), static_cast<uint16_t>(p->g / 2), static_cast<uint16_t>(p->b / 2) };
        return;
    }
    if (rgb == (c.key & kRgb)) {
        *p = pack::Paint {};
        return;
    }
    const auto mix = [under](uint32_t old, uint32_t channel) { return static_cast<uint16_t>(std::min<uint32_t>(65535u, channel * (256 - under) + old * under / 256)); };
    *p = { static_cast<uint16_t>(p->keep * under / 256), mix(p->r, rgb >> 16 & 0xFF), mix(p->g, rgb >> 8 & 0xFF), mix(p->b, rgb & 0xFF) };
}

std::vector<pack::Paint> FinePlain(const std::vector<pack::Cell>& cells, bool original, int factor, const pack::Place& at)
{
    int scale = factor;
    for (const pack::Cell& c : cells)
        scale = std::max(scale, original ? 1 : c.scale);
    const int n = scale / factor;
    const int w = at.width * scale;
    const int h = at.height * scale;
    std::vector<pack::Paint> all(static_cast<size_t>(w * h));
    for (const pack::Cell& c : cells) {
        const int up = original ? 1 : scale / c.scale;
        const int fw = original ? c.frame.width1 : c.frame.width;
        const int fh = original ? c.frame.height1 : c.frame.height;
        const int x0 = (c.x - at.left) * scale - (original ? c.frame.centerX1 : c.frame.centerX) * up;
        const int y0 = (c.y - at.top) * scale - (original ? c.frame.centerY1 : c.frame.centerY) * up;
        for (int y = std::max(0, y0); y < std::min(h, y0 + fh * up); y++) {
            for (int x = std::max(0, x0); x < std::min(w, x0 + fw * up); x++) {
                const size_t i = static_cast<size_t>((y - y0) / up * fw + (x - x0) / up);
                pack::Paint& p = all[static_cast<size_t>(y * w + x)];
                if (original || !c.mixed) {
                    PutPlain(&p, c, original ? c.transparent : c.packTransparent, original ? c.original[i] : (*c.pixels)[i]);
                    continue;
                }
                const size_t plane = static_cast<size_t>(fw * fh);
                const uint32_t mix = (*c.pixels)[i + 2 * plane];
                const uint32_t share = mix & 15;
                const uint32_t cover = mix >> 4;
                pack::Paint a = p;
                pack::Paint b = p;
                PutPlain(&a, c, c.packTransparent, (*c.pixels)[i]);
                PutPlain(&b, c, c.packTransparent, (*c.pixels)[i + plane]);
                const auto blend = [&](uint32_t under, uint32_t first, uint32_t second) {
                    return static_cast<uint16_t>((under * (225 - cover * 15) + first * cover * (15 - share) + second * cover * share) / 225);
                };
                p = { blend(p.keep, a.keep, b.keep), blend(p.r, a.r, b.r), blend(p.g, a.g, b.g), blend(p.b, a.b, b.b) };
            }
        }
    }
    const int outW = w / n;
    const int outH = h / n;
    std::vector<pack::Paint> out(static_cast<size_t>(outW * outH));
    for (int y = 0; y < outH; y++) {
        pack::Paint* const row = out.data() + (at.mirrorY ? outH - 1 - y : y) * outW;
        rows::plain::Average(row, all.data() + y * n * w, static_cast<size_t>(w), n, static_cast<size_t>(outW));
        if (at.mirrorX)
            std::reverse(row, row + outW);
    }
    return out;
}

std::vector<uint8_t> VisiblePlain(const std::vector<pack::Paint>& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width)
{
    const uint8_t unknown = 0xFF;
    const size_t count = coarse.size();
    const size_t w = static_cast<size_t>(width);
    std::vector<uint8_t> out(count);
    rows::Found found;
    rows::plain::Compare(coarse.data(), before.data(), after.data(), count, out.data(), &found);
    if (found.drawn == 0 && found.other == 0)
        return std::vector<uint8_t>(count, 0);
    if (found.other * 4 > found.drawn)
        return {};
    std::vector<size_t> queue;
    for (size_t i = 0; i < count; i++) {
        if (out[i] < 2)
            queue.push_back(i);
    }
    const std::vector<uint8_t> seen = out;
    for (const size_t i : queue) {
        const size_t x = i % w;
        if (x == 0 || x + 1 == w || i < w || i + w >= count)
            continue;
        const auto is = [&seen](size_t at, int what) { return seen[at] == what ? 1 : 0; };
        const int opposite = 1 - seen[i];
        if (is(i - 1, opposite) + is(i + 1, opposite) + is(i - w, opposite) + is(i + w, opposite) >= 3
            && is(i - w - 1, seen[i]) + is(i - w + 1, seen[i]) + is(i + w - 1, seen[i]) + is(i + w + 1, seen[i]) >= 2)
            out[i] = 3;
    }
    for (size_t at = 0; at < queue.size(); at++) {
        const size_t i = queue[at];
        const auto reach = [&](bool inside, size_t to) {
            if (inside && out[to] == unknown) {
                out[to] = out[i];
                queue.push_back(to);
            }
        };
        reach(i % w > 0, i - 1);
        reach(i % w + 1 < w, i + 1);
        reach(i >= w, i - w);
        reach(i + w < count, i + w);
    }
    std::replace(out.begin(), out.end(), unknown, uint8_t { 2 });
    return out;
}

// --- something to draw

pack::Cell RandomCell(Dice& dice)
{
    pack::Cell c;
    c.x = static_cast<int>(dice(20)) + 10;
    c.y = static_cast<int>(dice(20)) + 10;
    c.scale = dice.Often(50) ? 2 : 4;
    c.mixed = c.scale == 2 || dice.Often(70);
    pack::Frame& f = c.frame;
    f.width1 = static_cast<int>(dice(40)) + 1;
    f.height1 = static_cast<int>(dice(30)) + 1;
    f.centerX1 = static_cast<int>(dice(30));
    f.centerY1 = static_cast<int>(dice(30));
    // Not always the size of the original, nor where it is.
    f.width = f.width1 * c.scale + static_cast<int>(dice(5));
    f.height = f.height1 * c.scale + static_cast<int>(dice(5));
    f.centerX = f.centerX1 * c.scale + static_cast<int>(dice(5));
    f.centerY = f.centerY1 * c.scale + static_cast<int>(dice(5));
    c.transparent = static_cast<uint8_t>(dice(2) * 7);
    c.packTransparent = c.transparent;
    for (int i = 0; i < f.width1 * f.height1; i++)
        c.original.push_back(dice.Often(40) ? c.transparent : static_cast<uint8_t>(dice(9)));
    std::vector<uint8_t> pixels(static_cast<size_t>(f.width * f.height) * (c.mixed ? 3 : 1));
    const size_t plane = static_cast<size_t>(f.width * f.height);
    for (size_t i = 0; i < plane; i++) {
        const bool edge = i / 40 % 3 == 0; // runs, as in a picture
        pixels[i] = edge ? c.packTransparent : static_cast<uint8_t>(dice(dice.Often(50) ? 256 : 4));
        if (c.mixed) {
            pixels[i + plane] = static_cast<uint8_t>(dice(256));
            pixels[i + 2 * plane] = static_cast<uint8_t>(edge ? dice(16) : dice.Often(40) ? 0xF0
                                                                                          : dice(256));
        }
    }
    c.pixels = std::make_shared<const std::vector<uint8_t>>(std::move(pixels));
    for (int i = 0; i < 256; i++)
        c.palette.push_back(dice.Colour());
    c.palette[3] = 0xFFFFFFFFu;
    c.key = 0x0000FF00;
    c.palette[5] = 0xFF00FF00u;
    c.blend = static_cast<pack::Blend>(dice(3));
    c.trans = static_cast<int>(dice(257));
    return c;
}

}

TEST_CASE("The rows of the HD world view are those of the plain loops", "[pixel_rows]")
{
    Dice dice;
    for (int round = 0; round < 400; round++) {
        const size_t count = dice(70);
        CAPTURE(round, count);
        std::vector<pack::Paint> paints(4 * 4 * 70 + 8);
        for (pack::Paint& p : paints) {
            if (dice.Often(70))
                p = { static_cast<uint16_t>(dice(257)), static_cast<uint16_t>(dice(65536)), static_cast<uint16_t>(dice(65536)), static_cast<uint16_t>(dice.Often(20) ? 65535 : dice(65536)) };
        }
        std::vector<uint32_t> before(count);
        std::vector<uint32_t> after(count);
        std::vector<uint32_t> want(count);
        std::vector<uint8_t> bytes(count);
        for (size_t i = 0; i < count; i++) {
            before[i] = dice.Colour();
            after[i] = dice.Often(30) ? before[i] ^ (dice.Often(50) ? 0x55000000u : 0u) : dice.Often(50) ? paints[i].Over(before[i] & kRgb) + dice(5) * 0x010001u
                                                                                                         : dice.Colour();
            want[i] = dice.Often(60) ? after[i] & kRgb : dice.Colour() & kRgb;
            bytes[i] = static_cast<uint8_t>(dice.Often(50) ? dice(6) : dice(256));
        }
        std::vector<uint32_t> a = after;
        std::vector<uint32_t> b = after;
        rows::Take(a.data(), want.data(), before.data(), count);
        rows::plain::Take(b.data(), want.data(), before.data(), count);
        REQUIRE((a == b));
        const uint32_t top = dice.Often(50) ? 0xFF000000u : 0u;
        rows::Darken(a.data(), before.data(), bytes.data(), count, top);
        rows::plain::Darken(b.data(), before.data(), bytes.data(), count, top);
        REQUIRE((a == b));
        a = b = after;
        rows::PaintOver(paints.data(), before.data(), bytes.data(), count, a.data());
        rows::plain::PaintOver(paints.data(), before.data(), bytes.data(), count, b.data());
        REQUIRE((a == b));
        for (const int n : { 2, 4 }) {
            uint32_t one[16];
            uint32_t two[16];
            for (size_t i = 0; i < 16; i++)
                one[i] = two[i] = dice.Colour();
            const bool half = dice.Often(50);
            rows::PaintBlock(one, paints.data() + round % 40, 9, n, half);
            rows::plain::PaintBlock(two, paints.data() + round % 40, 9, n, half);
            REQUIRE(std::equal(one, one + n * n, two));
            for (int all = 0; all < 3; all++) {
                std::vector<pack::Paint> some(4 * 9);
                for (pack::Paint& p : some)
                    p.keep = static_cast<uint16_t>(all == 0 || dice.Often(97) ? 256 * (all != 1) : dice(257));
                bool nothing = true;
                bool hide = true;
                for (int i = 0; i < n * n; i++) {
                    nothing = nothing && some[static_cast<size_t>(i / n * 9 + i % n)].Nothing();
                    hide = hide && some[static_cast<size_t>(i / n * 9 + i % n)].keep == 0;
                }
                REQUIRE(rows::AllNothing(some.data(), 9, n) == nothing);
                REQUIRE(rows::AllHide(some.data(), 9, n) == hide);
            }
        }
        std::vector<uint32_t> over(count);
        for (uint32_t& c : over)
            c = dice.Often(40) ? 0u : dice.Often(60) ? 0xFF000000u | dice.Colour()
                                                     : 0x40000000u | (dice.Colour() & 0x003F3F3F);
        rows::LayOver(a.data(), over.data(), count);
        rows::plain::LayOver(b.data(), over.data(), count);
        REQUIRE((a == b));
        std::vector<uint8_t> seenA(count);
        std::vector<uint8_t> seenB(count);
        rows::Found foundA;
        rows::Found foundB;
        rows::Compare(paints.data(), before.data(), after.data(), count, seenA.data(), &foundA);
        rows::plain::Compare(paints.data(), before.data(), after.data(), count, seenB.data(), &foundB);
        REQUIRE((seenA == seenB));
        REQUIRE((foundA.drawn == foundB.drawn && foundA.shown == foundB.shown && foundA.other == foundB.other));
        for (const int n : { 1, 2, 4 }) {
            std::vector<pack::Paint> one(70);
            std::vector<pack::Paint> two(70);
            rows::Average(one.data(), paints.data(), 70, n, count / static_cast<size_t>(n));
            rows::plain::Average(two.data(), paints.data(), 70, n, count / static_cast<size_t>(n));
            REQUIRE((one == two));
        }
        REQUIRE(rows::Alike(after.data(), want.data(), std::min<size_t>(count, 32)) == rows::plain::Alike(after.data(), want.data(), std::min<size_t>(count, 32)));
        std::fill_n(bytes.begin(), count / 2, uint8_t { 15 });
        REQUIRE(rows::Below16(bytes.data(), count) == rows::plain::Below16(bytes.data(), count));
    }
}

TEST_CASE("A creature is painted as the plain way paints it", "[pixel_rows][creature_pack]")
{
    Dice dice;
    int some = 0;
    int spread = 0;
    for (int round = 0; round < 300; round++) {
        CAPTURE(round);
        std::vector<pack::Cell> cells;
        for (uint32_t i = 0; i < 1 + dice(3); i++)
            cells.push_back(RandomCell(dice));
        const int factor = 1 << dice(3);
        const pack::Place at { static_cast<int>(dice(12)), static_cast<int>(dice(12)), static_cast<int>(dice(50)) + 2, static_cast<int>(dice(40)) + 2, dice.Often(50), dice.Often(50) };
        const std::vector<pack::Paint> coarse = FinePlain(cells, true, 1, at);
        const std::vector<pack::Paint> fine = FinePlain(cells, false, factor, at);
        const size_t count = coarse.size();
        const auto same = [](const pack::Paints& have, const std::vector<pack::Paint>& want) {
            for (size_t i = 0; i < want.size(); i++) {
                const size_t w = static_cast<size_t>(have.width);
                const pack::Paints::Span& span = have.rows[i / w];
                const bool in = static_cast<int>(i % w) >= span.from && static_cast<int>(i % w) < span.to;
                if (!(have.at[i] == want[i]) || (!in && !want[i].Nothing()))
                    return false;
            }
            return true;
        };

        // The second time it comes from what was kept, and is no other's.
        std::vector<pack::Cell> mine = cells;
        pack::Painted* const first = &pack::KeepPainted(mine, at);
        REQUIRE(same(first->CoarseOnes(), coarse));
        REQUIRE(same(first->FineOnes(factor), fine));
        std::vector<pack::Cell> other = cells;
        other[0].palette[other[0].original[0]] ^= 0x010101;
        REQUIRE(same(pack::KeepPainted(other, at).CoarseOnes(), FinePlain([&] { auto c = cells; c[0].palette[c[0].original[0]] ^= 0x010101; return c; }(), true, 1, at)));
        mine = cells;
        pack::Painted& painted = pack::KeepPainted(mine, at);
        REQUIRE(&painted == first);
        REQUIRE(same(painted.CoarseOnes(), coarse));
        REQUIRE(same(painted.FineOnes(factor), fine));

        // The ground, and what the engine made of it: a wall takes a part, all
        // or every other pixel, and a few have some other colour.
        std::vector<uint32_t> before(count);
        std::vector<uint32_t> after(count);
        const int wall = static_cast<int>(dice(static_cast<uint32_t>(at.width)));
        const uint32_t kind = dice(4);
        for (size_t i = 0; i < count; i++) {
            const int x = static_cast<int>(i) % at.width;
            const int y = static_cast<int>(i) / at.width;
            before[i] = 0xFF000000u | dice.Colour();
            const bool hidden = x < wall && (kind == 1 || (kind == 2 && (x + y) % 2 == 0));
            after[i] = hidden || coarse[i].Nothing() ? before[i] : coarse[i].Over(before[i] & kRgb);
            if (kind == 3 ? dice.Often(6) : dice(500) == 0)
                after[i] = dice.Colour();
        }
        const std::vector<uint8_t> want = VisiblePlain(coarse, before, after, at.width);
        REQUIRE((pack::Visible(coarse, before, after, at.width, at.height) == want));
        std::vector<uint8_t> spans;
        REQUIRE(pack::Visible(painted.CoarseOnes(), before, after, at.width, at.height, &spans) == !want.empty());
        REQUIRE((want.empty() || spans == want));
        std::vector<uint8_t> visible;
        bool shown = false;
        const bool judged = pack::Judge(painted.CoarseOnes(), before, after, at.width, at.height, &visible, &shown);
        REQUIRE(judged == !want.empty());
        if (!judged)
            continue;
        REQUIRE(shown == std::any_of(want.begin(), want.end(), [](uint8_t v) { return v == 1 || v == 3; }));
        if (!shown)
            continue;
        some++;
        pack::Spread(painted.CoarseOnes(), painted.FineOnes(factor), factor, at.width, at.height, &visible);
        // Straight into the frame, and into the layer over a creature before it.
        if (factor == 1) {
            std::vector<uint32_t> result = after;
            Layer::AveragePainted(at.width, at.height, before, &result, visible, painted.CoarseOnes(), painted.FineOnes(1));
            std::vector<uint32_t> plain = after;
            rows::plain::PaintOver(fine.data(), before.data(), want.data(), count, plain.data());
            // The colours: the byte above them stays where nothing is painted.
            REQUIRE(std::equal(result.begin(), result.end(), plain.begin(), plain.end(), [](uint32_t a, uint32_t b) { return ((a ^ b) & kRgb) == 0; }));
            spread += plain != after ? 1 : 0;
            continue;
        }
        const RECT rect { 1, 2, 1 + at.width, 2 + at.height };
        const int frameW = at.width + 3;
        const int frameH = at.height + 4;
        std::vector<uint32_t> frame(static_cast<size_t>(frameW * frameH), 0x00102030);
        for (int y = 0; y < at.height; y++)
            std::copy_n(after.begin() + y * at.width, at.width, frame.begin() + (y + 2) * frameW + 1);
        std::vector<uint32_t> pictures[2];
        for (int way = 0; way < 2; way++) {
            Layer layer(factor);
            layer.BeginFrame();
            layer.AddPainted(frameW, frameH, rect, std::vector<uint32_t>(count, 0x00405060), before, std::vector<uint8_t>(count, 1), std::vector<pack::Paint>(count * static_cast<size_t>(factor * factor), pack::Paint { 7, 99, 256, 5000 }));
            if (way == 0)
                layer.AddPainted(frameW, frameH, rect, before, after, visible, painted.CoarseOnes(), painted.FineOnes(factor));
            else
                layer.AddPainted(frameW, frameH, rect, before, after, want, fine);
            pictures[way].resize(frame.size() * static_cast<size_t>(factor * factor));
            layer.Picture(frame.data(), frameW, frameH, frameW, { 0, 0, frameW, frameH }, factor, pictures[way].data(), frameW * factor);
        }
        REQUIRE((pictures[0] == pictures[1]));
    }
    REQUIRE(some > 60);
    REQUIRE(spread > 15);
}

TEST_CASE("A tile laid into the frame is that of the plain way", "[pixel_rows][hd_pack]")
{
    Dice dice;
    const int side = platform::area_pack::kTile;
    for (int round = 0; round < 60; round++) {
        CAPTURE(round);
        auto tile = std::make_shared<platform::area_pack::Tile>();
        tile->factor = 2;
        for (int i = 0; i < side * side * 4; i++)
            tile->pixels.push_back(dice.Colour() & kRgb);
        map::Light light;
        for (size_t i = 0; i < 256; i++) {
            light.r[i] = static_cast<uint8_t>(i * 3 / 4);
            light.g[i] = static_cast<uint8_t>(i);
            light.b[i] = static_cast<uint8_t>(i / 2 + 9);
        }
        map::Layer layer;
        layer.SetFactor(2);
        layer.BeginFrame(0, 0, light);
        const int w = 90;
        const int h = 80;
        const int x = static_cast<int>(dice(40)) - 10;
        const int y = static_cast<int>(dice(40)) - 12;
        std::vector<uint32_t> drawn(static_cast<size_t>(side * side));
        for (uint32_t& c : drawn)
            c = dice.Colour();
        std::vector<uint32_t> frame(static_cast<size_t>(w * h));
        for (int i = 0; i < w * h; i++) {
            const int tx = i % w - x;
            const int ty = i / w - y;
            const bool in = tx >= 0 && ty >= 0 && tx < side && ty < side;
            frame[static_cast<size_t>(i)] = in && dice.Often(70) ? drawn[static_cast<size_t>(ty * side + tx)] : dice.Colour();
        }
        map::Fog fog;
        const bool foggy = dice.Often(70);
        for (size_t q = 0; q < 4; q++) {
            fog.black[q] = dice.Often(20);
            fog.dots[q] = !fog.black[q] && dice.Often(60);
            fog.unexplored[q] = static_cast<uint16_t>(dice.Colour());
            fog.unseen[q] = static_cast<uint16_t>(dice.Colour());
        }
        const RECT clip { static_cast<LONG>(dice(20)), static_cast<LONG>(dice(20)), w - static_cast<LONG>(dice(30)), h - static_cast<LONG>(dice(30)) };
        std::vector<uint32_t> want = frame;
        for (LONG fy = std::max<LONG>(clip.top, y); fy < std::min<LONG>(clip.bottom, y + side); fy++) {
            for (LONG fx = std::max<LONG>(clip.left, x); fx < std::min<LONG>(clip.right, x + side); fx++) {
                const LONG tx = fx - x;
                const LONG ty = fy - y;
                uint32_t& have = want[static_cast<size_t>(fy * w + fx)];
                uint32_t mean = 0;
                for (int shift = 0; shift < 24; shift += 8) {
                    uint32_t sum = 0;
                    for (LONG i = 0; i < 4; i++)
                        sum += tile->pixels[static_cast<size_t>((ty * 2 + i / 2) * side * 2 + tx * 2 + i % 2)] >> shift & 0xFF;
                    mean |= (sum + 2) / 4 << shift;
                }
                const uint32_t lit = light.On(mean);
                const size_t q = static_cast<size_t>(ty / 32 * 2 + tx / 32);
                if (foggy && fog.dots[q])
                    have = map::Darker(lit, map::FogSquare(1, fog.unexplored[q], fog.unseen[q])[static_cast<size_t>(ty % 32 * 32 + tx % 32)]);
                else if (!(foggy && fog.black[q]) && (have & kRgb) == (drawn[static_cast<size_t>(ty * side + tx)] & kRgb))
                    have = lit;
            }
        }
        layer.Lay(x, y, clip, drawn.data(), tile, frame.data(), w, foggy ? &fog : nullptr);
        REQUIRE((frame == want));
    }
}

TEST_CASE("The cover of a line is kept for the same line only", "[pixel_rows][sprites]")
{
    namespace line = platform::smooth_line;
    Dice dice;
    for (int i = 0; i < 400; i++) {
        const double x = dice(5);
        line::Path path;
        line::AddLines(line::Arc({ x + 9.5, 8.5 }, 6 + dice(2), 4, 0, 6.28), true, &path);
        const RECT rect { static_cast<LONG>(dice(2)), 0, 24, 18 };
        const double thickness = 1 + dice(2) * 0.5;
        const int factor = dice.Often(50) ? 2 : 4;
        REQUIRE((line::CoverKept(path, thickness, rect, factor) == line::Cover(path, thickness, rect, factor)));
    }
}

TEST_CASE("The text layer finds the glyphs near a new one", "[pixel_rows][text_capture]")
{
    Dice dice;
    text::Layer layer;
    std::map<uint32_t, text::Glyph> plain; // by serial
    uint32_t presents = 0;
    for (int step = 0; step < 6000; step++) {
        CAPTURE(step);
        text::Glyph g;
        const LONG x = static_cast<LONG>(dice(900)) - 20;
        const LONG y = static_cast<LONG>(dice(20)) * 15 + static_cast<LONG>(dice(3));
        g.box = { x, y, x + 2 + static_cast<LONG>(dice.Often(5) ? dice(200) : dice(14)), y + 3 + static_cast<LONG>(dice(14)) };
        g.cell = g.box;
        g.codepoint = static_cast<uint16_t>(dice(5));
        g.flags = dice.Often(10) ? text::kEachFrame : 0;
        const bool each = g.flags != 0;
        std::vector<text::Glyph> kept;
        const uint8_t tag = layer.Add(g, &kept);

        bool used[256] = {};
        uint8_t there = 0;
        bool again = false;
        size_t stay = 0;
        for (auto it = plain.begin(); it != plain.end();) {
            text::Glyph& e = it->second;
            const bool meet = e.box.left < g.box.right && g.box.left < e.box.right && e.box.top < g.box.bottom && g.box.top < e.box.bottom;
            const bool inside = e.box.left >= g.box.left && e.box.right <= g.box.right && e.box.top >= g.box.top && e.box.bottom <= g.box.bottom;
            if (meet && there == 0 && EqualRect(&e.box, &g.box) && e.codepoint == g.codepoint && e.flags == g.flags) {
                there = e.tag;
                e.seen = presents;
                if (e.covered) {
                    again = true;
                    it = plain.erase(it);
                    continue;
                }
            } else if (meet) {
                if (!each && inside && !e.covered) {
                    e.covered = true;
                    e.seen = presents;
                }
                used[e.tag] = true;
                stay += e.covered ? 0 : 1;
            }
            ++it;
        }
        if (there != 0)
            REQUIRE(tag == there);
        if (there == 0 || again) {
            int free = 2;
            while (!text::IsTag(static_cast<uint8_t>(free)) || used[free])
                free++;
            if (there == 0)
                REQUIRE(tag == free);
            REQUIRE(kept.size() == stay);
            g.tag = tag;
            g.seen = presents;
            g.serial = plain.empty() ? layer.Glyphs().back().serial : std::max(plain.rbegin()->first + 1, layer.Glyphs().back().serial);
            plain[g.serial] = g;
        }
        if (step % 50 == 0) {
            // Half of them show.
            presents++;
            std::vector<uint32_t> shown;
            for (auto& [serial, glyph] : plain) {
                if (serial % 2 == 0) {
                    shown.push_back(serial);
                    glyph.seen = presents;
                }
            }
            layer.Presented(shown);
            for (auto it = plain.begin(); it != plain.end();) {
                const uint32_t age = presents - it->second.seen;
                it = (it->second.flags != 0 && age > 0) || (it->second.covered && age > 8) ? plain.erase(it) : std::next(it);
            }
        }
        if (step % 100 == 0 || step % 100 == 1) {
            const std::vector<text::Glyph> all = layer.Glyphs();
            REQUIRE(all.size() == plain.size());
            REQUIRE(layer.Size() == plain.size());
            REQUIRE(std::equal(all.begin(), all.end(), plain.begin(), [](const text::Glyph& a, const auto& b) { return a.serial == b.first && a.tag == b.second.tag; }));
        }
    }
    REQUIRE(layer.PresentCount() == presents);
}
