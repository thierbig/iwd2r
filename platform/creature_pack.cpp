#define NOMINMAX
#include "platform/creature_pack.h"

#include <algorithm>
#include <cctype>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
#include <list>
#include <map>
#include <system_error>

#include <zlib.h>

namespace platform::creature_pack {

namespace {

    const size_t kHeader = 12;
    const size_t kRecord = 28;
    const size_t kCacheBytes = size_t { 128 } << 20;
    // No creature frame is near this; a damaged file must not ask for more.
    const int kMaxSide = 8192;

    int U16(const uint8_t* p) { return p[0] | p[1] << 8; }
    int S16(const uint8_t* p) { return static_cast<int16_t>(U16(p)); }
    uint32_t U32(const uint8_t* p) { return static_cast<uint32_t>(U16(p)) | static_cast<uint32_t>(U16(p + 2)) << 16; }

    std::filesystem::path g_folder;

    struct Entry {
        std::shared_ptr<const File> file;
        size_t bytes = 0;
        std::list<std::string>::iterator used;
    };
    std::map<std::string, Entry> g_files;
    std::list<std::string> g_used; // most recent first
    size_t g_bytes = 0;
    unsigned g_painted = 0;
    unsigned g_total = 0;

    // One palette index over what is there.
    void Put(Paint* p, const Cell& cell, uint8_t index)
    {
        if (cell.blend == Blend::ClearShadow && index == 1) {
            p->keep = static_cast<uint16_t>(p->keep / 2);
            p->r = static_cast<uint16_t>(p->r / 2);
            p->g = static_cast<uint16_t>(p->g / 2);
            p->b = static_cast<uint16_t>(p->b / 2);
            return;
        }
        const uint32_t rgb = cell.palette[index] & 0xFFFFFF;
        // The FX surface's transparent colour also takes away what an earlier
        // cell drew there.
        if (rgb == (cell.key & 0xFFFFFF)) {
            *p = Paint {};
            return;
        }
        const uint32_t t = cell.blend == Blend::Translucent ? static_cast<uint32_t>(std::clamp(cell.trans, 0, 256)) : 0u;
        const auto mix = [t](uint16_t under, uint32_t c) {
            return static_cast<uint16_t>(std::min<uint32_t>(65535u, c * (256 - t) + under * t / 256));
        };
        p->keep = static_cast<uint16_t>(p->keep * t / 256);
        p->r = mix(p->r, rgb >> 16 & 0xFF);
        p->g = mix(p->g, rgb >> 8 & 0xFF);
        p->b = mix(p->b, rgb & 0xFF);
    }

    // Paints index maps of w x h with the centre at (cx, cy) onto out, whose
    // corner is (left, top), all in the same pixels.
    void Draw(std::vector<Paint>* out, int outW, int outH, const Cell& cell, const std::vector<uint8_t>& map, uint8_t transparent, int w, int h, int x0, int y0)
    {
        if (map.size() < static_cast<size_t>(w) * static_cast<size_t>(h))
            return;
        for (int y = std::max(0, -y0); y < h && y0 + y < outH; y++) {
            for (int x = std::max(0, -x0); x < w && x0 + x < outW; x++) {
                const uint8_t index = map[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)];
                if (index != transparent)
                    Put(&(*out)[static_cast<size_t>(y0 + y) * static_cast<size_t>(outW) + static_cast<size_t>(x0 + x)], cell, index);
            }
        }
    }

    bool Near(uint32_t a, uint32_t b, int by)
    {
        for (int shift = 0; shift < 24; shift += 8) {
            if (std::abs(static_cast<int>(a >> shift & 0xFF) - static_cast<int>(b >> shift & 0xFF)) > by)
                return false;
        }
        return true;
    }

}

uint32_t Paint::Over(uint32_t ground) const
{
    const auto one = [this](uint32_t g, uint16_t add) { return std::min<uint32_t>(255u, (g * keep + add) >> 8); };
    return one(ground >> 16 & 0xFF, r) << 16 | one(ground >> 8 & 0xFF, g) << 8 | one(ground & 0xFF, b);
}

