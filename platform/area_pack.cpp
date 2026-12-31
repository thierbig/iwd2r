#define NOMINMAX
#include "platform/area_pack.h"
#include "platform/affinity.h"

#include "platform/png.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <chrono>
#include <condition_variable>
#include <deque>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iostream>
#include <list>
#include <map>
#include <mutex>
#include <thread>
#include <tuple>
#include <unordered_map>
#include <utility>

namespace platform::area_pack {

namespace {

    constexpr size_t kHeader = 12;
    constexpr size_t kRecord = 8;
    constexpr uint32_t kMaxTile = 4u << 20;
    // The largest view (853x480 pixels at factor 4, 1280x720 at 2) needs 40 MB.
    constexpr size_t kCacheBytes = 96u << 20;

    using Key = std::tuple<std::string, int, int>; // tile set, index, factor
    struct KeyHash {
        size_t operator()(const Key& key) const { return std::hash<std::string>()(std::get<0>(key)) ^ (static_cast<size_t>(std::get<1>(key)) * 8 + static_cast<size_t>(std::get<2>(key))) * 0x9E3779B1u; }
    };

    struct Record {
        uint32_t offset = 0;
        uint32_t size = 0;
    };

    // One .HDT: its table; the pictures stay on disk.
    struct File {
        std::ifstream in;
        std::vector<Record> tiles;
        // It is there but could not be opened: when to try again.
        bool shut = false;
        std::chrono::steady_clock::time_point retry;
    };

    struct Entry {
        std::shared_ptr<const Tile> tile;
        size_t bytes = 0;
        std::list<Key>::iterator used;
    };

    uint32_t U32(const unsigned char* p) { return static_cast<uint32_t>(p[0]) | static_cast<uint32_t>(p[1]) << 8 | static_cast<uint32_t>(p[2]) << 16 | static_cast<uint32_t>(p[3]) << 24; }

    // The mean of n x n pixels for every pixel of the result.
    std::vector<uint32_t> Shrink(const std::vector<uint32_t>& in, int side, int n)
    {
        const int out = side / n;
        std::vector<uint32_t> small(static_cast<size_t>(out) * static_cast<size_t>(out));
        const uint32_t area = static_cast<uint32_t>(n * n);
        for (int y = 0; y < out; y++) {
            for (int x = 0; x < out; x++) {
                uint32_t r = 0;
                uint32_t g = 0;
                uint32_t b = 0;
                for (int sy = 0; sy < n; sy++) {
                    const uint32_t* const row = in.data() + static_cast<size_t>(y * n + sy) * static_cast<size_t>(side) + static_cast<size_t>(x * n);
                    for (int sx = 0; sx < n; sx++) {
                        r += row[sx] >> 16 & 0xFF;
                        g += row[sx] >> 8 & 0xFF;
                        b += row[sx] & 0xFF;
                    }
                }
                small[static_cast<size_t>(y) * static_cast<size_t>(out) + static_cast<size_t>(x)] = (r + area / 2) / area << 16 | (g + area / 2) / area << 8 | (b + area / 2) / area;
            }
        }
        return small;
    }

    class Reader {
    public:
        ~Reader() { Stop(); }

        void Start(const std::filesystem::path& folder)
        {
            m_folder = folder;
            m_stop = false;
            m_thread = std::thread([this] {
                RunAnywhere();
                Run();
            });
        }

        void Stop()
        {
            {
                const std::lock_guard<std::mutex> hold(m_mutex);
                m_stop = true;
                m_wanted.clear();
            }
            m_wake.notify_all();
            if (m_thread.joinable())
                m_thread.join();
            m_done.clear();
            m_files.clear();
        }

        // What the frame is missing, in its order; replaces what was still waiting.
        void Want(std::deque<Key> keys)
        {
            {
                const std::lock_guard<std::mutex> hold(m_mutex);
                m_wanted = std::move(keys);
                if (m_busy)
                    m_wanted.erase(std::remove(m_wanted.begin(), m_wanted.end(), m_current), m_wanted.end());
            }
            m_wake.notify_one();
        }

        std::vector<std::pair<Key, std::shared_ptr<const Tile>>> Take()
        {
            const std::lock_guard<std::mutex> hold(m_mutex);
            return std::exchange(m_done, {});
        }

        void Finish()
        {
            std::unique_lock<std::mutex> hold(m_mutex);
            m_idle.wait(hold, [this] { return m_wanted.empty() && !m_busy; });
        }

    private:
        void Run()
        {
            std::unique_lock<std::mutex> hold(m_mutex);
            for (;;) {
                m_wake.wait(hold, [this] { return m_stop || !m_wanted.empty(); });
                if (m_stop)
                    return;
                const Key key = m_wanted.front();
                m_current = key;
                m_wanted.pop_front();
                m_busy = true;
                hold.unlock();
                std::shared_ptr<const Tile> tile;
                const bool answered = Read(key, &tile);
                hold.lock();
                m_busy = false;
                if (answered)
                    m_done.emplace_back(key, std::move(tile));
                if (m_wanted.empty())
                    m_idle.notify_all();
            }
        }

