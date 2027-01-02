#define NOMINMAX
#include "platform/limb_motion.h"

#include "platform/parallel.h"
#include "platform/replay.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cctype>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <future>
#include <iostream>
#include <iterator>
#include <list>
#include <memory>
#include <optional>
#include <utility>
#include <zlib.h>

namespace platform::limb_motion {

namespace pack = creature_pack;

namespace {

    // A place, an angle and a length that an image can have; no NaN passes.
    bool Sane(const float (&pose)[4])
    {
        return std::all_of(pose, pose + 4, [](float v) { return std::abs(v) < 4096; }) && pose[3] >= 1;
    }

}

bool File::Parse(const std::vector<uint8_t>& bytes)
{
    m_steps.clear();
    if (bytes.size() < 12 || std::memcmp(bytes.data(), "I2M1", 4) != 0)
        return false;
    uint32_t size = 0;
    std::memcpy(&size, bytes.data() + 4, 4);
    std::memcpy(&m_art, bytes.data() + 8, 4);
    if (size < 4 || size > 64u << 20)
        return false;
    std::vector<uint8_t> raw(size);
    uLongf got = size;
    if (uncompress(raw.data(), &got, bytes.data() + 12, static_cast<uLong>(bytes.size() - 12)) != Z_OK || got != size)
        return false;
    m_bytes = size;
    size_t at = 0;
    const auto take = [&](void* to, size_t n) {
        if (raw.size() - at < n)
            return false;
        std::memcpy(to, raw.data() + at, n);
        at += n;
        return true;
    };
    uint32_t count = 0;
    bool whole = take(&count, 4);
    for (uint32_t i = 0; whole && i < count; i++) {
        uint16_t frames[2];
        int16_t corner[2];
        uint8_t sizes[4]; // columns, rows, stiff, nothing
        Step s;
        whole = take(frames, 4) && take(corner, 4) && take(sizes, 4) && sizes[0] > 0 && sizes[1] > 0 && (sizes[2] == 0 || (take(s.pose, sizeof s.pose) && Sane(s.pose[0]) && Sane(s.pose[1])));
        if (!whole)
            break;
        s.left = corner[0];
        s.top = corner[1];
        s.columns = sizes[0];
        s.rows = sizes[1];
        s.stiff = sizes[2] != 0;
        s.grid.resize(static_cast<size_t>(s.columns) * static_cast<size_t>(s.rows) * 5);
        whole = take(s.grid.data(), s.grid.size());
        if (whole)
            m_steps.emplace(static_cast<uint32_t>(frames[0]) << 16 | frames[1], std::move(s));
    }
    if (!whole)
        m_steps.clear();
    return whole;
}

uint32_t OwnPrint(const void* entries, size_t bytes)
{
    return static_cast<uint32_t>(crc32(0, static_cast<const Bytef*>(entries), static_cast<uInt>(bytes)));
}

const Step* File::Find(int from, int to, bool* reversed) const
{
    const auto key = [](int a, int b) { return static_cast<uint32_t>(a) << 16 | static_cast<uint32_t>(b); };
    auto it = m_steps.find(key(from, to));
    *reversed = it == m_steps.end();
    if (*reversed)
        it = m_steps.find(key(to, from));
    return it == m_steps.end() ? nullptr : &it->second;
}

const Poses::Pose& Poses::At(int64_t thing, const std::string& cell, int frame, int64_t tick)
{
    constexpr int64_t kAbsent = 8; // as smooth_motion::Tracks has it
    if (tick - m_purged > 300) {
        m_purged = tick;
        for (auto it = m_poses.begin(); it != m_poses.end();)
            it = tick - it->second.seen > kAbsent ? m_poses.erase(it) : std::next(it);
    }
    Pose& p = m_poses[std::to_string(thing) + ' ' + cell];
    if (p.frame < 0 || tick - p.seen > kAbsent || tick < p.seen) {
        p = { frame, -1, tick, 2, 2, tick };
    } else if (p.frame != frame) {
        // A hasted creature changes its pose every tick, one that stands every
        // fourth. After a rest it goes on as it did before.
        const int64_t passed = tick - p.since;
        const int span = passed <= 4 ? static_cast<int>(std::max<int64_t>(passed, 1)) : p.usual;
        p = { frame, p.frame, tick, span, span, tick };
    }
    p.seen = tick;
    return p;
}

double Progress(const Poses::Pose& pose, double tau)
{
    return pose.last < 0 ? 1.0 : std::clamp((tau - static_cast<double>(pose.since)) / pose.span, 0.0, 1.0);
}

namespace {

