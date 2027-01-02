#define NOMINMAX
#include "platform/lighting.h"

#include "platform/classic_look.h"
#include "platform/parallel.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstring>

namespace platform::lighting {

namespace {

    // A circle on the ground is this much wider than high.
    constexpr float kFlat = 1.33f;
    // How high a light stands over what it lights, in its radius.
    constexpr float kHeight = 0.3f;
    // Of the radius, where the air glows.
    constexpr float kHalo = 0.24f;
    // A square of the grid that is worked out on, in texels.
    constexpr int kCoarse = 16;

    std::atomic<bool> g_on { false };
    std::atomic<int> g_strength { kUsualStrength };

    Colour Times(const Colour& c, float k) { return { c.r * k, c.g * k, c.b * k }; }

    Colour Strongest(const Colour& c)
    {
        const float most = std::max({ c.r, c.g, c.b, 1e-6f });
        return Times(c, 1 / most);
    }

}

float Falloff(float square)
{
    if (!(square < 1))
        return 0;
    const float left = 1 - square;
    return left * left / (1 + 5 * square);
}

float Together(float sum)
{
    constexpr float kFree = 1.3f;
    if (sum <= kFree)
        return sum;
    return kFree + (sum - kFree) / (1 + (sum - kFree));
}

Shine ShineOf(const creature_pack::Cell& cell)
{
    Shine shine;
    if (cell.blend != creature_pack::Blend::Glow && cell.blend != creature_pack::Blend::Brightest)
        return shine;
    const int w = cell.frame.width1;
    const int h = cell.frame.height1;
    if (w <= 0 || h <= 0 || cell.palette.size() < 256 || cell.original.size() < static_cast<size_t>(w) * static_cast<size_t>(h))
        return shine;
    // How often each colour is there, and where.
    struct Count {
        int pixels = 0;
        int x = 0;
        int y = 0;
    };
    std::array<Count, 256> counts {};
    const int step = w * h > 4096 ? 2 : 1;
    for (int y = 0; y < h; y += step) {
        const uint8_t* const row = cell.original.data() + static_cast<ptrdiff_t>(y) * w;
        for (int x = 0; x < w; x += step) {
            Count& c = counts[row[x]];
            c.pixels++;
            c.x += x;
            c.y += y;
        }
    }
    counts[cell.transparent] = {};
    double energy = 0;
    double r = 0;
    double g = 0;
    double b = 0;
    double sx = 0;
    double sy = 0;
    for (size_t i = 0; i < counts.size(); i++) {
        const uint32_t rgb = cell.palette[i] & 0xFFFFFF;
        if (counts[i].pixels == 0 || rgb == (cell.key & 0xFFFFFF))
            continue;
        const double cr = (rgb >> 16 & 0xFF) / 255.0;
        const double cg = (rgb >> 8 & 0xFF) / 255.0;
        const double cb = (rgb & 0xFF) / 255.0;
        // By the strongest channel, squared: a deep blue shines, dim smoke
        // does not.
        const double bright = std::max({ cr, cg, cb });
        const double own = bright * bright;
        energy += own * counts[i].pixels;
        r += own * cr * counts[i].pixels;
        g += own * cg * counts[i].pixels;
        b += own * cb * counts[i].pixels;
        sx += own * counts[i].x;
        sy += own * counts[i].y;
    }
    if (energy <= 0)
        return shine;
    shine.colour = Strongest({ static_cast<float>(r), static_cast<float>(g), static_cast<float>(b) });
    shine.energy = static_cast<float>(energy * step * step);
    shine.x = static_cast<float>(cell.x - cell.frame.centerX1 + sx / energy);
    shine.y = static_cast<float>(cell.y - cell.frame.centerY1 + sy / energy);
    return shine;
}

void Glows::Add(const Shine& shine, float x, float y)
{
    if (!(shine.energy > 0))
        return;
    for (Glow& g : m_new) {
        if (std::hypot(g.x - x, g.y - y) >= kNear)
            continue;
        const float all = g.energy + shine.energy;
        const float part = shine.energy / all;
        g.x += (x - g.x) * part;
        g.y += (y - g.y) * part;
        g.colour = { g.colour.r + (shine.colour.r - g.colour.r) * part, g.colour.g + (shine.colour.g - g.colour.g) * part, g.colour.b + (shine.colour.b - g.colour.b) * part };
        g.energy = all;
        return;
    }
    m_new.push_back({ x, y, shine.energy, shine.colour });
}

void Glows::Step(float seconds)
{
    const float rise = 1 - std::exp(-seconds / 0.05f);
    const float fade = std::exp(-seconds / 0.16f);
    std::vector<Glow> next;
    for (const Glow& now : m_new) {
        // The nearest one of the last picture is the same light.
        auto same = m_glows.end();
        float nearest = kNear * 1.5f;
        for (auto it = m_glows.begin(); it != m_glows.end(); ++it) {
            const float away = std::hypot(it->x - now.x, it->y - now.y);
            if (away < nearest) {
                nearest = away;
                same = it;
            }
        }
        Glow g = now;
        const float was = same == m_glows.end() ? 0 : same->energy;
        g.energy = was + (now.energy - was) * (now.energy > was ? rise : 1 - fade);
        if (same != m_glows.end()) {
            g.colour = { same->colour.r + (now.colour.r - same->colour.r) * rise, same->colour.g + (now.colour.g - same->colour.g) * rise,
                same->colour.b + (now.colour.b - same->colour.b) * rise };
            m_glows.erase(same);
        }
        next.push_back(g);
    }
    for (Glow& old : m_glows) {
        old.energy *= fade;
        if (old.energy > 4)
            next.push_back(old);
    }
    m_glows = std::move(next);
    m_new.clear();
}

void Glows::Lights(float left, float top, std::vector<Light>* to) const
{
    for (const Glow& g : m_glows) {
        // A spark lights little, and a wall of fire not without an end.
        const float strength = 1.6f * g.energy / (g.energy + 260) * std::min(1.0f, g.energy / 500);
        if (strength < 0.02f)
            continue;
        Light light;
        light.x = g.x - left;
        light.y = g.y - top + 10;
        light.rise = 10;
        light.radius = std::min(90 + 7.5f * std::sqrt(g.energy), 460.0f);
        // A deeper colour than the drawing's own, which is nearly white where
        // it is brightest.
        Colour deep = Strongest({ g.colour.r * g.colour.r * g.colour.r, g.colour.g * g.colour.g * g.colour.g, g.colour.b * g.colour.b * g.colour.b });
        // But a fire that dies is yellow red, and not pink on blue ground.
        if (g.colour.r >= g.colour.g && g.colour.g >= 0.95f * g.colour.b) {
            deep.g = std::max(deep.g, 0.42f);
            deep.b = std::min(deep.b, 0.5f * deep.g);
        }
        light.colour = Times(deep, strength);
        light.halo = std::min(0.4f * strength, 0.5f);
        to->push_back(light);
    }
}

void Glows::Clear()
{
    m_glows.clear();
    m_new.clear();
}

uint16_t Half(float value)
{
    // What a light map holds: 0 to some 1000, and -1 to 1.
    uint32_t bits = 0;
    std::memcpy(&bits, &value, sizeof(bits));
    const uint32_t sign = bits >> 16 & 0x8000;
    const int exponent = static_cast<int>(bits >> 23 & 0xFF) - 127 + 15;
    if (exponent <= 0)
        return static_cast<uint16_t>(sign);
    if (exponent >= 31)
        return static_cast<uint16_t>(sign | 0x7BFF);
    return static_cast<uint16_t>(sign | static_cast<uint32_t>(exponent) << 10 | (bits >> 13 & 0x3FF));
}

float FromHalf(uint16_t half)
{
    const int exponent = half >> 10 & 0x1F;
    const float value = exponent == 0 ? 0 : std::ldexp(1 + static_cast<float>(half & 0x3FF) / 1024, exponent - 15);
    return (half & 0x8000) != 0 ? -value : value;
}

float At(const Scene& scene, float x, float y)
{
    float sum = 0;
    for (const Light& light : scene.lights) {
        if (!(light.radius > 1))
            continue;
        const float dx = (light.x - x) / light.radius;
        const float dy = (light.y - y) * kFlat / light.radius;
        float fall = Falloff(dx * dx + dy * dy);
        if (fall > 0 && light.reach != nullptr && !light.reach->part.empty())
            fall *= light.reach->At(scene.left + x, scene.top + y);
        sum += fall * std::max({ light.colour.r, light.colour.g, light.colour.b });
    }
    return Together(sum);
}

void Draw(const Scene& scene, const RECT& part, Map* map)
{
    constexpr int kCell = Map::kCell;
    // One more than fits: the shader looks half a texel past the picture.
    map->width = std::max<int>((part.right - part.left + kCell - 1) / kCell, 0) + 1;
    map->height = std::max<int>((part.bottom - part.top + kCell - 1) / kCell, 0) + 1;
    const size_t texels = static_cast<size_t>(map->width) * static_cast<size_t>(map->height);
    map->light.resize(texels * 4);
    map->from.resize(texels * 4);
    // How near the lights are, on a coarse grid, as it changes slowly.
    // The grid lies on the world, so that it does not shimmer.
    static constexpr float kSquare = kCoarse * kCell;
    const auto past = [](float at) { return at - std::floor(at / kSquare) * kSquare; };
    const float pastX = past(scene.left + static_cast<float>(part.left));
    const float pastY = past(scene.top + static_cast<float>(part.top));
    const float cornerX = scene.left + static_cast<float>(part.left) - pastX;
    const float cornerY = scene.top + static_cast<float>(part.top) - pastY;
    const int across = map->width / kCoarse + 3;
    const int down = map->height / kCoarse + 3;
    std::vector<float> near(static_cast<size_t>(across) * static_cast<size_t>(down), 0);
    for (const Light& light : scene.lights) {
        if (!(light.radius > 1) || !(light.dark > 0))
            continue;
        const float over = 1 / (kDarkReach * light.radius);
        for (int y = 0; y < down; y++) {
            const float dy = (light.y - static_cast<float>(part.top) + pastY - static_cast<float>(y) * kSquare) * kFlat * over;
            for (int x = 0; x < across && dy * dy < 1; x++) {
                const float dx = (light.x - static_cast<float>(part.left) + pastX - static_cast<float>(x) * kSquare) * over;
                float left = std::max(1 - dx * dx - dy * dy, 0.0f);
                if (left <= 0)
                    continue;
                left = left * left * (3 - 2 * left);
                // Not behind a wall, where its light does not come.
                if (light.reach != nullptr && !light.reach->part.empty())
                    left *= light.reach->At(cornerX + static_cast<float>(x) * kSquare, cornerY + static_cast<float>(y) * kSquare);
                float& sum = near[static_cast<size_t>(y) * static_cast<size_t>(across) + static_cast<size_t>(x)];
                sum = std::max(sum, light.dark * left);
            }
        }
    }
    const int bands = std::clamp(parallel::Width(), 1, 8);
    parallel::For(bands, [&](int band) {
        const int first = map->height * band / bands;
        const int last = map->height * (band + 1) / bands;
        const size_t w = static_cast<size_t>(map->width);
        // A row of each sum, so that the loops over x have nothing but floats.
        std::vector<float> row(w * 8);
        float* const red = row.data();
        float* const green = red + w;
        float* const blue = green + w;
        float* const halo = blue + w;
        float* const fromX = halo + w;
        float* const fromY = fromX + w;
        float* const own = fromY + w;
        float* const has = own + w;
        for (int y = first; y < last; y++) {
            std::fill(row.begin(), row.end(), 0.0f);
            const float wy = static_cast<float>(part.top) + (static_cast<float>(y) + 0.5f) * kCell;
            for (const Light& light : scene.lights) {
                if (!(light.radius > 1))
                    continue;
                const float over = 1 / light.radius;
                const float dy = (light.y - wy) * kFlat * over;
                const float dy2 = dy * dy;
                // The air glows around the flame, as wide as high.
                const float up = (light.y - light.rise - wy) * over * (1 / kHalo);
                if (dy2 >= 1)
                    continue;
                const float half = light.radius * std::sqrt(1 - dy2);
                const float corner = light.x - static_cast<float>(part.left);
                const int x0 = std::clamp(static_cast<int>(std::floor((corner - half) / kCell)), 0, map->width);
                const int x1 = std::clamp(static_cast<int>(std::ceil((corner + half) / kCell)) + 1, x0, map->width);
                if (light.reach != nullptr && !light.reach->part.empty()) {
                    light.reach->Row(scene.left + static_cast<float>(part.left) + (static_cast<float>(x0) + 0.5f) * kCell, scene.top + wy, static_cast<float>(kCell), x1 - x0, has + x0);
                } else {
                    std::fill(has + x0, has + x1, 1.0f);
                }
                const float much = std::max({ light.colour.r, light.colour.g, light.colour.b });
                for (int x = x0; x < x1; x++) {
                    const float dx = (corner - (static_cast<float>(x) + 0.5f) * kCell) * over;
                    const float d2 = dx * dx + dy2;
                    const float left = std::max(1 - d2, 0.0f);
                    const float fall = has[x] * left * left / (1 + 5 * d2);
                    red[x] += light.colour.r * fall;
                    green[x] += light.colour.g * fall;
                    blue[x] += light.colour.b * fall;
                    const float air = std::max(1 - dx * dx * (1 / (kHalo * kHalo)) - up * up, 0.0f);
                    halo[x] += light.halo * air * air * air;
                    const float way = much * fall / std::sqrt(d2 + kHeight * kHeight);
                    fromX[x] += dx * way;
                    fromY[x] += dy * way;
                    own[x] += much * fall;
                }
            }
            uint16_t* light = map->light.data() + static_cast<size_t>(y) * w * 4;
            uint16_t* from = map->from.data() + static_cast<size_t>(y) * w * 4;
            const float gridY = ((static_cast<float>(y) + 0.5f) * kCell + pastY) / kSquare;
            const float yPart = gridY - std::floor(gridY);
            const float* const row0 = near.data() + static_cast<size_t>(gridY) * static_cast<size_t>(across);
            const uint16_t bluer = Half(scene.boost.r / std::max(scene.boost.b, 0.01f));
            for (size_t x = 0; x < w; x++, light += 4, from += 4) {
                const float gridX = ((static_cast<float>(x) + 0.5f) * kCell + pastX) / kSquare;
                const float* const at = row0 + static_cast<size_t>(gridX);
                const float xPart = gridX - static_cast<float>(static_cast<int>(gridX));
                const float upper = at[0] + (at[1] - at[0]) * xPart;
                const float lower = at[across] + (at[across + 1] - at[across]) * xPart;
                const float here = upper + (lower - upper) * yPart;
                const Colour dim { scene.far.r + (scene.ambient.r - scene.far.r) * here, scene.far.g + (scene.ambient.g - scene.far.g) * here, scene.far.b + (scene.ambient.b - scene.far.b) * here };
                const float ambient = std::max({ dim.r, dim.g, dim.b });
                const float less = own[x] > 0 ? Together(own[x]) / own[x] : 0;
                const Colour more { red[x] * less * scene.boost.r, green[x] * less * scene.boost.g, blue[x] * less * scene.boost.b };
                light[0] = Half(dim.r + more.r);
                light[1] = Half(dim.g + more.g);
                light[2] = Half(dim.b + more.b);
                light[3] = Half(std::min(halo[x], 1.0f));
                const float sum = own[x] > 0 ? 1 / own[x] : 0;
                from[0] = Half(fromX[x] * sum);
                from[1] = Half(fromY[x] * sum);
                const float most = std::max({ more.r, more.g, more.b });
                from[2] = Half(most / (most + ambient));
                from[3] = bluer;
            }
        }
    });
}

bool ParseOption(std::string_view text, bool* hd)
{
    *hd = text == "hd";
    return *hd || text == "classic";
}

void SetOn(bool on) { g_on = on; }
bool On() { return g_on; }
bool Drawn() { return g_on && !classic_look::Drawn(); }
bool Toggle()
{
    g_on = !g_on;
    return g_on;
}

void SetStrength(int percent) { g_strength = std::clamp(percent, 0, 100); }
float Strength() { return static_cast<float>(g_strength) / kUsualStrength; }

}
