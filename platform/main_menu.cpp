#define NOMINMAX
#include "platform/main_menu.h"

#include "platform/parallel.h"
#include "platform/ui_layer.h"
#include "platform/ui_pack.h"

#define STBI_NO_STDIO
#include "third_party/stb/stb_image.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <utility>

namespace platform::main_menu {

namespace {

    // The original's screen, whose pixels are the unit of everything here.
    constexpr double kUiWidth = 800;
    constexpr double kUiHeight = 600;
    constexpr double kUnit = layout::kHeight / kUiHeight; // in the layout's pixels

    constexpr int kPanelWidth = kPanel.right - kPanel.left;
    constexpr int kPanelHeight = kPanel.bottom - kPanel.top;

    // A place of the layout on the original's screen, which is centred.
    double Across(double x) { return (x - layout::kWidth / 2) / kUnit + kUiWidth / 2; }
    double Down(double y) { return y / kUnit; }

    constexpr float kDark[3] = { 14, 8, 4 }; // blue first

    // Premultiplied ARGB8888.
    struct Image {
        int width = 0;
        int height = 0;
        std::vector<uint32_t> pixels;
    };

    struct State {
        std::string folder;
        bool missing = false;
        bool shown = false;
        Image picture;
        Image emblem;
        Image credit;

        Place place;
        Light light {};
        std::vector<uint32_t> coarse;

        // The output's picture and what it was made for.
        std::vector<uint32_t> fine;
        int fineW = 0;
        int fineH = 0;
        text::Placement placement;

        // The last frame and text, for what changed.
        std::vector<uint32_t> last;
        uint64_t lastText = 0;
        RECT lastTextDrawn = {};
        std::vector<int> columns;
        text::Overlay overlay;
    };

    State& S()
    {
        static State state;
        return state;
    }

    std::atomic<bool> g_on { false };
    std::atomic<bool> g_left { false }; // Hide, for the main thread

    std::vector<unsigned char> ReadAll(const std::filesystem::path& path)
    {
        std::ifstream file(path, std::ios::binary);
        return std::vector<unsigned char>(std::istreambuf_iterator<char>(file), {});
    }

    bool Load(const char* name, Image* image)
    {
        const std::vector<unsigned char> file = ReadAll(std::filesystem::path(S().folder) / name);
        int channels = 0;
        unsigned char* const rgba = file.empty() ? nullptr : stbi_load_from_memory(file.data(), static_cast<int>(file.size()), &image->width, &image->height, &channels, 4);
        if (rgba == nullptr) {
            std::fprintf(stderr, "iwd2r: Main Menu: no picture %s in %s, so the original start screen shows\n", name, S().folder.c_str());
            return false;
        }
        image->pixels.resize(static_cast<size_t>(image->width) * static_cast<size_t>(image->height));
        for (size_t i = 0; i < image->pixels.size(); i++) {
            const unsigned char* const c = rgba + i * 4;
            const uint32_t a = c[3];
            const auto part = [&](int k) { return (static_cast<uint32_t>(c[k]) * a + 127) / 255; };
            image->pixels[i] = a << 24 | part(0) << 16 | part(1) << 8 | part(2);
        }
        stbi_image_free(rgba);
        return true;
    }

    float Cubic(float t)
    {
        t = std::abs(t);
        return t < 1 ? (1.5f * t - 2.5f) * t * t + 1 : t < 2 ? ((-0.5f * t + 2.5f) * t - 4) * t + 2
                                                             : 0;
    }

    // The pixels of from a pixel of the result takes, and how much of each.
    struct Taps {
        int per = 0;
        std::vector<int> at; // -1 outside of a picture that ends there
        std::vector<float> weight;
    };