    std::atomic<bool> g_on { true };
    std::string g_folder;
    int g_count = 0;

    // A BAM's maps: on their way from the disk, there, or none.
    struct Entry {
        std::future<std::shared_ptr<const File>> coming;
        std::shared_ptr<const File> file;
        uint64_t used = 0; // the frame
        bool told = false; // that they are for other art
    };
    std::unordered_map<std::string, Entry> g_files;
    uint64_t g_frame = 0;
    size_t g_bytes = 0;
    constexpr size_t kBytes = 96u << 20;

    std::shared_ptr<const File> Read(const std::filesystem::path& path)
    {
        std::ifstream in(path, std::ios::binary);
        if (!in) {
            if (std::getenv("IWD2R_SMOOTH_TRACE") != nullptr)
                std::cerr << "limbs: no " << path.filename().string() << std::endl;
            return nullptr;
        }
        auto file = std::make_shared<File>();
        if (file->Parse({ std::istreambuf_iterator<char>(in), {} }))
            return file;
        std::cerr << "limbs: " << path.filename().string() << " is damaged; its poses are not joined" << std::endl;
        return nullptr;
    }

}

bool ParseOption(const std::string& text, bool* on)
{
    std::string word(text);
    std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    *on = word == "on" || word == "1";
    return *on || word == "off" || word == "0";
}

bool SetFolder(const std::string& folder)
{
    g_files.clear();
    g_bytes = 0;
    g_folder.clear();
    std::error_code failed;
    for (std::filesystem::directory_iterator at(folder, failed), end; !folder.empty() && !failed && at != end; at.increment(failed)) {
        if (at->path().extension() == ".I2M") {
            g_folder = folder;
            return true;
        }
    }
    return folder.empty();
}

bool HasFolder() { return !g_folder.empty(); }
void SetOn(bool on) { g_on = on; }

bool Toggle()
{
    g_on = !g_on;
    return g_on;
}

bool Chosen() { return g_on && HasFolder(); }
bool On() { return Chosen(); }

int TakeCount() { return std::exchange(g_count, 0); }

void BeginFrame()
{
    g_frame++;
    // Nothing of a file is in use between two frames.
    while (g_bytes > kBytes) {
        auto oldest = g_files.end();
        for (auto it = g_files.begin(); it != g_files.end(); ++it) {
            if (it->second.file != nullptr && (oldest == g_files.end() || it->second.used < oldest->second.used))
                oldest = it;
        }
        if (oldest == g_files.end())
            return;
        g_bytes -= oldest->second.file->Bytes();
        g_files.erase(oldest);
    }
}

const File* Open(const std::string& name)
{
    auto [it, fresh] = g_files.try_emplace(name);
    Entry& e = it->second;
    e.used = g_frame;
    if (fresh) {
        // Names are the resources': nothing that could leave the folder.
        if (std::any_of(name.begin(), name.end(), [](unsigned char c) { return std::isalnum(c) == 0 && c != '_' && c != '-' && c != '#'; }))
            return nullptr;
        // Beside the game, which does not wait: until they are there the poses
        // change as they did. A replay is the same each time.
        const std::filesystem::path path = std::filesystem::path(g_folder) / (name + ".I2M");
        e.coming = std::async(replay::Active() ? std::launch::deferred : std::launch::async, [path] { return Read(path); });
        if (replay::Active())
            e.coming.wait();
    }
    if (e.coming.valid() && e.coming.wait_for(std::chrono::seconds(0)) == std::future_status::ready) {
        e.file = e.coming.get();
        g_bytes += e.file != nullptr ? e.file->Bytes() : 0;
    }
    return e.file.get();
}

bool Fits(const File& maps, const std::string& name, uint32_t art)
{
    if (maps.Art() == art)
        return true;
    if (const auto it = g_files.find(name); it != g_files.end() && !std::exchange(it->second.told, true))
        std::cerr << "limbs: " << name << ".I2M is for other art; its poses are not joined" << std::endl;
    return false;
}

namespace {