bool File::Parse(std::vector<uint8_t> bytes)
{
    m_bytes.clear();
    m_frames.clear();
    if (bytes.size() < kHeader || !std::equal(bytes.begin(), bytes.begin() + 4, "I2C1"))
        return false;
    const size_t count = static_cast<size_t>(U16(bytes.data() + 4));
    m_scale = U16(bytes.data() + 6);
    m_transparent = bytes[8];
    if (m_scale != 4 || bytes.size() < kHeader + count * kRecord)
        return false;
    std::vector<Frame> frames(count);
    for (size_t i = 0; i < count; i++) {
        const uint8_t* p = bytes.data() + kHeader + i * kRecord;
        Frame& f = frames[i];
        f = { U16(p), U16(p + 2), S16(p + 4), S16(p + 6), U16(p + 8), U16(p + 10), S16(p + 12), S16(p + 14), U32(p + 16), U32(p + 20) };
        if (f.size != 0
            && (f.width == 0 || f.height == 0 || f.width > kMaxSide || f.height > kMaxSide || f.offset > bytes.size() || f.size > bytes.size() - f.offset))
            return false;
    }
    m_bytes = std::move(bytes);
    m_frames = std::move(frames);
    return true;
}

std::vector<uint8_t> File::Pixels(const Frame& frame) const
{
    if (frame.size == 0)
        return {};
    std::vector<uint8_t> out(static_cast<size_t>(frame.width) * static_cast<size_t>(frame.height));
    uLongf got = static_cast<uLongf>(out.size());
    if (uncompress(out.data(), &got, m_bytes.data() + frame.offset, frame.size) != Z_OK || got != out.size())
        return {};
    return out;
}

bool SetFolder(const std::string& folder)
{
    std::error_code ignored;
    const bool found = std::filesystem::is_directory(folder, ignored);
    g_folder = found ? std::filesystem::path(folder) : std::filesystem::path();
    g_files.clear();
    g_used.clear();
    g_bytes = 0;
    return found || folder.empty();
}

bool HasFolder() { return !g_folder.empty(); }

void Count(bool painted)
{
    g_total++;
    g_painted += painted ? 1 : 0;
}

std::string Report()
{
    if (g_folder.empty())
        return "";
    return "creature pack: painted " + std::to_string(g_painted) + " of " + std::to_string(g_total) + " creature drawings";
}

std::shared_ptr<const File> Open(const std::string& name)
{
    if (g_folder.empty() || name.empty())
        return nullptr;
    std::string upper;
    for (const char c : name) {
        // Resource names only: nothing that could leave the folder.
        if (std::isalnum(static_cast<unsigned char>(c)) == 0 && c != '_' && c != '-' && c != '#')
            return nullptr;
        upper += static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
    }
    const auto known = g_files.find(upper);
    if (known != g_files.end()) {
        g_used.splice(g_used.begin(), g_used, known->second.used);
        return known->second.file;
    }

    Entry entry;
    std::ifstream in(g_folder / (upper + ".I2C"), std::ios::binary);
    if (in) {
        std::vector<uint8_t> bytes { std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>() };
        entry.bytes = bytes.size();
        auto file = std::make_shared<File>();
        if (file->Parse(std::move(bytes)))
            entry.file = std::move(file);
        else
            std::cerr << "creatures: " << upper << ".I2C is damaged; the game's own frames are used" << std::endl;
    }
    if (entry.file == nullptr)
        entry.bytes = 0;
    g_used.push_front(upper);
    entry.used = g_used.begin();
    g_bytes += entry.bytes;
    const std::shared_ptr<const File> file = entry.file;
    g_files.emplace(upper, std::move(entry));
    while (g_bytes > kCacheBytes && g_used.size() > 1) {
        const auto last = g_files.find(g_used.back());
        g_bytes -= last->second.bytes;
        g_files.erase(last);
        g_used.pop_back();
    }
    return file;
}