        File& Open(const std::string& name)
        {
            const auto known = m_files.find(name);
            if (known != m_files.end() && (!known->second.shut || std::chrono::steady_clock::now() < known->second.retry))
                return known->second;
            File& file = m_files[name];
            const std::filesystem::path path = m_folder / (name + ".HDT");
            file.in.clear();
            file.in.open(path, std::ios::binary);
            if (!file.in) {
                // Most tile sets have none. One that something else holds for
                // a moment must not cost the map for as long as the game runs.
                std::error_code failed;
                if (std::filesystem::exists(path, failed)) {
                    if (!file.shut)
                        std::cerr << "areas: " << name << ".HDT cannot be opened; it is tried again" << std::endl;
                    file.shut = true;
                    file.retry = std::chrono::steady_clock::now() + std::chrono::milliseconds(500);
                }
                return file;
            }
            file.shut = false;
            std::array<unsigned char, kHeader> head {};
            file.in.read(reinterpret_cast<char*>(head.data()), kHeader);
            const size_t count = static_cast<size_t>(head[4]) | static_cast<size_t>(head[5]) << 8;
            std::vector<unsigned char> table(count * kRecord);
            if (file.in && std::equal(head.begin(), head.begin() + 4, "HDT1") && head[6] == kScale && head[7] == 0
                && file.in.read(reinterpret_cast<char*>(table.data()), static_cast<std::streamsize>(table.size()))) {
                file.tiles.resize(count);
                for (size_t i = 0; i < count; i++)
                    file.tiles[i] = { U32(&table[i * kRecord]), U32(&table[i * kRecord + 4]) };
            } else {
                std::cerr << "areas: " << name << ".HDT is damaged; the game's own map is used" << std::endl;
            }
            return file;
        }

        // Null when the pack has no such tile. False when that is not known yet.
        bool Read(const Key& key, std::shared_ptr<const Tile>* out)
        {
            const auto& [name, index, factor] = key;
            File& file = Open(name);
            if (file.shut)
                return false;
            if (index < 0 || static_cast<size_t>(index) >= file.tiles.size())
                return true;
            const Record& r = file.tiles[static_cast<size_t>(index)];
            if (r.size == 0 || r.size > kMaxTile)
                return true;
            std::vector<unsigned char> bytes(r.size);
            file.in.clear();
            file.in.seekg(static_cast<std::streamoff>(r.offset));
            auto tile = std::make_shared<Tile>();
            int w = 0;
            int h = 0;
            if (!file.in.read(reinterpret_cast<char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()))
                || !ReadPng(std::move(bytes), &tile->pixels, &w, &h) || w != kTile * kScale || h != kTile * kScale) {
                std::cerr << "areas: tile " << index << " of " << name << ".HDT is damaged" << std::endl;
                return true;
            }
            tile->factor = factor;
            if (factor != kScale)
                tile->pixels = Shrink(tile->pixels, kTile * kScale, kScale / factor);
            *out = std::move(tile);
            return true;
        }

        std::filesystem::path m_folder;
        std::map<std::string, File> m_files; // the thread's own
        std::thread m_thread;
        std::mutex m_mutex;
        std::condition_variable m_wake;
        std::condition_variable m_idle;
        std::deque<Key> m_wanted;
        std::vector<std::pair<Key, std::shared_ptr<const Tile>>> m_done;
        Key m_current;
        bool m_busy = false;
        bool m_stop = false;
    };

    struct State {
        bool available = false;
        std::unordered_map<Key, Entry, KeyHash> tiles;
        std::list<Key> used; // the most recent first
        size_t bytes = 0;
        std::deque<Key> missing; // this frame's
        Reader reader; // last: its thread ends first
    };

    State& S()
    {
        static State s;
        return s;
    }

    void Collect(State& s)
    {
        for (auto& [key, tile] : s.reader.Take()) {
            if (s.tiles.count(key) != 0)
                continue;
            Entry entry;
            entry.bytes = tile ? tile->pixels.size() * sizeof(uint32_t) : 0;
            entry.tile = std::move(tile);
            s.used.push_front(key);
            entry.used = s.used.begin();
            s.bytes += entry.bytes;
            s.tiles.emplace(key, std::move(entry));
        }
        while (s.bytes > kCacheBytes && s.used.size() > 1) {
            const auto last = s.tiles.find(s.used.back());
            s.bytes -= last->second.bytes;
            s.tiles.erase(last);
            s.used.pop_back();
        }
    }

}

bool SetFolder(const std::string& folder)
{
    State& s = S();
    s.reader.Stop();
    s.available = false;
    s.tiles.clear();
    s.used.clear();
    s.bytes = 0;
    s.missing.clear();
    if (folder.empty())
        return true;
    const std::filesystem::path areas = std::filesystem::path(folder) / "areas";
    std::error_code failed;
    for (std::filesystem::directory_iterator at(areas, failed), end; !failed && at != end; at.increment(failed)) {
        if (at->path().extension() == ".HDT") {
            s.available = true;
            s.reader.Start(areas);
            return true;
        }
    }
    return false;
}

bool Available() { return S().available; }

std::shared_ptr<const Tile> Find(const std::string& tileset, int index, int factor)
{
    State& s = S();
    if (!s.available || (factor != 1 && factor != 2 && factor != 4))
        return nullptr;
    // Resource names only: nothing that could leave the folder.
    for (const char c : tileset) {
        if (std::isalnum(static_cast<unsigned char>(c)) == 0 && c != '_' && c != '-' && c != '#')
            return nullptr;
    }
    const Key key { tileset, index, factor };
    const auto known = s.tiles.find(key);
    if (known == s.tiles.end()) {
        s.missing.push_back(key);
        return nullptr;
    }
    s.used.splice(s.used.begin(), s.used, known->second.used);
    return known->second.tile;
}

void BeginFrame()
{
    State& s = S();
    if (!s.available)
        return;
    Collect(s);
    std::deque<Key> want;
    for (Key& key : s.missing) {
        if (s.tiles.count(key) == 0)
            want.push_back(std::move(key));
    }
    s.missing.clear();
    s.reader.Want(std::move(want));
}

void Finish()
{
    State& s = S();
    if (!s.available)
        return;
    BeginFrame();
    s.reader.Finish();
    Collect(s);
}

size_t Held() { return S().bytes; }

}
