#define NOMINMAX
#include "platform/creature_pack.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <list>
#include <map>
#include <system_error>
#include <utility>

#include <zlib.h>

namespace platform::creature_pack {

namespace {

    const size_t kHeader = 12;
    const size_t kRecord = 28;
    const size_t kCacheBytes = size_t { 128 } << 20;
    const size_t kDecodedBytes = size_t { 64 } << 20;
    // The largest file of the pack is under 6 MB.
    const std::streamoff kMaxFile = std::streamoff { 64 } << 20;
    // zlib cannot make more than this many bytes of one.
    const size_t kMaxRatio = 1032;
    // How long one frame may go on opening files (a frame has 33 ms).
    const std::chrono::milliseconds kReadTime { 6 };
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
    std::chrono::steady_clock::duration g_reading {}; // in this frame

    using ImageKey = std::pair<uint64_t, uint32_t>; // File::Id, Frame::offset
    struct Decode {
        Image image;
        size_t bytes = 0;
        std::list<ImageKey>::iterator used;
    };
    std::map<ImageKey, Decode> g_images;
    std::list<ImageKey> g_imagesUsed;
    size_t g_imageBytes = 0;

    unsigned g_painted = 0;
    unsigned g_total = 0;

    // Drops the least recently used entries until bytes is within limit.
    template <typename Map, typename Used>
    void Trim(Map* entries, Used* used, size_t* bytes, size_t limit)
    {
        while (*bytes > limit && used->size() > 1) {
            const auto last = entries->find(used->back());
            *bytes -= last->second.bytes;
            entries->erase(last);
            used->pop_back();
        }
    }

    // The whole file, or nothing when it cannot be read or is no pack file's size.
    std::vector<uint8_t> ReadFile(std::ifstream& in)
    {
        std::vector<uint8_t> bytes;
        in.seekg(0, std::ios::end);
        const std::streamoff size = in.tellg();
        if (!in || size <= 0 || size > kMaxFile)
            return bytes;
        bytes.resize(static_cast<size_t>(size));
        in.seekg(0);
        if (!in.read(reinterpret_cast<char*>(bytes.data()), size))
            bytes.clear();
        return bytes;
    }

    // What each palette index of a cell does to the paint under it.
    struct Ink {
        enum Kind : uint8_t {
            None,
            Shadow,
            Erase, // the FX surface's transparent colour also takes away what an earlier cell drew there
            Colour,
        };
        Kind kind = None;
        uint32_t r = 0;
        uint32_t g = 0;
        uint32_t b = 0;
    };

    struct Inks {
        std::array<Ink, 256> ink;
        uint32_t under = 0; // of 256, how much of the paint under a colour stays
    };

    Inks InksOf(const Cell& cell, uint8_t transparent)
    {
        Inks out;
        out.under = cell.blend == Blend::Translucent ? static_cast<uint32_t>(std::clamp(cell.trans, 0, 256)) : 0u;
        for (size_t i = 0; i < out.ink.size(); i++) {
            Ink& ink = out.ink[i];
            const uint32_t rgb = i < cell.palette.size() ? cell.palette[i] & 0xFFFFFF : 0u;
            if (i == transparent)
                ink.kind = Ink::None;
            else if (cell.blend == Blend::ClearShadow && i == 1)
                ink.kind = Ink::Shadow;
            else if (rgb == (cell.key & 0xFFFFFF))
                ink.kind = Ink::Erase;
            else
                ink = { Ink::Colour, (rgb >> 16 & 0xFF) * (256 - out.under), (rgb >> 8 & 0xFF) * (256 - out.under), (rgb & 0xFF) * (256 - out.under) };
        }
        return out;
    }

    // One index over what is there.
    void Put(Paint* p, const Ink& ink, uint32_t under)
    {
        switch (ink.kind) {
        case Ink::None:
            break;
        case Ink::Shadow:
            p->keep = static_cast<uint16_t>(p->keep / 2);
            p->r = static_cast<uint16_t>(p->r / 2);
            p->g = static_cast<uint16_t>(p->g / 2);
            p->b = static_cast<uint16_t>(p->b / 2);
            break;
        case Ink::Erase:
            *p = Paint {};
            break;
        case Ink::Colour:
            const auto mix = [under](uint32_t old, uint32_t c) {
                return static_cast<uint16_t>(std::min<uint32_t>(65535u, c + old * under / 256));
            };
            p->keep = static_cast<uint16_t>(p->keep * under / 256);
            p->r = mix(p->r, ink.r);
            p->g = mix(p->g, ink.g);
            p->b = mix(p->b, ink.b);
            break;
        }
    }