    // Four floats at once: cover (256 less Paint::keep), r, g, b. Plain loops,
    // which GCC, Clang and MSVC each make one instruction of.
    struct Four {
        float v[4];
        float operator[](int i) const { return v[i]; }
        Four& operator+=(const Four& o)
        {
            for (int i = 0; i < 4; i++)
                v[i] += o.v[i];
            return *this;
        }
    };
    inline Four operator+(Four a, const Four& b) { return a += b; }
    inline Four operator-(Four a, const Four& b)
    {
        for (int i = 0; i < 4; i++)
            a.v[i] -= b.v[i];
        return a;
    }
    inline Four operator*(Four a, float by)
    {
        for (float& v : a.v)
            v *= by;
        return a;
    }
    inline Four Load(const pack::Paint* p)
    {
        return { { static_cast<float>(p->keep), static_cast<float>(p->r), static_cast<float>(p->g), static_cast<float>(p->b) } };
    }

    constexpr int kBlock = 8;

    // A cell's image painted on nothing, at the pack's scale. keep holds the
    // cover instead, so that all zero is nothing.
    struct Layer {
        int w = 0;
        int h = 0;
        int cx = 0;
        int cy = 0;
        std::vector<pack::Paint> at;
        int blocksX = 0;
        int blocksY = 0;
        std::vector<uint8_t> any; // whether a block of kBlock squared has any
        RECT inside {}; // the game's own frame in it, less its soft sides

        bool Any(int x0, int y0, int x1, int y1) const // in its pixels, inclusive
        {
            if (x1 < 0 || y1 < 0 || x0 >= w || y0 >= h)
                return false;
            x0 = std::max(x0, 0) / kBlock;
            y0 = std::max(y0, 0) / kBlock;
            x1 = std::min(x1, w - 1) / kBlock;
            y1 = std::min(y1, h - 1) / kBlock;
            for (int y = y0; y <= y1; y++) {
                for (int x = x0; x <= x1; x++) {
                    if (any[static_cast<size_t>(y * blocksX + x)] != 0)
                        return true;
                }
            }
            return false;
        }
        // Where a way from own to to may end: on the same side of one that is
        // cut off straight, as the next tile goes on there.
        struct Fence {
            float low = -1e9f;
            float high = 1e9f;
            float operator()(float own, float to) const { return own < low || own > high ? own : std::clamp(to, low, high); }
        };
        Fence Sides(bool across) const
        {
            const int length = across ? w : h;
            const int width = across ? h : w;
            const int low = across ? inside.left : inside.top;
            const int high = (across ? inside.right : inside.bottom) - 1;
            const int from = across ? inside.top : inside.left;
            const int to = across ? inside.bottom : inside.right;
            Fence f;
            if (low < 0 || high >= length || low >= high || from < 0 || to > width || from >= to)
                return f;
            const auto cut = [&](int line) {
                int has = 0;
                for (int i = from; i < to; i++)
                    has += at[static_cast<size_t>(across ? i : line) * static_cast<size_t>(w) + static_cast<size_t>(across ? line : i)].keep >= 128 ? 1 : 0;
                return has * 2 >= to - from;
            };
            if (cut(low))
                f.low = static_cast<float>(low);
            if (cut(high))
                f.high = static_cast<float>(high);
            return f;
        }
        // Between four pixels, times by.
        Four Tap(float x, float y, float by) const
        {
            const int ix = static_cast<int>(std::floor(x));
            const int iy = static_cast<int>(std::floor(y));
            if (ix < -1 || iy < -1 || ix >= w || iy >= h)
                return Four {};
            const float fx = x - static_cast<float>(ix);
            const float fy = y - static_cast<float>(iy);
            const pack::Paint* const p = at.data() + static_cast<ptrdiff_t>(iy) * w + ix;
            if (ix >= 0 && iy >= 0 && ix + 1 < w && iy + 1 < h)
                return ((Load(p) * (1 - fx) + Load(p + 1) * fx) * (1 - fy) + (Load(p + w) * (1 - fx) + Load(p + w + 1) * fx) * fy) * by;
            const auto one = [&](int dx, int dy) { return ix + dx >= 0 && ix + dx < w && iy + dy >= 0 && iy + dy < h ? Load(p + dy * w + dx) : Four {}; };
            return ((one(0, 0) * (1 - fx) + one(1, 0) * fx) * (1 - fy) + (one(0, 1) * (1 - fx) + one(1, 1) * fx) * fy) * by;
        }
    };

