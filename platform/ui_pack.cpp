#define NOMINMAX
#include "platform/ui_pack.h"
#include "platform/parallel.h"

#include <zlib.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <cctype>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <list>
#include <map>
#include <mutex>
#include <new>
#include <set>
#include <tuple>
#include <utility>

namespace platform::ui_pack {

namespace {

    constexpr size_t kHeader = 12;
    constexpr size_t kRecord = 16;
    constexpr uint32_t kMaxPicture = 64u << 20;
    // A full screen of it is about 50 MB; a 32-bit game has less room.
    constexpr size_t kCacheBytes = sizeof(void*) >= 8 ? 256u << 20 : 128u << 20;

    using File = std::pair<Kind, std::string>;
    using Key = std::tuple<Kind, std::string, uint32_t>; // file and offset

    struct Record {
        Piece piece;
        uint32_t offset = 0;
        uint32_t size = 0;
    };

    struct Kept {
        std::shared_ptr<const Picture> picture;
        size_t bytes = 0;
        std::list<Key>::iterator used;
    };

    struct State {
        std::mutex mutex; // the loading screen draws on its own thread
        std::map<File, std::filesystem::path> files;
        std::map<File, std::vector<Record>> tables;
        std::map<Key, Kept> kept;
        std::list<Key> order; // the last used first
        size_t bytes = 0;
        int reads = 0;
    };

    // Apart from State: asked at every draw, with a pack or without.
    std::atomic<bool> g_available = false;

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

    uint32_t U16(const unsigned char* p) { return static_cast<uint32_t>(p[0]) | static_cast<uint32_t>(p[1]) << 8; }
    uint32_t U32(const unsigned char* p) { return U16(p) | U16(p + 2) << 16; }

    // The file's table; empty, said once, when it is damaged.
    const std::vector<Record>& Table(State& s, const File& file)
    {
        const auto known = s.tables.find(file);
        if (known != s.tables.end())
            return known->second;
        std::vector<Record>& table = s.tables[file];
        const auto path = s.files.find(file);
        if (path == s.files.end())
            return table;
        std::ifstream in(path->second, std::ios::binary);
        std::array<unsigned char, kHeader> head {};
        in.read(reinterpret_cast<char*>(head.data()), kHeader);
        const size_t count = U16(&head[4]);
        std::vector<unsigned char> records(count * kRecord);
        if (!in || !std::equal(head.begin(), head.begin() + 4, "HDU1") || U16(&head[6]) != kScale
            || (count != 0 && !in.read(reinterpret_cast<char*>(records.data()), static_cast<std::streamsize>(records.size())))) {
            std::fprintf(stderr, "iwd2r: HD Pack: %s is damaged; the game's own art is used\n", path->second.string().c_str());
            return table;
        }
        table.resize(count);
        for (size_t i = 0; i < count; i++) {
            const unsigned char* const r = &records[i * kRecord];
            table[i].piece = { static_cast<int>(U16(r)), static_cast<int>(U16(r + 2)), U32(r + 4) };
            table[i].offset = U32(r + 8);
            table[i].size = U32(r + 12);
        }
        return table;
    }

    const Record* RecordOf(State& s, const File& file, int index)
    {
        const std::vector<Record>& table = Table(s, file);
        if (index < 0 || static_cast<size_t>(index) >= table.size())
            return nullptr;
        const Record& r = table[static_cast<size_t>(index)];
        return r.size == 0 || r.size > kMaxPicture || r.piece.width <= 0 || r.piece.height <= 0 ? nullptr : &r;
    }

    std::shared_ptr<const Picture> Read(const std::filesystem::path& path, const Record& r)
    {
        // Kept from one piece to the next: getting this much memory anew takes
        // about as long as the reading, and holds up the other threads.
        thread_local std::vector<unsigned char> packed;
        thread_local std::vector<unsigned char> raw;
        packed.resize(std::max<size_t>(packed.size(), r.size));
        std::ifstream in(path, std::ios::binary);
        in.seekg(static_cast<std::streamoff>(r.offset));
        if (!in.read(reinterpret_cast<char*>(packed.data()), static_cast<std::streamsize>(r.size)))
            return nullptr;
        const size_t w = static_cast<size_t>(r.piece.width) * kScale;
        const size_t h = static_cast<size_t>(r.piece.height) * kScale;
        if (w * h > kMaxPicture)
            return nullptr;
        raw.resize(std::max(raw.size(), 1 + w * h * 4));
        uLongf size = static_cast<uLongf>(1 + w * h * 4);
        if (uncompress(raw.data(), &size, packed.data(), static_cast<uLong>(r.size)) != Z_OK || size < 1)
            return nullptr;
        const size_t each = raw[0];
        if ((each != 3 && each != 4) || size != 1 + w * h * each)
            return nullptr;
        auto picture = std::make_shared<Picture>();
        picture->width = r.piece.width;
        picture->height = r.piece.height;
        picture->opaque = each == 3;
        picture->pixels.resize(w * h);
        const size_t row = w * each;
        unsigned char* bytes = raw.data() + 1;
        uint32_t* out = picture->pixels.data();
        for (size_t y = 0; y < h; y++, bytes += row, out += w) {
            if (y != 0) {
                for (size_t i = 0; i < row; i++)
                    bytes[i] = static_cast<unsigned char>(bytes[i] + bytes[i - static_cast<ptrdiff_t>(row)]);
            }
            if (each == 3) {
                for (size_t x = 0; x < w; x++)
                    out[x] = 0xFF000000u | static_cast<uint32_t>(bytes[x * 3 + 2]) << 16 | static_cast<uint32_t>(bytes[x * 3 + 1]) << 8 | bytes[x * 3];
            } else {
                for (size_t x = 0; x < w; x++)
                    out[x] = U32(bytes + x * 4);
            }
        }
        return picture;
    }