    // A cell's index map of w x h with its corner at (x0, y0).
    struct Map {
        Inks inks;
        const uint8_t* pixels = nullptr;
        int x0 = 0;
        int y0 = 0;
        int w = 0;
        int h = 0;
    };

    // Paints row y of the maps onto out, a row of outW, in order.
    void DrawRow(Paint* out, int outW, const std::vector<Map>& maps, int y)
    {
        for (const Map& m : maps) {
            if (y < m.y0 || y >= m.y0 + m.h)
                continue;
            const uint8_t* const row = m.pixels + static_cast<size_t>(y - m.y0) * static_cast<size_t>(m.w);
            const int end = std::min(m.w, outW - m.x0);
            for (int x = std::max(0, -m.x0); x < end; x++)
                Put(out + m.x0 + x, m.inks.ink[row[x]], m.inks.under);
        }
    }

    // Averages N x N squares of N rows (stride apart) into out[from] to out[to - 1].
    template <uint32_t N>
    void Average(Paint* out, const Paint* rows, size_t stride, int from, int to)
    {
        for (int x = from; x < to; x++) {
            uint32_t keep = 0;
            uint32_t r = 0;
            uint32_t g = 0;
            uint32_t b = 0;
            for (uint32_t i = 0; i < N * N; i++) {
                const Paint& p = rows[i / N * stride + static_cast<size_t>(x) * N + i % N];
                keep += p.keep;
                r += p.r;
                g += p.g;
                b += p.b;
            }
            const auto mean = [](uint32_t sum) { return static_cast<uint16_t>((sum + N * N / 2) / (N * N)); };
            // keep is rounded down so that "nothing" means none of them.
            out[x] = { static_cast<uint16_t>(keep / (N * N)), mean(r), mean(g), mean(b) };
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
    static uint64_t s_parsed = 0;
    m_id = ++s_parsed;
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
            && (f.width == 0 || f.height == 0 || f.width > kMaxSide || f.height > kMaxSide || f.offset > bytes.size() || f.size > bytes.size() - f.offset
                || static_cast<size_t>(f.width) * static_cast<size_t>(f.height) > f.size * kMaxRatio))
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
    g_folder.clear();
    g_files.clear();
    g_used.clear();
    g_bytes = 0;
    g_images.clear();
    g_imagesUsed.clear();
    g_imageBytes = 0;
    g_painted = 0;
    g_total = 0;
    g_reading = {};
    if (folder.empty())
        return true;
    std::error_code failed;
    for (std::filesystem::directory_iterator at(folder, failed), end; !failed && at != end; at.increment(failed)) {
        const std::filesystem::path extension = at->path().extension();
        if (extension == ".I2C" || extension == ".i2c") {
            g_folder = folder;
            return true;
        }
    }
    return false;
}

void BeginFrame() { g_reading = {}; }

size_t Held() { return g_bytes + g_imageBytes; }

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