    struct Kept {
        pack::Image pixels;
        std::shared_ptr<const std::vector<uint32_t>> colours;
        std::vector<uint32_t> palette;
        pack::Blend blend = pack::Blend::Plain;
        int trans = 0;
        Layer layer;
    };
    std::list<Kept> g_kept; // last used in front
    size_t g_keptBytes = 0;
    constexpr size_t kKeptBytes = 96u << 20;

    size_t g_hold = 2; // the last used ones that a creature is painted from
    void Hold(size_t layers) { g_hold = std::max<size_t>(layers, 2); }

    // Which blocks of it have any.
    void Mark(Layer* l)
    {
        l->blocksX = (l->w + kBlock - 1) / kBlock;
        l->blocksY = (l->h + kBlock - 1) / kBlock;
        l->any.assign(static_cast<size_t>(l->blocksX) * static_cast<size_t>(l->blocksY), 0);
        for (int y = 0; y < l->h; y++) {
            for (int x = 0; x < l->w; x++) {
                if (l->at[static_cast<size_t>(y) * static_cast<size_t>(l->w) + static_cast<size_t>(x)].keep != 0)
                    l->any[static_cast<size_t>(y / kBlock * l->blocksX + x / kBlock)] = 1;
            }
        }
    }

    const Layer& LayerOf(const pack::Cell& c)
    {
        for (auto it = g_kept.begin(); it != g_kept.end(); ++it) {
            if (it->pixels == c.pixels && it->colours == c.colours && it->blend == c.blend && it->trans == c.trans && it->palette == c.palette) {
                g_kept.splice(g_kept.begin(), g_kept, it);
                return it->layer;
            }
        }
        while (g_kept.size() > g_hold && g_keptBytes > kKeptBytes) {
            g_keptBytes -= g_kept.back().layer.at.size() * sizeof(pack::Paint);
            g_kept.pop_back();
        }
        g_kept.push_front({ c.pixels, c.colours, c.palette, c.blend, c.trans, {} });
        Layer& l = g_kept.front().layer;
        l.w = c.frame.width;
        l.h = c.frame.height;
        l.cx = c.frame.centerX;
        l.cy = c.frame.centerY;
        l.at.resize(static_cast<size_t>(l.w) * static_cast<size_t>(l.h));
        // The pictures have a margin around the game's own frame; where they
        // are made from it (glow.cpp) its outermost pixels are soft as well.
        const int soft = c.colours != nullptr ? c.scale : 0;
        const int left = c.frame.centerX - c.frame.centerX1 * c.scale;
        const int top = c.frame.centerY - c.frame.centerY1 * c.scale;
        l.inside = { left + soft, top + soft, left + c.frame.width1 * c.scale - soft, top + c.frame.height1 * c.scale - soft };
        if (c.colours != nullptr) {
            for (size_t i = 0; i < l.at.size(); i++) {
                const uint32_t v = (*c.colours)[i];
                const auto of256 = [v](int shift) { return static_cast<uint16_t>((v >> shift & 0xFF) << 8); };
                const uint32_t cover = v >> 24;
                l.at[i] = { static_cast<uint16_t>(cover + (cover >> 7)), of256(16), of256(8), of256(0) };
            }
            Mark(&l);
            g_keptBytes += l.at.size() * sizeof(pack::Paint);
            return l;
        }
        std::vector<pack::Cell> one { c };
        one[0].x = 0;
        one[0].y = 0;
        // As if each of its pixels were one of the game's.
        one[0].frame.centerX = 0;
        one[0].frame.centerY = 0;
        const int s = c.scale;
        const int gw = (l.w + s - 1) / s;
        const int gh = (l.h + s - 1) / s;
        const std::vector<pack::Paint> all = pack::Fine(one, s, 0, 0, gw, gh);
        for (int y = 0; y < l.h; y++) {
            for (int x = 0; x < l.w; x++) {
                pack::Paint p = all[static_cast<size_t>(y) * static_cast<size_t>(gw * s) + static_cast<size_t>(x)];
                p.keep = static_cast<uint16_t>(256 - p.keep);
                l.at[static_cast<size_t>(y) * static_cast<size_t>(l.w) + static_cast<size_t>(x)] = p;
            }
        }
        Mark(&l);
        g_keptBytes += l.at.size() * sizeof(pack::Paint);
        return l;
    }

