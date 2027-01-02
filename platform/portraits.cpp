#define NOMINMAX
#include "platform/portraits.h"
#include "platform/pixel_rows.h"

#include "platform/backdrop.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <map>
#include <memory>
#include <mutex>
#include <sstream>

namespace platform::portraits {

namespace {

    using Picture = std::vector<uint32_t>;

    const uint32_t kRgb = 0xFFFFFFu;
    const uint32_t kNotHeld = 0xFFFFFFFFu; // never a frame pixel's RGB
    const uint32_t kShaded = 0x01000000u; // with the RGB: shown half as bright

    struct Portrait {
        std::string name;
        std::shared_ptr<const Picture> own; // instead of the pack's name
        Size ownSize = {};
        RECT image = {};
        int frameW = 0;
        int frameH = 0;
        Light light;
        std::vector<uint32_t> held; // the RGB the engine left in each pixel of image
        bool (*still)() = nullptr;
        // The picture at the output's size, for the part of the output the
        // image covers, and the placement it was made for.
        std::vector<uint32_t> fine;
        RECT fineRect = {};
        float place[4] = {};
    };

    struct SpeakerLine {
        std::string dialog;
        uint32_t animation;
        std::filesystem::path file;
    };

    struct State {
        std::mutex mutex; // a load draws on the AI thread
        std::map<std::string, std::filesystem::path> files;
        std::multimap<uint32_t, SpeakerLine> speakers; // by name, in the list's order
        std::map<std::string, std::shared_ptr<const Picture>> pictures; // read so far, a few
        std::vector<Portrait> portraits;
        text::Overlay overlay;
        RECT drawn = {}; // what the overlay holds
    };

    State& S()
    {
        static State state;
        return state;
    }

    // "-", "NONE" and nothing are the same: no dialogue file.
    std::string DialogOf(const std::string& name);

    std::string Upper(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
        return s;
    }

    std::string DialogOf(const std::string& name)
    {
        const std::string upper = Upper(name);
        return upper == "-" || upper == "NONE" ? std::string() : upper;
    }

    void ReadSpeakers(State& s, const std::filesystem::path& list)
    {
        std::ifstream file(list);
        for (std::string line; std::getline(file, line);) {
            std::istringstream words(line);
            std::string picture;
            uint32_t name = 0;
            std::string dialog;
            uint32_t animation = 0;
            if (!(words >> picture) || picture[0] == '#' || !(words >> name >> dialog >> std::hex >> animation))
                continue;
            const auto known = s.files.find(Upper(picture) + "_T");
            if (known != s.files.end())
                s.speakers.insert({ name, { DialogOf(dialog), animation, known->second } });
        }
    }

    bool SameLight(const Light& a, const Light& b) { return a.grey == b.grey && a.r == b.r && a.g == b.g && a.b == b.b; }

    bool Empty(const RECT& r) { return r.left >= r.right || r.top >= r.bottom; }

    RECT Meet(const RECT& a, const RECT& b)
    {
        return { std::max(a.left, b.left), std::max(a.top, b.top), std::min(a.right, b.right), std::min(a.bottom, b.bottom) };
    }

    RECT Join(const RECT& a, const RECT& b)
    {
        if (Empty(a))
            return b;
        if (Empty(b))
            return a;
        return { std::min(a.left, b.left), std::min(a.top, b.top), std::max(a.right, b.right), std::max(a.bottom, b.bottom) };
    }

    // The pack's picture; a bad file is said once and not opened again.
    std::shared_ptr<const Picture> Load(State& s, const std::string& name)
    {
        const auto known = s.pictures.find(name);
        if (known != s.pictures.end())
            return known->second;
        const auto file = s.files.find(name);
        if (file == s.files.end())
            return nullptr;
        auto picture = std::make_shared<Picture>();
        const Size size = Small(name) ? kSmall : kLarge;
        if (!ReadBmp(file->second.string(), size, picture.get())) {
            std::fprintf(stderr, "iwd2r: HD Pack: %s is not a 24-bit BMP of %dx%d\n", file->second.string().c_str(), size.width, size.height);
            s.files.erase(file);
            return nullptr;
        }
        if (s.pictures.size() >= 16)
            s.pictures.clear();
        s.pictures[name] = picture;
        return picture;
    }

    void ForgetIn(State& s, const RECT& rect)
    {
        for (Portrait& p : s.portraits) {
            const RECT r = Meet(rect, p.image);
            const LONG w = p.image.right - p.image.left;
            for (LONG y = r.top; y < r.bottom && r.left < r.right; y++) {
                const auto row = p.held.begin() + static_cast<ptrdiff_t>(y - p.image.top) * w - p.image.left;
                std::fill(row + r.left, row + r.right, kNotHeld);
            }
        }
    }