    // Among the pictures held; the ones not used for longest go.
    std::shared_ptr<const Picture> Keep(State& s, const Key& key, std::shared_ptr<const Picture> picture, int index)
    {
        s.reads++;
        if (picture == nullptr)
            std::fprintf(stderr, "iwd2r: HD Pack: piece %d of %s is damaged\n", index, s.files[{ std::get<0>(key), std::get<1>(key) }].string().c_str());
        s.order.push_front(key);
        Kept& kept = s.kept[key];
        kept = { picture, picture ? picture->pixels.size() * 4 : 0, s.order.begin() };
        s.bytes += kept.bytes;
        while (s.bytes > kCacheBytes && s.order.size() > 1) {
            const auto last = s.kept.find(s.order.back());
            s.bytes -= last->second.bytes;
            s.kept.erase(last);
            s.order.pop_back();
        }
        return picture;
    }

}

bool SetFolder(const std::string& folder)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    s.files.clear();
    s.tables.clear();
    s.kept.clear();
    s.order.clear();
    s.bytes = 0;
    s.reads = 0;
    g_available = false;
    if (folder.empty())
        return true;
    std::error_code failed;
    for (std::filesystem::directory_iterator at(std::filesystem::path(folder) / "ui", failed), end; !failed && at != end; at.increment(failed)) {
        const std::string file = Upper(at->path().filename().string());
        if (file.size() <= 4)
            continue;
        const std::string name = file.substr(0, file.size() - 4);
        if (file.compare(file.size() - 4, 4, ".HDM") == 0)
            s.files[{ Kind::Mosaic, name }] = at->path();
        else if (file.compare(file.size() - 4, 4, ".HDB") == 0)
            s.files[{ Kind::Cell, name }] = at->path();
    }
    g_available = !s.files.empty();
    return g_available;
}

bool Available() { return g_available; }

bool Has(Kind kind, const std::string& name)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    return s.files.count({ kind, Upper(name) }) != 0;
}

uint32_t Check(const std::vector<uint32_t>& argb)
{
    std::vector<unsigned char> bytes;
    bytes.reserve(argb.size() * 4);
    for (const uint32_t c : argb) {
        for (int shift = 0; shift < 32; shift += 8)
            bytes.push_back(static_cast<unsigned char>(c >> shift & 0xFF));
    }
    return static_cast<uint32_t>(crc32(0L, bytes.data(), static_cast<uInt>(bytes.size())));
}

bool Find(Kind kind, const std::string& name, int index, Piece* piece)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    const Record* const r = RecordOf(s, { kind, Upper(name) }, index);
    if (r == nullptr)
        return false;
    *piece = r->piece;
    return true;
}

std::shared_ptr<const Picture> Load(Kind kind, const std::string& name, int index)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    const File file { kind, Upper(name) };
    const Record* const r = RecordOf(s, file, index);
    if (r == nullptr)
        return nullptr;
    const Key key { kind, file.second, r->offset };
    const auto known = s.kept.find(key);
    if (known != s.kept.end()) {
        s.order.splice(s.order.begin(), s.order, known->second.used);
        return known->second.picture;
    }
    return Keep(s, key, Read(s.files[file], *r), index);
}

void Prepare(Kind kind, const std::string& name, const std::vector<int>& indices)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    const File file { kind, Upper(name) };
    struct Missing {
        Key key;
        Record record;
        int index = 0;
        std::shared_ptr<const Picture> picture;
    };
    std::vector<Missing> missing;
    std::set<Key> asked;
    for (const int index : indices) {
        const Record* const r = RecordOf(s, file, index);
        if (r == nullptr)
            continue;
        const Key key { kind, file.second, r->offset };
        if (s.kept.count(key) == 0 && asked.insert(key).second)
            missing.push_back({ key, *r, index, nullptr });
    }
    if (missing.size() < 2)
        return;
    const std::filesystem::path path = s.files[file];
    parallel::For(static_cast<int>(missing.size()), [&](int i) {
        Missing& m = missing[static_cast<size_t>(i)];
        try {
            m.picture = Read(path, m.record);
        } catch (const std::bad_alloc&) {
            // As a damaged one: the game's own is shown.
        }
    });
    for (Missing& m : missing)
        Keep(s, m.key, std::move(m.picture), m.index);
}

size_t HeldBytes()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    return s.bytes;
}

int Reads()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    return s.reads;
}

}