    // v over what is at p.
    void Over(pack::Paint* p, const Four& v)
    {
        const float cover = v[0];
        if (cover < 0.5f)
            return;
        const Four sum = Load(p) * std::max(0.0f, 1 - cover / 256) + Four { { 0.5f, v[1] + 0.5f, v[2] + 0.5f, v[3] + 0.5f } };
        const auto whole = [](float f) { return static_cast<uint16_t>(static_cast<int32_t>(std::min(65535.0f, f))); };
        *p = { whole(sum[0]), whole(sum[1]), whole(sum[2]), whole(sum[3]) };
    }

    // Where the result's pixels are in the pack's, from a cell's centre.
    struct Grid {
        int w = 0;
        int h = 0;
        float x0 = 0;
        float y0 = 0;
        float unit = 1;
        float X(int x) const { return x0 + (static_cast<float>(x) + 0.5f) * unit - 0.5f; }
        float Y(int y) const { return y0 + (static_cast<float>(y) + 0.5f) * unit - 0.5f; }
        // The result's pixels that a span of the pack's reaches.
        int Left(float x) const { return std::clamp(static_cast<int>(std::floor((x - x0) / unit)), 0, w); }
        int Right(float x) const { return std::clamp(static_cast<int>(std::ceil((x - x0) / unit)) + 1, 0, w); }
        int Top(float y) const { return std::clamp(static_cast<int>(std::floor((y - y0) / unit)), 0, h); }
        int Bottom(float y) const { return std::clamp(static_cast<int>(std::ceil((y - y0) / unit)) + 1, 0, h); }
    };

    void Touch(pack::Paints* out, int y, int from, int to)
    {
        pack::Paints::Span& s = out->rows[static_cast<size_t>(y)];
        s = s.from < s.to ? pack::Paints::Span { std::min(s.from, from), std::max(s.to, to) } : pack::Paints::Span { from, to };
    }

    // Both of a stiff piece turned to where it is at t (one of them for a cell
    // that stands), or a cell as it is.
    struct Turned {
        const Layer* layer = nullptr;
        float share = 1;
        float a = 1; // the way back: x' = a * x + b * y + c, y' = a * y - b * x + d
        float b = 0;
        float c = 0;
        float d = 0;
    };

    void PaintTurned(const Turned* pieces, int count, const Grid& g, int yFirst, int yEnd, pack::Paints* out)
    {
        int left = g.w;
        int right = 0;
        int top = g.h;
        int bottom = 0;
        for (int i = 0; i < count; i++) {
            const Turned& p = pieces[i];
            const float n = p.a * p.a + p.b * p.b;
            for (int corner = 0; corner < 4; corner++) {
                const float u = static_cast<float>((corner & 1) != 0 ? p.layer->w : -1) - p.c;
                const float v = static_cast<float>((corner & 2) != 0 ? p.layer->h : -1) - p.d;
                const float x = (p.a * u - p.b * v) / n;
                const float y = (p.b * u + p.a * v) / n;
                left = std::min(left, g.Left(x));
                right = std::max(right, g.Right(x));
                top = std::min(top, g.Top(y));
                bottom = std::max(bottom, g.Bottom(y));
            }
        }
        for (int y = std::max(top, yFirst); y < std::min(bottom, yEnd); y++) {
            pack::Paint* const row = out->at.data() + static_cast<size_t>(y) * static_cast<size_t>(g.w);
            for (int x0 = left; x0 < right; x0 += kBlock) {
                const int x1 = std::min(x0 + kBlock, right);
                bool any[2] = {};
                for (int i = 0; i < count; i++) {
                    const Turned& p = pieces[i];
                    const float ya = g.Y(y);
                    const float xa = p.a * g.X(x0) + p.b * ya + p.c;
                    const float xb = p.a * g.X(x1 - 1) + p.b * ya + p.c;
                    const float ka = p.a * ya - p.b * g.X(x0) + p.d;
                    const float kb = p.a * ya - p.b * g.X(x1 - 1) + p.d;
                    any[i] = p.layer->Any(static_cast<int>(std::floor(std::min(xa, xb))), static_cast<int>(std::floor(std::min(ka, kb))),
                        static_cast<int>(std::floor(std::max(xa, xb))) + 1, static_cast<int>(std::floor(std::max(ka, kb))) + 1);
                }
                if (!any[0] && !any[1])
                    continue;
                for (int x = x0; x < x1; x++) {
                    Four v {};
                    for (int i = 0; i < count; i++) {
                        const Turned& p = pieces[i];
                        if (any[i])
                            v += p.layer->Tap(p.a * g.X(x) + p.b * g.Y(y) + p.c, p.a * g.Y(y) - p.b * g.X(x) + p.d, p.share);
                    }
                    Over(row + x, v);
                }
                Touch(out, y, x0, x1);
            }
        }
    }