    if (g_reading >= kReadTime)
        return nullptr;
    const auto start = std::chrono::steady_clock::now();
    Entry entry;
    std::ifstream in(g_folder / (upper + ".I2C"), std::ios::binary);
    if (in) {
        std::vector<uint8_t> bytes = ReadFile(in);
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
    std::shared_ptr<const File> file = entry.file;
    g_files.emplace(upper, std::move(entry));
    Trim(&g_files, &g_used, &g_bytes, kCacheBytes);
    g_reading += std::chrono::steady_clock::now() - start;
    return file;
}

Image Decoded(const File& file, const Frame& frame)
{
    if (frame.size == 0)
        return nullptr;
    const ImageKey key { file.Id(), frame.offset };
    const size_t want = static_cast<size_t>(frame.width) * static_cast<size_t>(frame.height);
    const auto known = g_images.find(key);
    if (known != g_images.end()) {
        g_imagesUsed.splice(g_imagesUsed.begin(), g_imagesUsed, known->second.used);
        // A damaged file may have one offset under two sizes.
        return known->second.image != nullptr && known->second.image->size() == want ? known->second.image : nullptr;
    }
    std::vector<uint8_t> pixels = file.Pixels(frame);
    Decode entry;
    entry.bytes = pixels.size();
    if (!pixels.empty())
        entry.image = std::make_shared<const std::vector<uint8_t>>(std::move(pixels));
    g_imagesUsed.push_front(key);
    entry.used = g_imagesUsed.begin();
    g_imageBytes += entry.bytes;
    Image image = entry.image;
    g_images.emplace(key, std::move(entry));
    Trim(&g_images, &g_imagesUsed, &g_imageBytes, kDecodedBytes);
    return image;
}

std::vector<Paint> Fine(const std::vector<Cell>& cells, int scale, int factor, int left, int top, int width, int height)
{
    // The pack's scale is 4; without a factor that divides it the result has it too.
    const int n = factor > 0 && factor < scale && scale == 4 && scale % factor == 0 ? scale / factor : 1;
    const int w = width * scale;
    const int outW = w / n;
    const int outH = height * scale / n;
    std::vector<Paint> out(static_cast<size_t>(outW) * static_cast<size_t>(outH));

    std::vector<Map> maps;
    for (const Cell& c : cells) {
        if (c.pixels == nullptr || c.pixels->size() < static_cast<size_t>(c.frame.width) * static_cast<size_t>(c.frame.height))
            continue;
        maps.push_back({ InksOf(c, c.packTransparent), c.pixels->data(), (c.x - left) * scale - c.frame.centerX,
            (c.y - top) * scale - c.frame.centerY, c.frame.width, c.frame.height });
    }
    if (n == 1) {
        for (int y = 0; y < outH; y++)
            DrawRow(out.data() + static_cast<size_t>(y) * static_cast<size_t>(outW), outW, maps, y);
        return out;
    }

    // One row of the result at a time: n rows of the pack's scale, averaged.
    std::vector<Paint> band(static_cast<size_t>(w) * static_cast<size_t>(n));
    for (int y = 0; y < outH; y++) {
        int x0 = w;
        int x1 = 0;
        for (const Map& m : maps) {
            if (m.y0 < (y + 1) * n && m.y0 + m.h > y * n) {
                x0 = std::min(x0, std::max(m.x0, 0));
                x1 = std::max(x1, std::min(m.x0 + m.w, w));
            }
        }
        if (x0 >= x1)
            continue;
        x0 = x0 / n * n;
        x1 = (x1 + n - 1) / n * n;
        for (int sy = 0; sy < n; sy++) {
            Paint* const row = band.data() + static_cast<size_t>(sy) * static_cast<size_t>(w);
            std::fill(row + x0, row + x1, Paint {});
            DrawRow(row, w, maps, y * n + sy);
        }
        Paint* const row = out.data() + static_cast<size_t>(y) * static_cast<size_t>(outW);
        if (n == 2)
            Average<2>(row, band.data(), static_cast<size_t>(w), x0 / n, x1 / n);
        else
            Average<4>(row, band.data(), static_cast<size_t>(w), x0 / n, x1 / n);
    }
    return out;
}

std::vector<Paint> Coarse(const std::vector<Cell>& cells, int left, int top, int width, int height)
{
    std::vector<Paint> out(static_cast<size_t>(width) * static_cast<size_t>(height));
    std::vector<Map> maps;
    for (const Cell& c : cells) {
        if (c.original.size() < static_cast<size_t>(c.frame.width1) * static_cast<size_t>(c.frame.height1))
            continue;
        maps.push_back({ InksOf(c, c.transparent), c.original.data(), c.x - left - c.frame.centerX1, c.y - top - c.frame.centerY1,
            c.frame.width1, c.frame.height1 });
    }
    for (int y = 0; y < height; y++)
        DrawRow(out.data() + static_cast<size_t>(y) * static_cast<size_t>(width), width, maps, y);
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
    if (drawn == 0 && other == 0)
        return std::vector<uint8_t>(count, 0);
    if (other * 4 > drawn)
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