    // The part of the output the image covers, from the picture.
    void MakeFine(Portrait& p, const Picture& art, const text::Placement& at, const RECT& out)
    {
        const float place[4] = { at.x, at.y, at.sx, at.sy };
        if (!p.fine.empty() && std::equal(place, place + 4, p.place) && p.fineRect.left == out.left && p.fineRect.top == out.top && p.fineRect.right == out.right && p.fineRect.bottom == out.bottom)
            return;
        std::copy(place, place + 4, p.place);
        p.fineRect = out;
        p.fine.clear();
        p.fine.reserve(static_cast<size_t>(out.right - out.left) * static_cast<size_t>(out.bottom - out.top));
        if (p.own != nullptr) {
            const Size to = { static_cast<int>(p.image.right - p.image.left), static_cast<int>(p.image.bottom - p.image.top) };
            for (LONG y = out.top; y < out.bottom; y++) {
                for (LONG x = out.left; x < out.right; x++)
                    p.fine.push_back(Scaled(art, p.ownSize, to, (x - at.x) / at.sx + at.frame.left - p.image.left,
                        (y - at.y) / at.sy + at.frame.top - p.image.top, 1.0 / at.sx, 1.0 / at.sy));
            }
            return;
        }
        const auto [width, height] = Small(p.name) ? kSmall : kLarge;
        const double perX = static_cast<double>(width) / (p.image.right - p.image.left);
        const double perY = static_cast<double>(height) / (p.image.bottom - p.image.top);
        for (LONG y = out.top; y < out.bottom; y++) {
            const double fy = std::clamp(((y + 0.5 - at.y) / at.sy + at.frame.top - p.image.top) * perY - 0.5, 0.0, height - 1.0);
            for (LONG x = out.left; x < out.right; x++) {
                const double fx = std::clamp(((x + 0.5 - at.x) / at.sx + at.frame.left - p.image.left) * perX - 0.5, 0.0, width - 1.0);
                const uint32_t c = backdrop::Sample(art, width, height, fx, fy);
                uint32_t r = c >> 16 & 0xFF;
                uint32_t g = c >> 8 & 0xFF;
                uint32_t b = c & 0xFF;
                if (p.light.grey)
                    r = g = b = (r + g + b) >> 2;
                p.fine.push_back(0xFF000000u | static_cast<uint32_t>(p.light.r[r]) << 16 | static_cast<uint32_t>(p.light.g[g]) << 8 | p.light.b[b]);
            }
        }
    }

