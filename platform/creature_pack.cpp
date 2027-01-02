#define NOMINMAX
#include "platform/creature_pack.h"
#include "platform/pixel_rows.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iterator>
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

    // KeepPainted's.
    std::list<Painted> g_painteds;
    size_t g_paintedBytes = 0;
    uint64_t g_paintings = 0;
    // Bytes and number of them kept.
    const size_t kPaintedBytes = size_t { 48 } << 20;
    const size_t kPainteds = 160;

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
        // The paint a colour is where nothing under it stays; keep is 256, which
        // no colour's is, for every other ink.
        std::array<Paint, 256> flat;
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
            if (ink.kind == Ink::Colour && out.under == 0)
                out.flat[i] = { 0, static_cast<uint16_t>(ink.r), static_cast<uint16_t>(ink.g), static_cast<uint16_t>(ink.b) };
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

    // PutMix of two inks that leave nothing of what is under them.
    void PutFlat(Paint* p, const Paint& first, const Paint& second, uint32_t share, uint32_t cover)
    {
        const uint32_t ofA = cover * (15 - share);
        const uint32_t ofB = cover * share;
        const uint32_t rest = 225 - ofA - ofB;
#ifdef IWD2R_SSE2
        const auto times = [](const Paint* c, uint32_t by) {
            const __m128i v = _mm_loadl_epi64(reinterpret_cast<const __m128i*>(c));
            const __m128i b = _mm_shufflelo_epi16(_mm_cvtsi32_si128(static_cast<int>(by)), 0);
            return _mm_unpacklo_epi16(_mm_mullo_epi16(v, b), _mm_mulhi_epu16(v, b));
        };
        const __m128i sum = _mm_add_epi32(_mm_add_epi32(times(&first, ofA), times(&second, ofB)), times(p, rest));
        // Below 1 << 24 and never within a float's step under a whole number:
        // cut off, the quotient is the integer division's.
        __m128i q = _mm_cvttps_epi32(_mm_div_ps(_mm_cvtepi32_ps(sum), _mm_set1_ps(225.0f)));
        q = _mm_shufflehi_epi16(_mm_shufflelo_epi16(q, _MM_SHUFFLE(3, 3, 2, 0)), _MM_SHUFFLE(3, 3, 2, 0));
        _mm_storel_epi64(reinterpret_cast<__m128i*>(p), _mm_shuffle_epi32(q, _MM_SHUFFLE(3, 3, 2, 0)));
#else
        p->keep = static_cast<uint16_t>(p->keep * rest / 225);
        p->r = static_cast<uint16_t>((p->r * rest + first.r * ofA + second.r * ofB) / 225);
        p->g = static_cast<uint16_t>((p->g * rest + first.g * ofA + second.g * ofB) / 225);
        p->b = static_cast<uint16_t>((p->b * rest + first.b * ofA + second.b * ofB) / 225);
#endif
    }

    // Paints row y of the maps onto out, a row of outW, in order, and grows
    // span to what they painted.
    void DrawRow(Paint* out, int outW, const std::vector<Map>& maps, int y, Paints::Span* span)
    {
        for (const Map& m : maps) {
            if (y < m.y0 || y >= m.y0 + m.h)
                continue;
            const int up = m.up;
            const int across = m.w / up;
            const uint8_t* const row = m.pixels + static_cast<size_t>((y - m.y0) / up) * static_cast<size_t>(across);
            const size_t plane = static_cast<size_t>(across) * static_cast<size_t>(m.h / up);
            const int begin = std::max(0, -m.x0);
            const int end = std::min(m.w, outW - m.x0);
            if (begin >= end)
                continue;
            int first = end;
            int last = begin;
            // The image's own pixels, each up wide.
            const int stop = (end + up - 1) / up;
            for (int s = begin / up; s < stop; s++) {
                const uint8_t* const p = row + s;
                uint32_t mix = 0xF0;
                if (m.mixed) {
                    mix = p[2 * plane];
                    if (mix < 16) {
                        s += static_cast<int>(pixel_rows::Below16(p + 2 * plane, static_cast<size_t>(stop - s))) - 1;
                        continue;
                    }
                } else if (m.inks.ink[*p].kind == Ink::None) {
                    continue;
                }
                const int from = std::max(s * up, begin);
                const int to = std::min(s * up + up, end);
                first = std::min(first, from);
                last = to;
                const uint32_t share = mix & 15;
                const Paint& flat = m.inks.flat[p[0]];
                const Paint& second = share == 0 ? flat : m.inks.flat[p[plane]];
                for (int x = from; x < to; x++) {
                    Paint* const o = out + m.x0 + x;
                    if (flat.keep != 0 || second.keep != 0) {
                        if (m.mixed)
                            PutMix(o, m.inks.ink[p[0]], m.inks.ink[p[plane]], share, mix >> 4, m.inks.under);
                        else
                            Put(o, m.inks.ink[p[0]], m.inks.under);
                    } else if (mix == 0xF0) {
                        *o = flat;
                    } else {
                        PutFlat(o, flat, second, share, mix >> 4);
                    }
                }
            }
            if (first < last) {
                *span = span->from >= span->to ? Paints::Span { m.x0 + first, m.x0 + last } : Paints::Span { std::min(span->from, m.x0 + first), std::max(span->to, m.x0 + last) };
            }
        }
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
    m_print = static_cast<uint32_t>(crc32(0, bytes.data(), static_cast<uInt>(kHeader + count * kRecord)));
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
    g_painteds.clear();
    g_paintedBytes = 0;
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

void Paints::Reset(int w, int h)
{
    for (size_t y = 0; y < rows.size(); y++) {
        Paint* const row = at.data() + y * static_cast<size_t>(width);
        std::fill(row + rows[y].from, row + rows[y].to, Paint {});
    }
    width = w;
    rows.assign(static_cast<size_t>(h), Span {});
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    if (at.size() < count)
        at.resize(count);
}

namespace {

    // Fine, or with original Coarse, of a place.
    void PaintAll(const std::vector<Cell>& cells, bool original, int factor, const Place& place, Paints* out)
    {
        // Everything is drawn at the finest scale there is, then averaged n x n.
        int scale = factor;
        for (const Cell& c : cells)
            scale = std::max(scale, original ? 1 : c.scale);
        const int n = scale / factor;
        const int w = place.width * scale;
        const int outW = w / n;
        const int outH = place.height * scale / n;
        out->Reset(outW, outH);

        static std::vector<Map> maps; // for the main thread, as all of this
        maps.clear();
        for (const Cell& c : cells) {
            const Frame& f = c.frame;
            if (original) {
                if (c.original.size() >= static_cast<size_t>(f.width1) * static_cast<size_t>(f.height1))
                    maps.push_back({ InksOf(c, c.transparent), c.original.data(), c.x - place.left - f.centerX1, c.y - place.top - f.centerY1, f.width1, f.height1 });
                continue;
            }
            if (c.pixels == nullptr || c.pixels->size() < static_cast<size_t>(f.width) * static_cast<size_t>(f.height) * (c.mixed ? 3u : 1u))
                continue;
            const int up = scale / c.scale;
            maps.push_back({ InksOf(c, c.packTransparent), c.pixels->data(), (c.x - place.left) * scale - f.centerX * up,
                (c.y - place.top) * scale - f.centerY * up, f.width * up, f.height * up, up, c.mixed });
        }
        const auto rowOf = [&](int y) { return static_cast<size_t>(place.mirrorY ? outH - 1 - y : y); };
        const auto mirror = [&](size_t y) {
            Paints::Span& span = out->rows[y];
            if (!place.mirrorX || span.from >= span.to)
                return;
            Paint* const row = out->at.data() + y * static_cast<size_t>(outW);
            const int from = std::min(span.from, outW - span.to);
            std::reverse(row + from, row + outW - from);
            span = { outW - span.to, outW - span.from };
        };
        if (n == 1) {
            for (int y = 0; y < outH; y++) {
                const size_t at = rowOf(y);
                DrawRow(out->at.data() + at * static_cast<size_t>(outW), outW, maps, y, &out->rows[at]);
                mirror(at);
            }
            return;
        }

        // One row of the result at a time: n rows of the pack's scale, averaged.
        static std::vector<Paint> band; // without any paint between two rows
        band.resize(std::max(band.size(), static_cast<size_t>(w) * static_cast<size_t>(n)));
        for (int y = 0; y < outH; y++) {
            Paints::Span span;
            for (int sy = 0; sy < n; sy++)
                DrawRow(band.data() + static_cast<size_t>(sy) * static_cast<size_t>(w), w, maps, y * n + sy, &span);
            if (span.from >= span.to)
                continue;
            const size_t at = rowOf(y);
            const Paints::Span small { span.from / n, (span.to + n - 1) / n };
            out->rows[at] = small;
            pixel_rows::Average(out->at.data() + at * static_cast<size_t>(outW) + small.from, band.data() + small.from * n, static_cast<size_t>(w), n, static_cast<size_t>(small.to - small.from));
            mirror(at);
            for (int sy = 0; sy < n; sy++) {
                Paint* const row = band.data() + static_cast<size_t>(sy) * static_cast<size_t>(w);
                std::fill(row + span.from, row + span.to, Paint {});
            }
        }
    }

    std::vector<Paint> Whole(Paints&& paints)
    {
        paints.at.resize(static_cast<size_t>(paints.width) * paints.rows.size());
        return std::move(paints.at);
    }

    // What of a cell decides what is painted, apart from its images.
    uint64_t HashOf(const std::vector<Cell>& cells, const Place& place)
    {
        uint64_t hash = 14695981039346656037ull;
        const auto add = [&hash](uint64_t v) { hash = (hash ^ v) * 1099511628211ull; };
        add(static_cast<uint64_t>(place.width) << 32 | static_cast<uint32_t>(place.height));
        add(static_cast<uint64_t>(place.left) << 32 | static_cast<uint32_t>(place.top));
        for (const Cell& c : cells) {
            add(static_cast<uint64_t>(c.x) << 32 | static_cast<uint32_t>(c.y));
            add(reinterpret_cast<uintptr_t>(c.pixels.get()));
            uint32_t sum = 0;
            for (size_t i = 0; i < c.palette.size(); i++)
                sum += c.palette[i] * static_cast<uint32_t>(2 * i + 1);
            add(sum);
        }
        return hash;
    }

    bool Alike(const Cell& a, const Cell& b)
    {
        return a.x == b.x && a.y == b.y && a.frame.offset == b.frame.offset && a.frame.width == b.frame.width && a.frame.height == b.frame.height
            && a.frame.centerX == b.frame.centerX && a.frame.centerY == b.frame.centerY && a.frame.width1 == b.frame.width1 && a.frame.height1 == b.frame.height1
            && a.frame.centerX1 == b.frame.centerX1 && a.frame.centerY1 == b.frame.centerY1 && a.pixels == b.pixels && a.scale == b.scale && a.mixed == b.mixed
            && a.transparent == b.transparent && a.packTransparent == b.packTransparent && a.key == b.key && a.blend == b.blend && a.trans == b.trans
            && a.palette == b.palette && a.original == b.original;
    }

}

std::vector<Paint> Fine(const std::vector<Cell>& cells, int factor, int left, int top, int width, int height)
{
    Paints out;
    PaintAll(cells, false, factor, { left, top, width, height }, &out);
    return Whole(std::move(out));
}

std::vector<Paint> Coarse(const std::vector<Cell>& cells, int left, int top, int width, int height)
{
    Paints out;
    PaintAll(cells, true, 1, { left, top, width, height }, &out);
    return Whole(std::move(out));
}

bool Painted::Is(const std::vector<Cell>& cells, const Place& place, uint64_t hash) const
{
    return m_hash == hash && m_place.left == place.left && m_place.top == place.top && m_place.width == place.width && m_place.height == place.height
        && m_place.mirrorX == place.mirrorX && m_place.mirrorY == place.mirrorY && std::equal(m_cells.begin(), m_cells.end(), cells.begin(), cells.end(), Alike);
}

size_t Painted::Bytes() const
{
    size_t bytes = (m_coarse.at.capacity() + m_fine.at.capacity()) * sizeof(Paint);
    for (const Cell& c : m_cells)
        bytes += c.original.size() + (c.pixels != nullptr ? c.pixels->size() : 0);
    return bytes;
}

const Paints& Painted::CoarseOnes()
{
    if (!m_haveCoarse) {
        const size_t before = Bytes();
        PaintAll(m_cells, true, 1, m_place, &m_coarse);
        m_haveCoarse = true;
        g_paintedBytes += Bytes() - before;
    }
    return m_coarse;
}

const Paints& Painted::FineOnes(int factor)
{
    if (m_factor != factor) {
        const size_t before = Bytes();
        PaintAll(m_cells, false, factor, m_place, &m_fine);
        m_factor = factor;
        g_paintedBytes += Bytes() - before;
    }
    return m_fine;
}

Painted& KeepPainted(std::vector<Cell>& cells, const Place& place)
{
    const uint64_t hash = HashOf(cells, place);
    g_paintings++;
    // The last used are in front.
    for (auto it = g_painteds.begin(); it != g_painteds.end(); ++it) {
        if (it->Is(cells, place, hash)) {
            g_painteds.splice(g_painteds.begin(), g_painteds, it);
            it->m_used = g_paintings;
            return *it;
        }
    }
    while (g_painteds.size() > 1 && g_paintedBytes > kPaintedBytes) {
        g_paintedBytes -= g_painteds.back().Bytes();
        g_painteds.pop_back();
    }
    // One that was not used for long gives its memory to the new one.
    if (g_painteds.size() < kPainteds && (g_painteds.empty() || g_paintings - g_painteds.back().m_used < kPainteds))
        g_painteds.emplace_front();
    else
        g_painteds.splice(g_painteds.begin(), g_painteds, std::prev(g_painteds.end()));
    Painted& p = g_painteds.front();
    g_paintedBytes -= p.Bytes();
    p.m_cells.swap(cells);
    g_paintedBytes += p.Bytes();
    p.m_place = place;
    p.m_hash = hash;
    p.m_used = g_paintings;
    p.m_haveCoarse = false;
    p.m_factor = 0;
    return p;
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

namespace {

    const uint8_t kUnknown = 0xFF; // for Visible: the original frames do not cover it
    const uint8_t kWanted = 0xFE; // the same, and its answer is wanted

    // The engine draws those behind a wall as every other pixel: 3 for the
    // pixels of such a pattern of 0 and 1.
    void Dithers(const Paints& coarse, int width, std::vector<uint8_t>* out)
    {
        static std::vector<uint8_t> seen;
        seen = *out;
        const size_t w = static_cast<size_t>(width);
        for (size_t y = 1; y + 1 < coarse.rows.size(); y++) {
            const Paints::Span& span = coarse.rows[y];
            const size_t end = y * w + static_cast<size_t>(std::min(span.to, width - 1));
            for (size_t i = y * w + static_cast<size_t>(std::max(span.from, 1)); i < end; i++) {
                if (seen[i] > 1)
                    continue;
                const uint8_t opposite = seen[i] == 0 ? 1 : 0;
                const auto is = [](size_t at, uint8_t what) { return seen[at] == what ? 1 : 0; };
                if (is(i - 1, opposite) + is(i + 1, opposite) + is(i - w, opposite) + is(i + w, opposite) >= 3
                    && is(i - w - 1, seen[i]) + is(i - w + 1, seen[i]) + is(i + w - 1, seen[i]) + is(i + w + 1, seen[i]) >= 2)
                    (*out)[i] = 3;
            }
        }
    }

    // Unknown pixels take the answer of the nearest one that has any, until
    // wanted of kWanted have it.
    void Flood(const Paints& coarse, int width, size_t wanted, std::vector<uint8_t>* out)
    {
        const size_t w = static_cast<size_t>(width);
        const size_t count = w * coarse.rows.size();
        uint8_t* const o = out->data();
        static std::vector<size_t> queue;
        queue.clear();
        // Those with an answer that have an unknown one beside them, in order.
        const auto edge = [&](size_t i) {
            if (o[i] >= kWanted || o[i] == 2)
                return;
            if ((i > 0 && o[i - 1] >= kWanted) || (i + 1 < count && o[i + 1] >= kWanted) || (i >= w && o[i - w] >= kWanted) || (i + w < count && o[i + w] >= kWanted))
                queue.push_back(i);
        };
        for (size_t y = 0; y < coarse.rows.size(); y++) {
            size_t i = y * w + static_cast<size_t>(coarse.rows[y].from);
            const size_t end = y * w + static_cast<size_t>(coarse.rows[y].to);
#ifdef IWD2R_SSE2
            for (; i + 16 <= end; i += 16) {
                if (i < w || i + w + 16 > count) {
                    for (size_t j = i; j < i + 16; j++)
                        edge(j);
                    continue;
                }
                const auto unknown = [&](size_t at) { return static_cast<unsigned>(_mm_movemask_epi8(_mm_loadu_si128(reinterpret_cast<const __m128i*>(o + at)))); };
                unsigned found = ~unknown(i) & (unknown(i - 1) | unknown(i + 1) | unknown(i - w) | unknown(i + w)) & 0xFFFFu;
                for (size_t j = i; found != 0; j++, found >>= 1) {
                    if ((found & 1) != 0)
                        edge(j);
                }
            }
#endif
            for (; i < end; i++)
                edge(i);
        }
        for (size_t at = 0; at < queue.size() && wanted != 0; at++) {
            const size_t i = queue[at];
            const size_t x = i % w;
            const auto reach = [&](bool inside, size_t to) {
                if (inside && o[to] >= kWanted) {
                    wanted -= o[to] == kWanted ? 1 : 0;
                    o[to] = o[i];
                    queue.push_back(to);
                }
            };
            reach(x > 0, i - 1);
            reach(x + 1 < w, i + 1);
            reach(i >= w, i - w);
            reach(i + w < count, i + w);
        }
    }

}

namespace {

    // Judge, and what it counted.
    bool JudgeAll(const Paints& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height, std::vector<uint8_t>* out, pixel_rows::Found* all)
    {
        const size_t w = static_cast<size_t>(width);
        out->resize(w * static_cast<size_t>(height));
        pixel_rows::Found found;
        for (size_t y = 0; y < static_cast<size_t>(height); y++) {
            const size_t row = y * w;
            const size_t from = static_cast<size_t>(coarse.rows[y].from);
            const size_t to = static_cast<size_t>(coarse.rows[y].to);
            pixel_rows::Changed(before.data() + row, after.data() + row, from, out->data() + row, &found);
            pixel_rows::Compare(coarse.at.data() + row + from, before.data() + row + from, after.data() + row + from, to - from, out->data() + row + from, &found);
            pixel_rows::Changed(before.data() + row + to, after.data() + row + to, w - to, out->data() + row + to, &found);
        }
        *all = found;
        if (found.other * 4 > found.drawn)
            return false;
        // Without a pixel that a wall took there is no such pattern.
        if (found.shown != 0 && found.shown < found.drawn)
            Dithers(coarse, width, out);
        return true;
    }

}

bool Judge(const Paints& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height, std::vector<uint8_t>* out, bool* shown)
{
    pixel_rows::Found found;
    const bool judged = JudgeAll(coarse, before, after, width, height, out, &found);
    *shown = found.shown != 0;
    return judged;
}

void Spread(const Paints& coarse, const Paints& fine, int factor, int width, int height, std::vector<uint8_t>* out)
{
    const size_t f = static_cast<size_t>(factor);
    const size_t w = static_cast<size_t>(width);
    size_t wanted = 0;
    for (size_t y = 0; y < static_cast<size_t>(height); y++) {
        size_t from = w;
        size_t to = 0;
        for (size_t row = y * f; row < (y + 1) * f; row++) {
            const Paints::Span& span = fine.rows[row];
            if (span.from < span.to) {
                from = std::min(from, static_cast<size_t>(span.from) / f);
                to = std::max(to, (static_cast<size_t>(span.to) + f - 1) / f);
            }
        }
        const Paint* const paints = fine.at.data() + y * f * static_cast<size_t>(fine.width);
        uint8_t* const o = out->data() + y * w;
        for (size_t x = from; x < to; x++) {
#ifdef IWD2R_SSE2
            // Inside the creature nothing is unknown.
            while (x + 16 <= to && _mm_movemask_epi8(_mm_loadu_si128(reinterpret_cast<const __m128i*>(o + x))) == 0)
                x += 16;
            if (x == to)
                break;
#endif
            if (o[x] == kUnknown && !(factor == 1 ? paints[x].Nothing() : pixel_rows::AllNothing(paints + x * f, static_cast<size_t>(fine.width), factor))) {
                o[x] = kWanted;
                wanted++;
            }
        }
    }
    Flood(coarse, width, wanted, out);
}

std::vector<uint8_t> Visible(const std::vector<Paint>& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height)
{
    Paints paints;
    paints.at = coarse;
    paints.width = width;
    paints.rows.assign(static_cast<size_t>(height), { 0, width });
    std::vector<uint8_t> out;
    if (!Visible(paints, before, after, width, height, &out))
        return {};
    return out;
}

bool Visible(const Paints& coarse, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int width, int height, std::vector<uint8_t>* out)
{
    pixel_rows::Found found;
    if (!JudgeAll(coarse, before, after, width, height, out, &found))
        return false;
    // All of it shows, or nothing does: so does what is beside it.
    if (found.other == 0 && (found.shown == found.drawn || found.shown == 0)) {
        std::fill(out->begin(), out->end(), static_cast<uint8_t>(found.shown != 0 ? 1 : 0));
        return true;
    }
    Flood(coarse, width, out->size(), out);
    std::replace(out->begin(), out->end(), kUnknown, uint8_t { 2 });
    return true;
}
}