    Taps TapsFor(int size, double start, double step, int count, bool ends)
    {
        const double wide = std::max(step, 1.0); // smaller than it was: all of it counts
        Taps t;
        t.per = static_cast<int>(std::ceil(wide * 4)) + 1;
        t.at.resize(static_cast<size_t>(count) * static_cast<size_t>(t.per));
        t.weight.resize(t.at.size());
        for (int i = 0; i < count; i++) {
            const double centre = start + (i + 0.5) * step - 0.5;
            const int first = static_cast<int>(std::ceil(centre - wide * 2));
            float* const weight = t.weight.data() + static_cast<ptrdiff_t>(i) * t.per;
            float sum = 0;
            for (int k = 0; k < t.per; k++) {
                const int at = first + k;
                weight[k] = Cubic(static_cast<float>((at - centre) / wide));
                sum += weight[k];
                t.at[static_cast<size_t>(i * t.per + k)] = ends && (at < 0 || at >= size) ? -1 : std::clamp(at, 0, size - 1);
            }
            for (int k = 0; k < t.per; k++)
                weight[k] /= sum;
        }
        return t;
    }

    template <typename Work>
    void Rows(int count, Work work)
    {
        const int parts = count > 64 ? parallel::Width() : 1;
        parallel::For(parts, [&](int i) { work(count * i / parts, count * (i + 1) / parts); });
    }

    // The part of from that begins at (x, y), in its pixels, at step of them for
    // each of the result's. ends: nothing is beyond its edges, else they go on.
    Image Resample(const Image& from, double x, double y, double step, int width, int height, bool ends)
    {
        const Taps across = TapsFor(from.width, x, step, width, ends);
        const Taps down = TapsFor(from.height, y, step, height, ends);
        int top = from.height;
        int bottom = 0;
        for (const int at : down.at) {
            if (at >= 0) {
                top = std::min(top, at);
                bottom = std::max(bottom, at + 1);
            }
        }
        Image out;
        out.width = width;
        out.height = height;
        out.pixels.assign(static_cast<size_t>(width) * static_cast<size_t>(height), 0u);
        if (top >= bottom)
            return out;
        // First the rows, kept a little finer than a byte.
        const size_t row = static_cast<size_t>(width) * 4;
        std::vector<int16_t> mid(static_cast<size_t>(bottom - top) * row);
        Rows(bottom - top, [&](int begin, int end) {
            for (int r = begin; r < end; r++) {
                const uint32_t* const in = from.pixels.data() + static_cast<ptrdiff_t>(top + r) * from.width;
                int16_t* to = mid.data() + static_cast<size_t>(r) * row;
                for (int i = 0; i < width; i++, to += 4) {
                    float sum[4] = {};
                    for (int k = i * across.per; k < (i + 1) * across.per; k++) {
                        const int at = across.at[static_cast<size_t>(k)];
                        if (at < 0)
                            continue;
                        const uint32_t c = in[at];
                        const float w = across.weight[static_cast<size_t>(k)];
                        for (int p = 0; p < 4; p++)
                            sum[p] += w * static_cast<float>(c >> (8 * p) & 0xFF);
                    }
                    for (int p = 0; p < 4; p++)
                        to[p] = static_cast<int16_t>(std::lround(sum[p] * 64));
                }
            }
        });
        Rows(height, [&](int begin, int end) {
            std::vector<float> sum(row);
            for (int r = begin; r < end; r++) {
                std::fill(sum.begin(), sum.end(), 0.0f);
                for (int k = r * down.per; k < (r + 1) * down.per; k++) {
                    const int at = down.at[static_cast<size_t>(k)];
                    const float w = down.weight[static_cast<size_t>(k)] / 64;
                    if (at < 0 || w == 0)
                        continue;
                    const int16_t* const in = mid.data() + static_cast<size_t>(at - top) * row;
                    for (size_t i = 0; i < row; i++)
                        sum[i] += w * in[i];
                }
                uint32_t* const to = out.pixels.data() + static_cast<ptrdiff_t>(r) * width;
                for (size_t i = 0; i < static_cast<size_t>(width); i++) {
                    // A colour is never stronger than its pixel.
                    const float a = std::clamp(sum[i * 4 + 3], 0.0f, 255.0f);
                    uint32_t c = static_cast<uint32_t>(a + 0.5f) << 24;
                    for (size_t p = 0; p < 3; p++)
                        c |= static_cast<uint32_t>(std::clamp(sum[i * 4 + p], 0.0f, a) + 0.5f) << (8 * p);
                    to[i] = c;
                }
            }
        });
        return out;
    }