    // The output pixels a portrait may be on.
    RECT OutputRect(const Portrait& p, const text::Placement& at, int w, int h)
    {
        const RECT r = {
            static_cast<LONG>(std::floor(at.x + (p.image.left - at.frame.left) * at.sx)),
            static_cast<LONG>(std::floor(at.y + (p.image.top - at.frame.top) * at.sy)),
            static_cast<LONG>(std::ceil(at.x + (p.image.right - at.frame.left) * at.sx)),
            static_cast<LONG>(std::ceil(at.y + (p.image.bottom - at.frame.top) * at.sy)),
        };
        return Meet(Meet(r, at.clip), { 0, 0, w, h });
    }

}

bool Small(const std::string& name) { return !name.empty() && (name.back() == 'S' || name.back() == 's'); }

bool ReadBmp(const std::string& path, Size size, std::vector<uint32_t>* pixels)
{
    Size found = {};
    if (ReadAnyBmp(path, std::max(size.width, size.height), &found, pixels) && found.width == size.width && found.height == size.height)
        return true;
    pixels->clear();
    return false;
}

bool ReadAnyBmp(const std::string& path, int largest, Size* size, std::vector<uint32_t>* pixels)
{
    constexpr uint32_t kHeader = 54;
    pixels->clear();
    std::ifstream file(std::filesystem::path(path), std::ios::binary);
    std::array<unsigned char, kHeader> head {};
    if (!file.read(reinterpret_cast<char*>(head.data()), kHeader))
        return false;
    const auto word = [&](size_t at) { return static_cast<uint32_t>(head[at] | head[at + 1] << 8); };
    const auto dword = [&](size_t at) { return word(at) | word(at + 2) << 16; };
    const uint32_t bits = dword(10);
    const uint32_t width = dword(18);
    const uint32_t height = dword(22);
    if (head[0] != 'B' || head[1] != 'M' || dword(14) < 40 || width == 0 || width > static_cast<uint32_t>(largest) || height == 0 || height > static_cast<uint32_t>(largest)
        || word(26) != 1 || word(28) != 24 || dword(30) != 0 || bits < kHeader)
        return false;
    const uint32_t stride = (width * 3 + 3) / 4 * 4;
    const uint32_t bytes = stride * height;
    file.seekg(0, std::ios::end);
    const std::streamoff end = file.tellg();
    if (end < 0 || static_cast<uint64_t>(end) < static_cast<uint64_t>(bits) + bytes)
        return false;
    std::vector<unsigned char> data(bytes);
    file.seekg(static_cast<std::streamoff>(bits));
    if (!file.read(reinterpret_cast<char*>(data.data()), bytes))
        return false;
    pixels->reserve(static_cast<size_t>(width) * height);
    for (uint32_t y = height; y-- > 0;) {
        const unsigned char* at = data.data() + static_cast<size_t>(y) * stride;
        for (uint32_t x = 0; x < width; x++, at += 3)
            pixels->push_back(static_cast<uint32_t>(at[2]) << 16 | static_cast<uint32_t>(at[1]) << 8 | at[0]);
    }
    *size = { static_cast<int>(width), static_cast<int>(height) };
    return true;
}

bool SetFolder(const std::string& folder)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    s.files.clear();
    s.speakers.clear();
    s.pictures.clear();
    s.portraits.clear();
    if (folder.empty())
        return true;
    std::error_code failed;
    for (std::filesystem::directory_iterator at(std::filesystem::path(folder) / "portraits", failed), end; !failed && at != end; at.increment(failed)) {
        const std::string file = Upper(at->path().filename().string());
        if (file.size() > 6 && (file.compare(file.size() - 6, 6, "_L.BMP") == 0 || file.compare(file.size() - 6, 6, "_S.BMP") == 0 || file.compare(file.size() - 6, 6, "_T.BMP") == 0))
            s.files[file.substr(0, file.size() - 4)] = at->path();
    }
    ReadSpeakers(s, std::filesystem::path(folder) / "portraits" / "speakers.txt");
    return !s.files.empty();
}

bool Available()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    return !s.files.empty();
}

std::string SpeakerFile(const Speaker& speaker)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    const std::string dialog = DialogOf(speaker.dialog);
    std::vector<const SpeakerLine*> fit;
    int best = 1;
    const auto lines = s.speakers.equal_range(speaker.name);
    for (auto at = lines.first; at != lines.second; ++at) {
        const SpeakerLine& line = at->second;
        const int common = (!dialog.empty() && line.dialog == dialog ? 2 : 0) + (line.animation == speaker.animation ? 1 : 0);
        if (common > best)
            fit.clear();
        if (common >= best) {
            best = common;
            fit.push_back(&line);
        }
    }
    if (fit.empty())
        return {};
    uint32_t hash = 2166136261u; // FNV-1a
    for (const char c : speaker.itself)
        hash = (hash ^ static_cast<unsigned char>(c)) * 16777619u;
    return fit[hash % fit.size()]->file.string();
}

bool Any()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    return !s.portraits.empty();
}

uint32_t Scaled(const std::vector<uint32_t>& picture, Size from, Size to, double x, double y, double w, double h)
{
    const double perX = static_cast<double>(from.width) / to.width;
    const double perY = static_cast<double>(from.height) / to.height;
    if (w * perX <= 1.0 && h * perY <= 1.0)
        return 0xFF000000u
            | backdrop::Sample(picture, from.width, from.height, std::clamp((x + w / 2) * perX - 0.5, 0.0, from.width - 1.0),
                std::clamp((y + h / 2) * perY - 0.5, 0.0, from.height - 1.0));
    // At least one pixel each way, and never outside the picture.
    const double x0 = std::clamp(x * perX, 0.0, from.width - 1.0);
    const double y0 = std::clamp(y * perY, 0.0, from.height - 1.0);
    const double x1 = std::clamp((x + w) * perX, x0 + 0.5, static_cast<double>(from.width));
    const double y1 = std::clamp((y + h) * perY, y0 + 0.5, static_cast<double>(from.height));
    double sum[3] = {};
    for (int py = static_cast<int>(y0); py < y1; py++) {
        const double tall = std::min(y1, py + 1.0) - std::max(y0, static_cast<double>(py));
        for (int px = static_cast<int>(x0); px < x1; px++) {
            const double part = tall * (std::min(x1, px + 1.0) - std::max(x0, static_cast<double>(px)));
            const uint32_t c = picture[static_cast<size_t>(py) * static_cast<size_t>(from.width) + static_cast<size_t>(px)];
            for (int channel = 0; channel < 3; channel++)
                sum[channel] += part * (c >> (16 - 8 * channel) & 0xFF);
        }
    }
    uint32_t mean = 0xFF;
    for (const double channel : sum)
        mean = mean << 8 | static_cast<uint32_t>(channel / ((x1 - x0) * (y1 - y0)) + 0.5);
    return mean;
}

