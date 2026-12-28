#define NOMINMAX
#include "platform/creature_pack.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <cstdlib>
#include <cstring>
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
    // Files kept open, and bytes of images kept.
    const size_t kOpenFiles = 256;
    const size_t kDecodedBytes = size_t { 128 } << 20;
    const std::streamoff kMaxFile = std::streamoff { 256 } << 20;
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
        size_t bytes = 0; // 1 for a file, 0 for none
        std::list<std::string>::iterator used;
    };
    std::map<std::string, Entry> g_files;
    std::list<std::string> g_used; // most recent first
    size_t g_open = 0;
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

    // size bytes from offset on, or nothing.
    std::vector<uint8_t> ReadAt(std::ifstream& in, uint64_t offset, size_t size)
    {
        std::vector<uint8_t> bytes(size);
        in.clear();
        in.seekg(static_cast<std::streamoff>(offset));
        if (!in.read(reinterpret_cast<char*>(bytes.data()), static_cast<std::streamsize>(size)))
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

    // cover of 15 of a pixel gets a mix of two inks, share of 15 the second's.
    void PutMix(Paint* p, const Ink& first, const Ink& second, uint32_t share, uint32_t cover, uint32_t under)
    {
        if (cover == 15 && share == 0) {
            Put(p, first, under);
            return;
        }
        if (under == 0 && first.kind == Ink::Colour && (second.kind == Ink::Colour || share == 0)) {
            // Nearly every pixel of a creature.
            const uint32_t ofFirst = cover * (15 - share);
            const uint32_t ofSecond = cover * share;
            const uint32_t left = 225 - ofFirst - ofSecond;
            p->keep = static_cast<uint16_t>(p->keep * left / 225);
            p->r = static_cast<uint16_t>((p->r * left + first.r * ofFirst + second.r * ofSecond) / 225);
            p->g = static_cast<uint16_t>((p->g * left + first.g * ofFirst + second.g * ofSecond) / 225);
            p->b = static_cast<uint16_t>((p->b * left + first.b * ofFirst + second.b * ofSecond) / 225);
            return;
        }
        Paint a = *p;
        Paint b = *p;
        Put(&a, first, under);
        Put(&b, second, under);
        const uint32_t ofA = cover * (15 - share);
        const uint32_t ofB = cover * share;
        const uint32_t rest = 225 - ofA - ofB;
        // keep is rounded down so that "nothing" means nothing was put.
        p->keep = static_cast<uint16_t>((p->keep * rest + a.keep * ofA + b.keep * ofB) / 225);
        p->r = static_cast<uint16_t>((p->r * rest + a.r * ofA + b.r * ofB) / 225);
        p->g = static_cast<uint16_t>((p->g * rest + a.g * ofA + b.g * ofB) / 225);
        p->b = static_cast<uint16_t>((p->b * rest + a.b * ofA + b.b * ofB) / 225);
    }

    // A cell's image with its corner at (x0, y0), w x h once each of its
    // pixels is drawn as up x up.
    struct Map {
        Inks inks;
        const uint8_t* pixels = nullptr;
        int x0 = 0;
        int y0 = 0;
        int w = 0;
        int h = 0;
        int up = 1;
        bool mixed = false;
    };

    // Paints row y of the maps onto out, a row of outW, in order.
    void DrawRow(Paint* out, int outW, const std::vector<Map>& maps, int y)
    {
        for (const Map& m : maps) {
            if (y < m.y0 || y >= m.y0 + m.h)
                continue;
            const uint8_t* const row = m.pixels + static_cast<size_t>((y - m.y0) / m.up) * static_cast<size_t>(m.w / m.up);
            const int end = std::min(m.w, outW - m.x0);
            if (m.mixed) {
                const size_t plane = static_cast<size_t>(m.w / m.up) * static_cast<size_t>(m.h / m.up);
                for (int x = std::max(0, -m.x0); x < end; x++) {
                    const uint8_t* const p = row + x / m.up;
                    const uint32_t mix = p[2 * plane];
                    if (mix >= 16)
                        PutMix(out + m.x0 + x, m.inks.ink[p[0]], m.inks.ink[p[plane]], mix & 15, mix >> 4, m.inks.under);
                }
                continue;
            }
            for (int x = std::max(0, -m.x0); x < end; x++)
                Put(out + m.x0 + x, m.inks.ink[row[x / m.up]], m.inks.under);
        }
    }

    // Averages N x N squares of N rows (stride apart) into out[from] to
    // out[to - 1], which are Paint {} before.
    template <uint32_t N>
    void Average(Paint* out, const Paint* rows, size_t stride, int from, int to)
    {
        // Two of the four numbers at a time.
        const uint64_t half = 0x0000FFFF0000FFFFull;
        const auto word = [](const Paint& p) {
            uint64_t v;
            std::memcpy(&v, &p, sizeof(v));
            return v;
        };
        const uint64_t nothing = word(Paint {});
        const uint64_t round = word({ 0, N * N / 2, N * N / 2, N * N / 2 }); // keep is rounded down so that "nothing" means none of them
        for (int x = from; x < to; x++) {
            uint64_t even = 0;
            uint64_t odd = 0;
            uint64_t differs = 0;
            for (uint32_t i = 0; i < N * N; i++) {
                const uint64_t v = word(rows[i / N * stride + static_cast<size_t>(x) * N + i % N]);
                differs |= v ^ nothing;
                even += v & half;
                odd += v >> 16 & half;
            }
            if (differs == 0)
                continue;
            const auto mean = [half](uint64_t sum, uint64_t add) { return (sum + (add & half)) / (N * N) & half; };
            const uint64_t v = mean(even, round) | mean(odd, round >> 16) << 16;
            std::memcpy(static_cast<void*>(out + x), &v, sizeof(v));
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

struct File::Disk {
    std::ifstream in;
};

uint32_t Paint::Over(uint32_t ground) const
{
    const auto one = [this](uint32_t g, uint16_t add) { return std::min<uint32_t>(255u, (g * keep + add) >> 8); };
    return one(ground >> 16 & 0xFF, r) << 16 | one(ground >> 8 & 0xFF, g) << 8 | one(ground & 0xFF, b);
}

bool File::ReadTable(const std::vector<uint8_t>& bytes, uint64_t size)
{
    static uint64_t s_parsed = 0;
    m_id = ++s_parsed;
    m_bytes.clear();
    m_frames.clear();
    m_mixed = bytes.size() >= kHeader && std::equal(bytes.begin(), bytes.begin() + 4, "I2C2");
    if (bytes.size() < kHeader || (!m_mixed && !std::equal(bytes.begin(), bytes.begin() + 4, "I2C1")))
        return false;
    const size_t count = static_cast<size_t>(U16(bytes.data() + 4));
    m_scale = U16(bytes.data() + 6);
    m_transparent = bytes[8];
    if ((m_scale != 4 && !(m_mixed && m_scale == 2)) || bytes.size() < kHeader + count * kRecord)
        return false;
    std::vector<Frame> frames(count);
    for (size_t i = 0; i < count; i++) {
        const uint8_t* p = bytes.data() + kHeader + i * kRecord;
        Frame& f = frames[i];
        f = { U16(p), U16(p + 2), S16(p + 4), S16(p + 6), U16(p + 8), U16(p + 10), S16(p + 12), S16(p + 14), U32(p + 16), U32(p + 20) };
        if (f.size != 0
            && (f.width == 0 || f.height == 0 || f.width > kMaxSide || f.height > kMaxSide || f.offset > size || f.size > size - f.offset
                || ImageBytes(f) > f.size * kMaxRatio))
            return false;
    }
    m_frames = std::move(frames);
    return true;
}

bool File::Parse(std::vector<uint8_t> bytes)
{
    m_disk.reset();
    if (!ReadTable(bytes, bytes.size()))
        return false;
    m_bytes = std::move(bytes);
    return true;
}

bool File::Load(const std::string& path)
{
    m_bytes.clear();
    m_frames.clear();
    m_disk = std::make_shared<Disk>();
    std::ifstream& in = m_disk->in;
    in.open(path, std::ios::binary);
    in.seekg(0, std::ios::end);
    const std::streamoff size = in.tellg();
    if (!in || size < static_cast<std::streamoff>(kHeader) || size > kMaxFile)
        return false;
    const std::vector<uint8_t> header = ReadAt(in, 0, kHeader);
    if (header.empty())
        return false;
    const size_t table = kHeader + static_cast<size_t>(U16(header.data() + 4)) * kRecord;
    return ReadTable(ReadAt(in, 0, std::min(table, static_cast<size_t>(size))), static_cast<uint64_t>(size));
}

std::vector<uint8_t> File::Pixels(const Frame& frame) const
{
    if (frame.size == 0)
        return {};
    std::vector<uint8_t> read;
    if (m_bytes.empty()) {
        if (m_disk == nullptr)
            return {};
        read = ReadAt(m_disk->in, frame.offset, frame.size);
        if (read.empty())
            return {};
    }
    std::vector<uint8_t> out(ImageBytes(frame));
    uLongf got = static_cast<uLongf>(out.size());
    if (uncompress(out.data(), &got, m_bytes.empty() ? read.data() : m_bytes.data() + frame.offset, frame.size) != Z_OK || got != out.size())
        return {};
    return out;
}

bool SetFolder(const std::string& folder)
{
    g_folder.clear();
    g_files.clear();
    g_used.clear();
    g_open = 0;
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

size_t Held() { return g_imageBytes; }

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
    const std::filesystem::path path = g_folder / (upper + ".I2C");
    std::error_code failed;
    if (std::filesystem::exists(path, failed)) {
        auto file = std::make_shared<File>();
        if (file->Load(path.string())) {
            entry.file = std::move(file);
            entry.bytes = 1;
        } else {
            std::cerr << "creatures: " << upper << ".I2C is damaged; the game's own frames are used" << std::endl;
        }
    }
    g_used.push_front(upper);
    entry.used = g_used.begin();
    g_open += entry.bytes;
    std::shared_ptr<const File> file = entry.file;
    g_files.emplace(upper, std::move(entry));
    Trim(&g_files, &g_used, &g_open, kOpenFiles);
    g_reading += std::chrono::steady_clock::now() - start;
    return file;
}

Image Decoded(const File& file, const Frame& frame)
{
    if (frame.size == 0)
        return nullptr;
    const ImageKey key { file.Id(), frame.offset };
    const size_t want = file.ImageBytes(frame);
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

std::vector<Paint> Fine(const std::vector<Cell>& cells, int factor, int left, int top, int width, int height)
{
    // Everything is drawn at the finest scale there is, then averaged n x n.
    int scale = factor;
    for (const Cell& c : cells)
        scale = std::max(scale, c.scale);
    const int n = scale / factor;
    const int w = width * scale;
    const int outW = w / n;
    const int outH = height * scale / n;
    std::vector<Paint> out(static_cast<size_t>(outW) * static_cast<size_t>(outH));

    std::vector<Map> maps;
    for (const Cell& c : cells) {
        if (c.pixels == nullptr || c.pixels->size() < static_cast<size_t>(c.frame.width) * static_cast<size_t>(c.frame.height) * (c.mixed ? 3u : 1u))
            continue;
        const int up = scale / c.scale;
        maps.push_back({ InksOf(c, c.packTransparent), c.pixels->data(), (c.x - left) * scale - c.frame.centerX * up,
            (c.y - top) * scale - c.frame.centerY * up, c.frame.width * up, c.frame.height * up, up, c.mixed });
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

RECT Reach(const std::vector<Cell>& cells)
{
    RECT r = {};
    bool any = false;
    for (const Cell& c : cells) {
        const int scale = c.scale;
        const auto down = [scale](int v) { return v >= 0 ? v / scale : -((-v + scale - 1) / scale); };
        const int l = c.x * scale - c.frame.centerX;
        const int t = c.y * scale - c.frame.centerY;
        RECT one = { down(l), down(t), down(l + c.frame.width + scale - 1), down(t + c.frame.height + scale - 1) };
        if (c.pixels == nullptr) {
            // The game's own frame, with a soft edge around it.
            one = { c.x - c.frame.centerX1 - 1, c.y - c.frame.centerY1 - 1, c.x - c.frame.centerX1 + c.frame.width1 + 1, c.y - c.frame.centerY1 + c.frame.height1 + 1 };
        }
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
    size_t hidden = 0;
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
            hidden++;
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
    if (other == 0 && hidden == 0)
        return std::vector<uint8_t>(count, 1);
    // The engine draws those behind a wall as every other pixel.
    const std::vector<uint8_t> seen = out;
    for (const size_t i : queue) {
        const size_t w = static_cast<size_t>(width);
        const size_t x = i % w;
        if (x == 0 || x + 1 == w || i < w || i + w >= count)
            continue;
        const uint8_t opposite = seen[i] == 0 ? 1 : 0;
        const auto is = [&seen](size_t at, uint8_t what) { return seen[at] == what ? 1 : 0; };
        if (is(i - 1, opposite) + is(i + 1, opposite) + is(i - w, opposite) + is(i + w, opposite) >= 3
            && is(i - w - 1, seen[i]) + is(i - w + 1, seen[i]) + is(i + w - 1, seen[i]) + is(i + w + 1, seen[i]) >= 2)
            out[i] = 3;
    }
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