    // A soft shadow: how dark it is at the original's pixels around (x, y).
    struct Shadow {
        int x = 0;
        int y = 0;
        int width = 0;
        int height = 0;
        std::vector<float> dark;

        float At(double px, double py) const
        {
            const double fx = px - x - 0.5;
            const double fy = py - y - 0.5;
            if (fx < 0 || fy < 0 || fx >= width - 1 || fy >= height - 1)
                return 0;
            const int ix = static_cast<int>(fx);
            const int iy = static_cast<int>(fy);
            const float ax = static_cast<float>(fx - ix);
            const float ay = static_cast<float>(fy - iy);
            const float* const p = dark.data() + static_cast<ptrdiff_t>(iy) * width + ix;
            return (p[0] * (1 - ax) + p[1] * ax) * (1 - ay) + (p[width] * (1 - ax) + p[width + 1] * ax) * ay;
        }
    };

    // Of something at (left, top), whose picture is scale of the original's
    // pixels for one of its own; blurred by soft, lower by lower, in the
    // layout's pixels.
    Shadow ShadowOf(const Image& image, double left, double top, double scale, double soft, double lower, float strength)
    {
        const double sigma = soft / kUnit;
        const int reach = static_cast<int>(std::ceil(sigma * 3));
        Shadow s;
        s.x = static_cast<int>(std::floor(left)) - reach;
        s.y = static_cast<int>(std::floor(top + lower / kUnit)) - reach;
        s.width = static_cast<int>(std::ceil(image.width * scale)) + 2 * reach + 1;
        s.height = static_cast<int>(std::ceil(image.height * scale)) + 2 * reach + 1;
        const Image shape = Resample(image, (s.x - left) / scale, (s.y - lower / kUnit - top) / scale, 1 / scale, s.width, s.height, true);
        std::vector<float> weight(static_cast<size_t>(reach) + 1);
        float sum = 0;
        for (int i = 0; i <= reach; i++) {
            weight[static_cast<size_t>(i)] = static_cast<float>(std::exp(-i * i / (2 * sigma * sigma)));
            sum += weight[static_cast<size_t>(i)] * (i == 0 ? 1 : 2);
        }
        std::vector<float> mid(shape.pixels.size());
        s.dark.resize(shape.pixels.size());
        const auto blur = [&](const auto& from, std::vector<float>& to, int dx, int dy) {
            for (int y = 0; y < s.height; y++) {
                for (int x = 0; x < s.width; x++) {
                    float v = 0;
                    for (int k = -reach; k <= reach; k++) {
                        const int sx = x + k * dx;
                        const int sy = y + k * dy;
                        if (sx >= 0 && sy >= 0 && sx < s.width && sy < s.height)
                            v += weight[static_cast<size_t>(std::abs(k))] * from(static_cast<size_t>(sy) * static_cast<size_t>(s.width) + static_cast<size_t>(sx));
                    }
                    to[static_cast<size_t>(y) * static_cast<size_t>(s.width) + static_cast<size_t>(x)] = v / sum;
                }
            }
        };
        blur([&](size_t i) { return static_cast<float>(shape.pixels[i] >> 24) * strength / 255; }, mid, 1, 0);
        blur([&](size_t i) { return mid[i]; }, s.dark, 0, 1);
        return s;
    }

    float Smooth(double t)
    {
        t = std::clamp(t, 0.0, 1.0);
        return static_cast<float>(t * t * (3 - 2 * t));
    }

    // Chance, the same for the same place, from -0.5 to 0.5.
    float Noise(int x, int y)
    {
        uint32_t v = static_cast<uint32_t>(x) * 0x9E3779B1u ^ static_cast<uint32_t>(y) * 0x85EBCA77u;
        v = (v ^ v >> 15) * 0x2C1B3C6Du;
        v ^= v >> 13;
        return static_cast<float>(v & 0xFFFF) / 65536.0f - 0.5f;
    }