bool Has(const std::string& name)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    return s.files.count(Upper(name)) != 0;
}

void Forget(const RECT& rect)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    ForgetIn(s, rect);
}

void Covered(const RECT& rect, const uint32_t* frame, int frameW, int frameH, int pitchPixels)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    for (Portrait& p : s.portraits) {
        const RECT r = Meet(Meet(rect, p.image), { 0, 0, frameW, frameH });
        if (Empty(r))
            continue;
        const LONG w = p.image.right - p.image.left;
        int held = 0;
        int changed = 0;
        for (LONG y = r.top; y < r.bottom; y++) {
            for (LONG x = r.left; x < r.right; x++) {
                const uint32_t was = p.held[static_cast<size_t>(y - p.image.top) * static_cast<size_t>(w) + static_cast<size_t>(x - p.image.left)];
                if (was == kNotHeld)
                    continue;
                held++;
                const uint32_t now = frame[static_cast<ptrdiff_t>(y) * pitchPixels + x] & kRgb;
                changed += was != now && was != (kShaded | now) ? 1 : 0;
            }
        }
        // Something else is there, if with a few pixels of the same colour.
        if (changed * 2 > held)
            ForgetIn(s, r);
    }
}

void Shade(const RECT& rect, const uint32_t* frame, int pitchPixels)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    for (Portrait& p : s.portraits) {
        const RECT r = Meet(Meet(rect, p.image), { 0, 0, p.frameW, p.frameH });
        const LONG w = p.image.right - p.image.left;
        for (LONG y = r.top; y < r.bottom; y++) {
            for (LONG x = r.left; x < r.right; x++) {
                uint32_t& held = p.held[static_cast<size_t>(y - p.image.top) * static_cast<size_t>(w) + static_cast<size_t>(x - p.image.left)];
                const uint32_t now = frame[static_cast<ptrdiff_t>(y) * pitchPixels + x] & kRgb;
                if (held != (kShaded | now)) // else drawn as dark already
                    held = held == now ? kShaded | (now >> 1 & 0x7F7F7Fu) : kNotHeld;
            }
        }
    }
}

static void PutIn(State& s, const std::string& wanted, const std::shared_ptr<const Picture>& own, Size ownSize, const RECT& image,
    const RECT& drawn, const uint32_t* frame, int frameW, int frameH, int pitchPixels, const Light& light, bool (*still)())
{
    const RECT r = Meet(Meet(drawn, image), { 0, 0, frameW, frameH });
    if (Empty(r))
        return;
    ForgetIn(s, r);
    const LONG w = image.right - image.left;
    auto p = std::find_if(s.portraits.begin(), s.portraits.end(), [&](const Portrait& o) {
        return o.name == wanted && o.own == own && o.image.left == image.left && o.image.top == image.top && o.image.right == image.right && o.image.bottom == image.bottom
            && o.frameW == frameW && o.frameH == frameH && SameLight(o.light, light) && o.still == still;
    });
    if (p == s.portraits.end()) {
        Portrait added;
        added.name = wanted;
        added.own = own;
        added.ownSize = ownSize;
        added.image = image;
        added.frameW = frameW;
        added.frameH = frameH;
        added.light = light;
        added.held.assign(static_cast<size_t>(w) * static_cast<size_t>(image.bottom - image.top), kNotHeld);
        added.still = still;
        p = s.portraits.insert(s.portraits.end(), std::move(added));
    }
    for (LONG y = r.top; y < r.bottom; y++) {
        const uint32_t* const from = frame + static_cast<ptrdiff_t>(y) * pitchPixels;
        const auto row = p->held.begin() + static_cast<ptrdiff_t>(y - image.top) * w - image.left;
        for (LONG x = r.left; x < r.right; x++)
            row[x] = from[x] & kRgb;
    }
}

void Put(const std::string& name, const RECT& image, const RECT& drawn, const uint32_t* frame, int frameW, int frameH, int pitchPixels,
    const Light& light, bool (*still)())
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    PutIn(s, Upper(name), nullptr, {}, image, drawn, frame, frameW, frameH, pitchPixels, light, still);
}