    // A layer whose centre is where the cell's is.
    Turned Still(const Layer& l, float share)
    {
        return { &l, share, 1, 0, static_cast<float>(l.cx), static_cast<float>(l.cy) };
    }

    Turned Turn(const Layer& l, float share, const float* own, const float* now)
    {
        // now = grip + size * R * (own place - own grip), and back.
        const float size = now[3] / own[3];
        const float by = now[2] - own[2];
        const float a = std::cos(by) / size;
        const float b = std::sin(by) / size;
        return { &l, share, a, b, own[0] - (a * now[0] + b * now[1]) + static_cast<float>(l.cx), own[1] - (a * now[1] - b * now[0]) + static_cast<float>(l.cy) };
    }

    // A motion map at t: the way in pixels for both, and the first one's share.
    struct Node {
        Four way;
        float share;
    };

    std::vector<Node> NodesAt(const Step& s, bool reversed, float t)
    {
        std::vector<Node> nodes(s.grid.size() / 5);
        const int a = reversed ? 2 : 0;
        for (size_t i = 0; i < nodes.size(); i++) {
            const int8_t* const n = s.grid.data() + i * 5;
            if (n[4] > 15) {
                // No way was found for this part: each pose shows its own.
                nodes[i] = { Four {}, t < 0.5f ? 1.0f : 0.0f };
                continue;
            }
            const float one = static_cast<float>(reversed ? 15 - n[4] : n[4]) / 15 * (1 - t);
            const float other = static_cast<float>(reversed ? n[4] : 15 - n[4]) / 15 * t;
            nodes[i] = { Four { n[a] * t, n[a + 1] * t, n[2 - a] * (1 - t), n[3 - a] * (1 - t) }, one + other > 0 ? one / (one + other) : 1 - t };
        }
        return nodes;
    }

    // The sides of the first and of the second, across and down.
    using Fences = std::array<Layer::Fence, 4>;