    // What the picture is made for: width x height pixels, the first one's
    // corner at (x, y) of the original's screen, each step of its pixels large.
    struct Target {
        int width = 0;
        int height = 0;
        double x = 0;
        double y = 0;
        double stepX = 1;
        double stepY = 1;
    };

    // The whole picture but the stone panel; 0 outside the window. even: the
    // steps of its dark fades are not hidden.
    std::vector<uint32_t> Paint(const Target& t, const Place& view, const Light& light, bool even)
    {
        const State& s = S();
        std::vector<uint32_t> out(static_cast<size_t>(t.width) * static_cast<size_t>(t.height), 0u);
        const double viewLeft = (kUiWidth - view.viewWidth) / 2;
        const double viewTop = (kUiHeight - view.viewHeight) / 2;
        const int left = std::clamp(static_cast<int>(std::lround((viewLeft - t.x) / t.stepX)), 0, t.width);
        const int right = std::clamp(static_cast<int>(std::lround((viewLeft + view.viewWidth - t.x) / t.stepX)), left, t.width);
        const int top = std::clamp(static_cast<int>(std::lround((viewTop - t.y) / t.stepY)), 0, t.height);
        const int bottom = std::clamp(static_cast<int>(std::lround((viewTop + view.viewHeight - t.y) / t.stepY)), top, t.height);
        if (left == right || top == bottom)
            return out;
        const int width = right - left;
        const int height = bottom - top;
        const double x0 = t.x + left * t.stepX;
        const double y0 = t.y + top * t.stepY;

        // The painting covers the window.
        const double fit = view.viewHeight / s.picture.height;
        const double scale = std::clamp(view.viewWidth / s.picture.width, fit, fit * layout::kLargest);
        const double wide = s.picture.width * scale;
        const double beyond = wide - view.viewWidth;
        const double paintedLeft = viewLeft - beyond * (beyond > 0 ? layout::kCutLeft : 0.5);
        const double paintedTop = viewTop - (s.picture.height * scale - view.viewHeight) / 2;
        const Image painting = Resample(s.picture, (x0 - paintedLeft) / scale, (y0 - paintedTop) / scale, t.stepX / scale, width, height, false);

        struct Layer {
            Image image;
            int x = 0;
            int y = 0;
            uint32_t At(int px, int py) const
            {
                return px >= x && py >= y && px < x + image.width && py < y + image.height ? image.pixels[static_cast<size_t>(py - y) * static_cast<size_t>(image.width) + static_cast<size_t>(px - x)] : 0u;
            }
        };
        const auto layer = [&](const Image& image, double px, double py, double pixel) {
            Layer l;
            l.x = static_cast<int>(std::floor((px - x0) / t.stepX));
            l.y = static_cast<int>(std::floor((py - y0) / t.stepY));
            const int w = static_cast<int>(std::ceil((px + image.width * pixel - x0) / t.stepX)) - l.x;
            const int h = static_cast<int>(std::ceil((py + image.height * pixel - y0) / t.stepY)) - l.y;
            l.image = Resample(image, (x0 + l.x * t.stepX - px) / pixel, (y0 + l.y * t.stepY - py) / pixel, t.stepX / pixel, w, h, true);
            return l;
        };
        const double emblemLeft = Across(layout::kEmblemLeft);
        const double emblemTop = Down(layout::kEmblemTop);
        const double emblemPixel = layout::kEmblemWidth / kUnit / s.emblem.width;
        const Layer emblem = layer(s.emblem, emblemLeft, emblemTop, emblemPixel);
        // Twice the layout's size, with 8 of its pixels around the lines for their shadow.
        const double creditLeft = viewLeft + (layout::kCreditLeft - 8) / kUnit;
        const double creditTop = viewTop + view.viewHeight - (layout::kCreditBottom - 8) / kUnit - s.credit.height / 2.0 / kUnit;
        const Layer credit = layer(s.credit, creditLeft, creditTop, 0.5 / kUnit);
        Image lines;
        lines.width = s.credit.width / 2;
        lines.height = s.credit.height / 2;
        lines.pixels.assign(static_cast<size_t>(lines.width) * static_cast<size_t>(lines.height), 0xFF000000u);
        const Shadow creditShade = ShadowOf(lines, creditLeft, creditTop, 1 / kUnit, layout::kCreditSoft, 0, static_cast<float>(layout::kCreditStrength));
        const Shadow emblemShadow = ShadowOf(s.emblem, emblemLeft, emblemTop, emblemPixel, 26, 8, 0.65f);
        const POINT shift = PanelShift();
        Image panel;
        panel.width = kPanelWidth;
        panel.height = kPanelHeight;
        panel.pixels.assign(static_cast<size_t>(kPanelWidth) * kPanelHeight, 0xFF000000u);
        const Shadow panelShadow = ShadowOf(panel, kPanel.left + shift.x, kPanel.top + shift.y, 1, 28, 10, 0.7f);

        std::vector<float> shade(static_cast<size_t>(width));
        std::vector<float> side(static_cast<size_t>(width), 1.0f);
        const double from = Across(layout::kShadeFrom);
        const double middle = Across(layout::kShadeMiddle);
        const double edge = Across(layout::kWidth);
        for (int i = 0; i < width; i++) {
            const double x = x0 + (i + 0.5) * t.stepX;
            const double v = x < middle ? layout::kShadeMiddleStrength * (x - from) / (middle - from)
                                        : layout::kShadeMiddleStrength + (layout::kShadeStrength - layout::kShadeMiddleStrength) * (x - middle) / (edge - middle);
            shade[static_cast<size_t>(i)] = static_cast<float>(std::clamp(v, 0.0, layout::kShadeStrength));
            if (beyond < 0)
                side[static_cast<size_t>(i)] = Smooth((x - paintedLeft) / (wide * 0.12)) * Smooth((paintedLeft + wide - x) / (wide * 0.12));
        }
        Rows(height, [&](int begin, int end) {
            for (int r = begin; r < end; r++) {
                const double y = y0 + (r + 0.5) * t.stepY;
                const double v = (y - viewTop) / view.viewHeight;
                const float above = static_cast<float>(v < 0.34 ? 0.5 * (1 - v / 0.34) : v > 0.78 ? 0.66 * (v - 0.78) / 0.22
                                                                                                  : 0.0);
                const uint32_t* const in = painting.pixels.data() + static_cast<ptrdiff_t>(r) * width;
                uint32_t* const to = out.data() + static_cast<ptrdiff_t>(top + r) * t.width + left;
                for (int i = 0; i < width; i++) {
                    const double x = x0 + (i + 0.5) * t.stepX;
                    const float keep = side[static_cast<size_t>(i)] * (1 - above) * (1 - shade[static_cast<size_t>(i)]);
                    const float under = (1 - emblemShadow.At(x, y)) * (1 - creditShade.At(x, y));
                    const float panelKeep = 1 - panelShadow.At(x, y);
                    const uint32_t e = emblem.At(i, r);
                    const uint32_t c = credit.At(i, r);
                    const float eKeep = 1 - static_cast<float>(e >> 24) / 255;
                    const float cKeep = 1 - static_cast<float>(c >> 24) / 255;
                    const float noise = even ? 0.0f : Noise(left + i, top + r);
                    uint32_t rgb = 0xFF000000u;
                    for (int p = 0; p < 3; p++) {
                        const auto part = [&](uint32_t pixel) { return static_cast<float>(pixel >> (8 * p) & 0xFF); };
                        float value = (part(in[i]) * keep + kDark[p] * (1 - keep)) * under;
                        value = (value * eKeep + part(e)) * panelKeep;
                        value = value * cKeep + part(c);
                        rgb |= static_cast<uint32_t>(light[static_cast<size_t>(std::clamp(static_cast<int>(value + noise + 0.5f), 0, 255))]) << (8 * p);
                    }
                    to[i] = rgb;
                }
            }
        });
        return out;
    }