std::vector<Paint> Fine(const std::vector<Cell>& cells, int scale, int factor, int left, int top, int width, int height)
{
    const int w = width * scale;
    const int h = height * scale;
    std::vector<Paint> full(static_cast<size_t>(w) * static_cast<size_t>(h));
    for (const Cell& c : cells) {
        Draw(&full, w, h, c, c.pixels, c.packTransparent, c.frame.width, c.frame.height,
            (c.x - left) * scale - c.frame.centerX, (c.y - top) * scale - c.frame.centerY);
    }
    if (factor == scale || factor <= 0 || scale % factor != 0)
        return full;

    const int n = scale / factor;
    const int outW = width * factor;
    std::vector<Paint> out(static_cast<size_t>(outW) * static_cast<size_t>(height * factor));
    const uint32_t half = static_cast<uint32_t>(n * n / 2);
    for (int y = 0; y < height * factor; y++) {
        for (int x = 0; x < outW; x++) {
            uint32_t keep = 0;
            uint32_t r = 0;
            uint32_t g = 0;
            uint32_t b = 0;
            for (int sy = 0; sy < n; sy++) {
                for (int sx = 0; sx < n; sx++) {
                    const Paint& p = full[static_cast<size_t>(y * n + sy) * static_cast<size_t>(w) + static_cast<size_t>(x * n + sx)];
                    keep += p.keep;
                    r += p.r;
                    g += p.g;
                    b += p.b;
                }
            }
            const uint32_t d = static_cast<uint32_t>(n * n);
            out[static_cast<size_t>(y) * static_cast<size_t>(outW) + static_cast<size_t>(x)] = {
                static_cast<uint16_t>(keep / d), // so that "nothing" means none of them
                static_cast<uint16_t>((r + half) / d), static_cast<uint16_t>((g + half) / d), static_cast<uint16_t>((b + half) / d)
            };
        }
    }
    return out;
}

std::vector<Paint> Coarse(const std::vector<Cell>& cells, int left, int top, int width, int height)
{
    std::vector<Paint> out(static_cast<size_t>(width) * static_cast<size_t>(height));
    for (const Cell& c : cells) {
        Draw(&out, width, height, c, c.original, c.transparent, c.frame.width1, c.frame.height1,
            c.x - left - c.frame.centerX1, c.y - top - c.frame.centerY1);
    }
    return out;
}

RECT Reach(const std::vector<Cell>& cells, int scale)
{
    RECT r = {};
    bool any = false;
    const auto down = [scale](int v) { return v >= 0 ? v / scale : -((-v + scale - 1) / scale); };
    for (const Cell& c : cells) {
        const int l = c.x * scale - c.frame.centerX;
        const int t = c.y * scale - c.frame.centerY;
        const RECT one = { down(l), down(t), down(l + c.frame.width + scale - 1), down(t + c.frame.height + scale - 1) };
        r = !any ? one : RECT { std::min(r.left, one.left), std::min(r.top, one.top), std::max(r.right, one.right), std::max(r.bottom, one.bottom) };
        any = true;
    }
    return r;
}

std::vector<uint8_t> Visible(const std::vector<Paint>& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height)
{
    const uint8_t unknown = 0xFF;
    const size_t count = static_cast<size_t>(width) * static_cast<size_t>(height);
    std::vector<uint8_t> out(count, unknown);
    std::vector<size_t> queue;
    size_t drawn = 0;
    size_t other = 0;
    for (size_t i = 0; i < count; i++) {
        const uint32_t was = before[i] & 0xFFFFFF;
        const uint32_t is = after[i] & 0xFFFFFF;
        if (coarse[i].Nothing()) {
            if (was != is) {
                out[i] = 2;
                other++;
            }
            continue;
        }
        drawn++;
        if (Near(coarse[i].Over(was), is, 3)) {
            out[i] = 1;
        } else if (was == is) {
            out[i] = 0;
        } else {
            out[i] = 2;
            other++;
            continue;
        }
        queue.push_back(i);
    }
    if (drawn == 0 || other * 4 > drawn)
        return {};
    for (size_t at = 0; at < queue.size(); at++) {
        const size_t i = queue[at];
        const size_t x = i % static_cast<size_t>(width);
        const auto reach = [&](bool inside, size_t to) {
            if (inside && out[to] == unknown) {
                out[to] = out[i];
                queue.push_back(to);
            }
        };
        reach(x > 0, i - 1);
        reach(x + 1 < static_cast<size_t>(width), i + 1);
        reach(i >= static_cast<size_t>(width), i - static_cast<size_t>(width));
        reach(i + static_cast<size_t>(width) < count, i + static_cast<size_t>(width));
    }
    for (uint8_t& v : out) {
        if (v == unknown)
            v = 2;
    }
    return out;
}

}