    void PaintMoved(const Layer& first, const Layer& second, const Step& s, const std::vector<Node>& nodes, const Fences* fences, const Grid& g, int yFirst, int yEnd, pack::Paints* out)
    {
        const float right = static_cast<float>(s.left + s.columns * kBlock);
        const float bottom = static_cast<float>(s.top + s.rows * kBlock);
        const int xFrom = g.Left(static_cast<float>(s.left));
        const int xTo = g.Right(right);
        const int yFrom = std::max(g.Top(static_cast<float>(s.top)), yFirst);
        const int yTo = std::min(g.Bottom(bottom), yEnd);
        // Between the nodes' middles in this row.
        std::vector<Node> line(static_cast<size_t>(s.columns));
        std::vector<uint8_t> needs(static_cast<size_t>(s.columns) + 1); // by column: 1 the first, 2 the second
        int band = -99;
        for (int y = yFrom; y < yTo; y++) {
            const float py = g.Y(y);
            const float ny = (py + 0.5f - static_cast<float>(s.top)) / kBlock - 0.5f;
            const int r = static_cast<int>(std::floor(ny));
            const float vy = ny - static_cast<float>(r);
            const Node* const up = nodes.data() + static_cast<ptrdiff_t>(std::clamp(r, 0, s.rows - 1)) * s.columns;
            const Node* const down = nodes.data() + static_cast<ptrdiff_t>(std::clamp(r + 1, 0, s.rows - 1)) * s.columns;
            if (r != band) {
                // What the pixels between four nodes can reach.
                band = r;
                const float y0 = static_cast<float>(s.top) + (static_cast<float>(r) + 0.5f) * kBlock - 1;
                for (int c = -1; c < s.columns; c++) {
                    const size_t i0 = static_cast<size_t>(std::max(c, 0));
                    const size_t i1 = static_cast<size_t>(std::min(c + 1, s.columns - 1));
                    const Four four[4] = { up[i0].way, up[i1].way, down[i0].way, down[i1].way };
                    const float x0 = static_cast<float>(s.left) + (static_cast<float>(c) + 0.5f) * kBlock - 1;
                    const auto reach = [&](const Layer& l, int k) {
                        float low[2] = { four[0][k], four[0][k + 1] };
                        float high[2] = { low[0], low[1] };
                        for (const Four& f : four) {
                            for (int j = 0; j < 2; j++) {
                                low[j] = std::min(low[j], f[k + j]);
                                high[j] = std::max(high[j], f[k + j]);
                            }
                        }
                        // A way that is stopped ends between its start and its end.
                        for (int j = 0; fences != nullptr && j < 2; j++) {
                            low[j] = std::min(low[j], 0.0f);
                            high[j] = std::max(high[j], 0.0f);
                        }
                        const auto whole = [](float v) { return static_cast<int>(std::floor(v)); };
                        return l.Any(whole(x0 + low[0]) + l.cx, whole(y0 + low[1]) + l.cy, whole(x0 + high[0]) + kBlock + 2 + l.cx, whole(y0 + high[1]) + kBlock + 2 + l.cy);
                    };
                    needs[static_cast<size_t>(c + 1)] = static_cast<uint8_t>((reach(first, 0) ? 1 : 0) | (reach(second, 2) ? 2 : 0));
                }
            }
            if (std::all_of(needs.begin(), needs.end(), [](uint8_t n) { return n == 0; }))
                continue;
            for (size_t i = 0; i < line.size(); i++)
                line[i] = { up[i].way * (1 - vy) + down[i].way * vy, up[i].share * (1 - vy) + down[i].share * vy };
            pack::Paint* const row = out->at.data() + static_cast<size_t>(y) * static_cast<size_t>(g.w);
            int from = g.w;
            int to = 0;
            for (int x = xFrom; x < xTo;) {
                // Those between the same nodes, in even steps.
                const float nx = (g.X(x) + 0.5f - static_cast<float>(s.left)) / kBlock - 0.5f;
                const int c = std::clamp(static_cast<int>(std::floor(nx)), -1, s.columns - 1);
                const float step = g.unit / kBlock;
                const int end = c == s.columns - 1 ? xTo : std::min(xTo, x + std::max(1, static_cast<int>(std::ceil((static_cast<float>(c + 1) - nx) / step))));
                const uint8_t need = needs[static_cast<size_t>(c + 1)];
                if (need == 0) {
                    x = end;
                    continue;
                }
                const Node& n0 = line[static_cast<size_t>(std::max(c, 0))];
                const Node& n1 = line[static_cast<size_t>(std::min(c + 1, s.columns - 1))];
                const float vx = nx - static_cast<float>(c);
                const Four wide = (n1.way - n0.way) * step + Four { g.unit, 0, g.unit, 0 };
                Four place = n0.way * (1 - vx) + n1.way * vx
                    + Four { g.X(x) + static_cast<float>(first.cx), py + static_cast<float>(first.cy), g.X(x) + static_cast<float>(second.cx), py + static_cast<float>(second.cy) };
                const float more = (n1.share - n0.share) * step;
                float share = n0.share * (1 - vx) + n1.share * vx;
                from = std::min(from, x);
                for (; x < end; x++) {
                    Four v {};
                    Four to = place;
                    if (fences != nullptr) {
                        const Four own { { g.X(x) + static_cast<float>(first.cx), py + static_cast<float>(first.cy), g.X(x) + static_cast<float>(second.cx), py + static_cast<float>(second.cy) } };
                        for (int i = 0; i < 4; i++)
                            to.v[i] = (*fences)[static_cast<size_t>(i)](own[i], to[i]);
                    }
                    if ((need & 1) != 0)
                        v += first.Tap(to[0], to[1], share);
                    if ((need & 2) != 0)
                        v += second.Tap(to[2], to[3], 1 - share);
                    Over(row + x, v);
                    place += wide;
                    share += more;
                }
                to = x;
            }
            if (from < to)
                Touch(out, y, from, to);
        }
    }

}

const pack::Paints& Paint(const std::vector<pack::Cell>& cells, const std::vector<Moving>& moving, double at, int factor, const pack::Place& place)
{
    g_count++;
    static pack::Paints out;
    const float t = static_cast<float>(at);
    Grid g;
    g.w = place.width * factor;
    g.h = place.height * factor;
    out.Reset(g.w, g.h);
    // What each cell needs first, as LayerOf is the main thread's; then the
    // rows, on several cores when there are many.
    struct Work {
        Grid grid;
        const Layer* first = nullptr;
        const Layer* second = nullptr;
        const Step* step = nullptr;
        std::vector<Node> nodes;
        std::optional<Fences> fences;
        Turned pieces[2];
        int count = 0;
    };
    std::vector<Work> works;
    Hold(cells.size() * 2);
    for (size_t i = 0; i < cells.size(); i++) {
        const pack::Cell& c = cells[i];
        if (c.pixels == nullptr && c.colours == nullptr)
            continue;
        g.unit = static_cast<float>(c.scale) / static_cast<float>(factor);
        g.x0 = static_cast<float>((place.left - c.x) * c.scale);
        g.y0 = static_cast<float>((place.top - c.y) * c.scale);
        Work w;
        w.grid = g;
        w.second = &LayerOf(c);
        const Moving& m = moving[i];
        if (!m.Moves() || m.step == nullptr) {
            w.pieces[0] = Still(m.Moves() && t < 0.5f ? LayerOf(m.first) : *w.second, 1);
            w.count = 1;
        } else if (m.step->stiff) {
            w.first = &LayerOf(m.first);
            const float* const p = m.step->pose[m.reversed ? 1 : 0];
            const float* const q = m.step->pose[m.reversed ? 0 : 1];
            const float turn = std::remainder(q[2] - p[2], 2 * 3.14159265f);
            const float now[4] = { p[0] * (1 - t) + q[0] * t, p[1] * (1 - t) + q[1] * t, p[2] + turn * t, p[3] * (1 - t) + q[3] * t };
            w.pieces[0] = Turn(*w.first, 1 - t, p, now);
            w.pieces[1] = Turn(*w.second, t, q, now);
            w.count = 2;
        } else {
            w.first = &LayerOf(m.first);
            w.step = m.step;
            w.nodes = NodesAt(*m.step, m.reversed, t);
            if (m.tile)
                w.fences = Fences { w.first->Sides(true), w.first->Sides(false), w.second->Sides(true), w.second->Sides(false) };
        }
        works.push_back(std::move(w));
    }
    // Each worth the handing out; more than there are threads when there is
    // much, as some hold less than others.
    const int bands = std::clamp(g.w * g.h / 3000, 1, parallel::Width() * 3);
    parallel::For(bands, [&](int band) {
        const int from = g.h * band / bands;
        const int to = g.h * (band + 1) / bands;
        for (const Work& w : works) {
            if (w.count != 0)
                PaintTurned(w.pieces, w.count, w.grid, from, to, &out);
            else
                PaintMoved(*w.first, *w.second, *w.step, w.nodes, w.fences ? &*w.fences : nullptr, w.grid, from, to, &out);
        }
    });
    if (place.mirrorY) {
        for (int y = 0; y < g.h / 2; y++) {
            std::swap_ranges(out.at.begin() + static_cast<ptrdiff_t>(y) * g.w, out.at.begin() + static_cast<ptrdiff_t>(y + 1) * g.w, out.at.begin() + static_cast<ptrdiff_t>(g.h - 1 - y) * g.w);
            std::swap(out.rows[static_cast<size_t>(y)], out.rows[static_cast<size_t>(g.h - 1 - y)]);
        }
    }
    if (place.mirrorX) {
        for (int y = 0; y < g.h; y++) {
            pack::Paints::Span& span = out.rows[static_cast<size_t>(y)];
            if (span.from >= span.to)
                continue;
            pack::Paint* const row = out.at.data() + static_cast<size_t>(y) * static_cast<size_t>(g.w);
            const int from = std::min(span.from, g.w - span.to);
            std::reverse(row + from, row + g.w - from);
            span = { g.w - span.to, g.w - span.from };
        }
    }
    return out;
}

}