    uint32_t Number(const std::vector<unsigned char>& from, size_t at, int bytes)
    {
        uint32_t value = 0;
        for (int i = 0; i < bytes; i++)
            value |= static_cast<uint32_t>(from[at + static_cast<size_t>(i)]) << (8 * i);
        return value;
    }

    bool SamePlace(const text::Placement& a, const text::Placement& b)
    {
        return EqualRect(&a.frame, &b.frame) && a.x == b.x && a.y == b.y && a.sx == b.sx && a.sy == b.sy;
    }

    void Free()
    {
        State& s = S();
        s.shown = false;
        for (Image* image : { &s.picture, &s.emblem, &s.credit })
            *image = {};
        s.coarse = {};
        s.fine = {};
        s.last = {};
        s.overlay.pixels = {};
        s.place = {};
        s.fineW = 0;
    }

}

POINT PanelShift()
{
    return { static_cast<LONG>(std::lround(Across(layout::kPanelLeft) - kPanel.left)), static_cast<LONG>(std::lround(Down(layout::kPanelTop) - kPanel.top)) };
}

void SetOn(bool on) { g_on = on; }

bool On() { return g_on; }

void SetFolder(const std::string& folder)
{
    Free();
    S().folder = folder;
    S().missing = false;
}

bool CutPanel(const std::vector<unsigned char>& mosaic, Panel* panel)
{
    if (mosaic.size() < 24 || std::memcmp(mosaic.data(), "MOS V1  ", 8) != 0)
        return false;
    const int width = static_cast<int>(Number(mosaic, 8, 2));
    const int height = static_cast<int>(Number(mosaic, 10, 2));
    const int across = static_cast<int>(Number(mosaic, 12, 2));
    const int down = static_cast<int>(Number(mosaic, 14, 2));
    const int size = static_cast<int>(Number(mosaic, 16, 4));
    const uint64_t palettes = Number(mosaic, 20, 4);
    if (width != static_cast<int>(kUiWidth) || height != static_cast<int>(kUiHeight) || size <= 0 || size > width || across != (width + size - 1) / size || down != (height + size - 1) / size)
        return false;
    const uint64_t tiles = static_cast<uint64_t>(across) * static_cast<uint64_t>(down);
    const uint64_t offsets = palettes + tiles * 1024;
    const uint64_t data = offsets + tiles * 4;
    if (data > mosaic.size())
        return false;

    const int fine = ui_layer::kFine;
    panel->game.assign(static_cast<size_t>(kPanelWidth) * kPanelHeight, 0u);
    panel->fine.clear();
    std::vector<uint32_t> large;
    bool hd = ui_pack::Available() && ui_pack::Has(ui_pack::Kind::Mosaic, "START");
    if (hd)
        large.assign(panel->game.size() * static_cast<size_t>(fine * fine), 0u);
    for (int row = kPanel.top / size; row * size < kPanel.bottom; row++) {
        for (int column = kPanel.left / size; column * size < kPanel.right; column++) {
            const int tile = row * across + column;
            const int w = std::min(size, width - column * size);
            const int h = std::min(size, height - row * size);
            const uint64_t from = data + Number(mosaic, static_cast<size_t>(offsets) + static_cast<size_t>(tile) * 4, 4);
            if (from + static_cast<uint64_t>(w) * static_cast<uint64_t>(h) > mosaic.size())
                return false;
            std::vector<uint32_t> pixels(static_cast<size_t>(w) * static_cast<size_t>(h));
            for (size_t i = 0; i < pixels.size(); i++)
                pixels[i] = 0xFF000000u | (Number(mosaic, static_cast<size_t>(palettes) + static_cast<size_t>(tile) * 1024 + mosaic[static_cast<size_t>(from) + i] * 4u, 4) & 0xFFFFFFu);
            // The part of it on the panel, at times the size.
            const auto put = [&](const std::vector<uint32_t>& picture, std::vector<uint32_t>& to, int times) {
                const int left = std::max<int>(kPanel.left - column * size, 0) * times;
                const int right = std::min<int>(kPanel.right - column * size, w) * times;
                for (int y = std::max<int>(kPanel.top - row * size, 0) * times; y < std::min<int>(kPanel.bottom - row * size, h) * times; y++)
                    std::transform(picture.begin() + static_cast<ptrdiff_t>(y) * w * times + left, picture.begin() + static_cast<ptrdiff_t>(y) * w * times + right,
                        to.begin() + static_cast<ptrdiff_t>((row * size - kPanel.top) * times + y) * kPanelWidth * times + (column * size - kPanel.left) * times + left, [](uint32_t c) { return c & 0xFFFFFFu; });
            };
            put(pixels, panel->game, 1);
            ui_pack::Piece piece;
            hd = hd && ui_pack::Find(ui_pack::Kind::Mosaic, "START", tile, &piece) && piece.width == w && piece.height == h && piece.check == ui_pack::Check(pixels);
            const auto picture = hd ? ui_pack::Load(ui_pack::Kind::Mosaic, "START", tile) : nullptr;
            hd = picture != nullptr;
            if (hd)
                put(picture->pixels, large, fine);
        }
    }
    if (hd) {
        for (uint32_t& c : large)
            c |= 0xFF000000u;
        panel->fine = std::move(large);
    }
    return true;
}

bool Open()
{
    State& s = S();
    g_left = false;
    if (s.shown)
        return true;
    if (s.missing)
        return false;
    Free();
    if (!Load("painting.jpg", &s.picture) || !Load("emblem.png", &s.emblem) || !Load("credit.png", &s.credit)) {
        Free();
        s.missing = true;
        return false;
    }
    s.shown = true;
    return true;
}

bool Shown()
{
    if (g_left.exchange(false))
        Free();
    return S().shown;
}

void Hide() { g_left = true; }

const std::vector<uint32_t>& Coarse(const Place& place, const Light& light)
{
    State& s = S();
    if (!s.coarse.empty() && s.place == place && s.light == light)
        return s.coarse;
    s.place = place;
    s.light = light;
    s.fineW = 0;
    const double step = 1.0 / place.size;
    s.coarse = Paint({ place.width, place.height, -place.left * step, -place.top * step, step, step }, place, light, true);
    for (uint32_t& c : s.coarse)
        c &= 0xFFFFFFu;
    return s.coarse;
}

const text::Overlay& Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn)
{
    State& s = S();
    text::Overlay& o = s.overlay;
    const int w = std::max(outW, 0);
    const int h = std::max(outH, 0);
    const size_t wide = static_cast<size_t>(w);
    if (o.version == 0)
        o.version = 1ull << 43; // far from the other overlays'
    const bool ready = frame != nullptr && !placements.empty() && s.place.width == frameW && s.place.height == frameH && !s.coarse.empty();
    const text::Placement p = placements.empty() ? text::Placement() : placements.front();
    const bool anew = o.width != w || o.height != h || o.pixels.size() != wide * static_cast<size_t>(h) || s.fineW != w || s.fineH != h || !SamePlace(p, s.placement) || s.last.size() != static_cast<size_t>(frameW) * static_cast<size_t>(frameH);
    if (anew && ready) {
        const double stepX = 1.0 / (static_cast<double>(p.sx) * s.place.size);
        const double stepY = 1.0 / (static_cast<double>(p.sy) * s.place.size);
        s.fine = Paint({ w, h, static_cast<double>(p.frame.left - s.place.left) / s.place.size - p.x * stepX, static_cast<double>(p.frame.top - s.place.top) / s.place.size - p.y * stepY, stepX, stepY }, s.place, s.light, false);
        s.fineW = w;
        s.fineH = h;
        s.placement = p;
        s.last.assign(static_cast<size_t>(frameW) * static_cast<size_t>(frameH), 0u);
        s.columns.assign(wide, -1);
        for (int x = 0; x < w; x++) {
            const int fx = static_cast<int>(p.frame.left) + static_cast<int>(std::floor((static_cast<float>(x) + 0.5f - p.x) / p.sx));
            if (fx >= p.frame.left && fx < p.frame.right && fx < frameW)
                s.columns[static_cast<size_t>(x)] = fx;
        }
    }
    if (anew) {
        o.width = w;
        o.height = h;
        o.pixels.assign(wide * static_cast<size_t>(h), 0u);
        o.empty = false;
    }

    // The rows of the frame that are not as they were.
    std::vector<char> changed(static_cast<size_t>(std::max(frameH, 0)), 0);
    if (ready) {
        for (int y = 0; y < frameH; y++) {
            const uint32_t* const now = frame + static_cast<ptrdiff_t>(y) * pitchPixels;
            uint32_t* const was = s.last.data() + static_cast<ptrdiff_t>(y) * frameW;
            if (std::memcmp(now, was, static_cast<size_t>(frameW) * 4) != 0) {
                std::memcpy(was, now, static_cast<size_t>(frameW) * 4);
                changed[static_cast<size_t>(y)] = 1;
            }
        }
    }
    const bool texts = text != nullptr && !text->empty && text->width == w && text->height == h;
    const uint64_t textVersion = texts ? text->version : 0;
    const RECT drawn = texts ? textDrawn : RECT {};
    const bool newText = textVersion != s.lastText;
    const auto inRows = [](const RECT& r, int y) { return r.left < r.right && y >= r.top && y < r.bottom; };

    const RECT hole = { s.place.left + (kPanel.left + PanelShift().x) * s.place.size, s.place.top + (kPanel.top + PanelShift().y) * s.place.size,
        s.place.left + (kPanel.right + PanelShift().x) * s.place.size, s.place.top + (kPanel.bottom + PanelShift().y) * s.place.size };
    int first = h;
    int last = 0;
    for (int y = 0; y < h; y++) {
        const int fy = ready ? static_cast<int>(p.frame.top) + static_cast<int>(std::floor((static_cast<float>(y) + 0.5f - p.y) / p.sy)) : -1;
        const bool inside = ready && fy >= p.frame.top && fy < p.frame.bottom && fy < frameH;
        if (!anew && !(inside && changed[static_cast<size_t>(fy)] != 0) && !(newText && (inRows(drawn, y) || inRows(s.lastTextDrawn, y))))
            continue;
        first = std::min(first, y);
        last = y + 1;
        uint32_t* const to = o.pixels.data() + static_cast<size_t>(y) * wide;
        if (!ready) {
            std::fill_n(to, w, 0u);
        } else {
            const uint32_t* const fine = s.fine.data() + static_cast<size_t>(y) * wide;
            const uint32_t* const shown = inside ? frame + static_cast<ptrdiff_t>(fy) * pitchPixels : nullptr;
            const uint32_t* const ours = inside ? s.coarse.data() + static_cast<ptrdiff_t>(fy) * frameW : nullptr;
            const bool panelRow = inside && fy >= hole.top && fy < hole.bottom;
            for (int x = 0; x < w; x++) {
                const int fx = s.columns[static_cast<size_t>(x)];
                if (!inside || fx < 0) {
                    to[x] = fine[x];
                    continue;
                }
                const uint32_t c = shown[fx] & 0xFFFFFFu;
                if (panelRow && fx >= hole.left && fx < hole.right)
                    to[x] = 0;
                else if (c == ours[fx])
                    to[x] = fine[x];
                else
                    to[x] = c == ui_layer::Half(ours[fx]) ? ui_layer::Half(fine[x]) : 0;
            }
        }
        if (texts && inRows(drawn, y)) {
            const uint32_t* const from = text->pixels.data() + static_cast<size_t>(y) * wide;
            for (LONG x = std::max<LONG>(drawn.left, 0); x < std::min<LONG>(drawn.right, w); x++) {
                if (from[x] != 0)
                    to[x] = text::Over(from[x], to[x]);
            }
        }
    }
    s.lastText = textVersion;
    s.lastTextDrawn = drawn;
    if (first < last) {
        o.version++;
        o.dirty = { 0, first, w, last };
    }
    return o;
}

}