void PutPicture(std::shared_ptr<const std::vector<uint32_t>> picture, Size size, const RECT& image, const RECT& drawn, const uint32_t* frame,
    int frameW, int frameH, int pitchPixels, bool (*still)())
{
    if (picture == nullptr || size.width <= 0 || size.height <= 0 || picture->size() != static_cast<size_t>(size.width) * static_cast<size_t>(size.height))
        return;
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    PutIn(s, std::string(), picture, size, image, drawn, frame, frameW, frameH, pitchPixels, Light {}, still);
}

const text::Overlay* Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn, RECT* shown)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    // Those of a screen that was left, or that nothing shows of any more.
    s.portraits.erase(std::remove_if(s.portraits.begin(), s.portraits.end(), [&](const Portrait& p) {
        return p.frameW != frameW || p.frameH != frameH || (p.still != nullptr && !p.still())
            || std::all_of(p.held.begin(), p.held.end(), [](uint32_t held) { return held == kNotHeld; });
    }),
        s.portraits.end());
    if (s.portraits.empty() || frame == nullptr || outW <= 0 || outH <= 0)
        return nullptr;

    text::Overlay& o = s.overlay;
    const size_t w = static_cast<size_t>(outW);
    RECT drawn = {};
    for (Portrait& p : s.portraits) {
        const int found = text::PlacementFor(placements, p.image);
        if (found < 0)
            continue;
        const text::Placement& at = placements[static_cast<size_t>(found)];
        const RECT out = OutputRect(p, at, outW, outH);
        if (at.sx <= 1.001f || at.sy <= 1.001f || Empty(out))
            continue;
        const std::shared_ptr<const Picture> art = p.own != nullptr ? p.own : Load(s, p.name);
        if (art == nullptr)
            continue;
        MakeFine(p, *art, at, out);
        if (Empty(drawn)) {
            // The first one of this frame: what the last frame held goes.
            if (o.width != outW || o.height != outH) {
                o.width = outW;
                o.height = outH;
                o.pixels.assign(w * static_cast<size_t>(outH), 0u);
                s.drawn = { 0, 0, outW, outH };
            } else {
                for (LONG y = s.drawn.top; y < s.drawn.bottom; y++)
                    std::fill_n(o.pixels.begin() + static_cast<ptrdiff_t>(y) * outW + s.drawn.left, s.drawn.right - s.drawn.left, 0u);
            }
        }
        drawn = Join(drawn, out);
        const RECT seen = Meet(p.image, Meet(at.frame, { 0, 0, frameW, frameH }));
        const LONG imageW = p.image.right - p.image.left;
        const uint32_t* fine = p.fine.data();
        for (LONG y = out.top; y < out.bottom; y++) {
            const LONG fy = at.frame.top + static_cast<LONG>(std::floor((static_cast<float>(y) + 0.5f - at.y) / at.sy));
            for (LONG x = out.left; x < out.right; x++, fine++) {
                const LONG fx = at.frame.left + static_cast<LONG>(std::floor((static_cast<float>(x) + 0.5f - at.x) / at.sx));
                if (fy < seen.top || fy >= seen.bottom || fx < seen.left || fx >= seen.right)
                    continue;
                const uint32_t held = p.held[static_cast<size_t>(fy - p.image.top) * static_cast<size_t>(imageW) + static_cast<size_t>(fx - p.image.left)];
                const uint32_t now = frame[static_cast<ptrdiff_t>(fy) * pitchPixels + fx] & kRgb;
                if (held == now)
                    o.pixels[static_cast<size_t>(y) * w + static_cast<size_t>(x)] = *fine;
                else if (held == (kShaded | now))
                    o.pixels[static_cast<size_t>(y) * w + static_cast<size_t>(x)] = 0xFF000000u | (*fine >> 1 & 0x7F7F7Fu);
            }
        }
    }
    if (Empty(drawn))
        return nullptr;

    if (text != nullptr && !text->empty && text->width == outW && text->height == outH) {
        for (LONG y = textDrawn.top; y < textDrawn.bottom; y++) {
            const size_t at = static_cast<size_t>(y) * w + static_cast<size_t>(textDrawn.left);
            if (textDrawn.left < textDrawn.right)
                pixel_rows::LayOver(o.pixels.data() + at, text->pixels.data() + at, static_cast<size_t>(textDrawn.right - textDrawn.left));
        }
        drawn = Join(drawn, textDrawn);
    }
    o.dirty = Join(s.drawn, drawn);
    s.drawn = drawn;
    if (shown != nullptr)
        *shown = drawn;
    // Far from the other overlays' versions, as in sprite_layer.cpp.
    o.version = o.version == 0 ? 1ull << 43 : o.version + 1;
    o.empty = false;
    return &o;
}

}
