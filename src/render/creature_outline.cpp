#define NOMINMAX
#include "render/creature_outline.h"

#include "CGameArea.h"
#include "CGameSprite.h"
#include "CMarker.h"
#include "platform/creature_outline.h"
#include "platform/sprite_layer.h"

#include <algorithm>
#include <utility>

namespace render::creature_outline {

namespace marks = platform::world_marks;
namespace outline = platform::creature_outline;
namespace pack = platform::creature_pack;

namespace {

    thread_local bool t_drawing = false;

    // The main thread's.
    struct State {
        bool all = false;
        marks::Covers standing;
        std::vector<marks::Halo> halos;
        // The creature being drawn.
        bool open = false;
        bool pointed = false;
        uint32_t colour = 0;
        uint16_t order = 0;
    } g;

    // How much of a pixel is the creature, 0 to 255: all but its shadow, which
    // is black that lets the ground through.
    uint8_t Solid(const pack::Paint& paint)
    {
        if (paint.Nothing() || (paint.r == 0 && paint.g == 0 && paint.b == 0 && paint.keep > 0)) {
            return 0;
        }
        return static_cast<uint8_t>(255 - std::min<int>(paint.keep, 255));
    }

    // part's shape is of the same creature.
    void Join(marks::Halo* whole, const marks::Halo& part)
    {
        marks::Halo both = *whole;
        both.rect = { std::min(whole->rect.left, part.rect.left), std::min(whole->rect.top, part.rect.top), std::max(whole->rect.right, part.rect.right), std::max(whole->rect.bottom, part.rect.bottom) };
        const size_t f = static_cast<size_t>(both.factor);
        const size_t wide = static_cast<size_t>(both.rect.right - both.rect.left) * f;
        both.cover.assign(wide * static_cast<size_t>(both.rect.bottom - both.rect.top) * f, 0);
        for (const marks::Halo* const one : { static_cast<const marks::Halo*>(whole), &part }) {
            const size_t w = static_cast<size_t>(one->rect.right - one->rect.left) * f;
            const size_t h = static_cast<size_t>(one->rect.bottom - one->rect.top) * f;
            for (size_t y = 0; y < h; y++) {
                uint8_t* const to = both.cover.data() + (static_cast<size_t>(one->rect.top - both.rect.top) * f + y) * wide + static_cast<size_t>(one->rect.left - both.rect.left) * f;
                const uint8_t* const from = one->cover.data() + y * w;
                std::transform(from, from + w, to, to, [](uint8_t a, uint8_t b) { return std::max(a, b); });
            }
        }
        *whole = std::move(both);
    }

    uint32_t ColourOf(const CGameSprite& sprite)
    {
        const BYTE side = sprite.m_liveTypeAI.m_nEnemyAlly;
        const COLORREF rgb = side <= CAIObjectType::EA_GOODCUTOFF ? CMarker::PC_SELECTED_COLOR
            : side < CAIObjectType::EA_EVILCUTOFF                 ? CMarker::NEUTRAL_COLOR
                                                                  : CMarker::ENEMY_COLOR;
        return static_cast<uint32_t>(GetRValue(rgb)) << 16 | static_cast<uint32_t>(GetGValue(rgb)) << 8 | GetBValue(rgb);
    }

}

void Begin()
{
    const outline::Mode mode = outline::Get();
    g.all = mode == outline::Mode::All;
    g.halos.clear();
    g.standing = {};
    g.open = false;
    g.order = 0;
    t_drawing = mode != outline::Mode::Off;
}

void End(marks::Scene* scene)
{
    t_drawing = false;
    scene->halos = std::move(g.halos);
    scene->covers = std::move(g.standing);
    g.halos = {};
    g.standing = {};
}

Body::Body(CGameSprite& sprite, bool own)
{
    if (outline::Get() == outline::Mode::Off || !t_drawing || !own || g.order == 0xFFFF) {
        return;
    }
    g.open = true;
    g.order++;
    const bool picked = sprite.GetId() == sprite.GetArea()->m_iPicked || sprite.GetId() == sprite.GetArea()->m_iPickedTarget;
    g.pointed = picked && outline::Get() != outline::Mode::Off;
    g.colour = ColourOf(sprite);
}

Body::~Body() { g.open = false; }

bool Wanted() { return outline::Get() != outline::Mode::Off && t_drawing && g.open; }

void Take(std::vector<pack::Cell>& cells, const pack::Place& place, const RECT& rect, int width, int height,
    const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, const Between& between)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    const bool redrawn = std::all_of(cells.begin(), cells.end(), [](const pack::Cell& cell) { return cell.pixels != nullptr; });
    pack::Painted& painted = pack::KeepPainted(cells, place);
    const pack::Paints& coarse = painted.CoarseOnes();
    static std::vector<uint8_t> visible;
    if (!pack::Visible(coarse, before, after, w, h, &visible)) {
        // It is drawn in some other way: what changed is it.
        visible.resize(before.size());
        for (size_t i = 0; i < before.size(); i++) {
            visible[i] = ((before[i] ^ after[i]) & 0x00FFFFFF) != 0 ? 1 : 0;
        }
    }
    const auto shows = [&](int x, int y) { return visible[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)] != 0; };

    if (g.standing.order.empty()) {
        g.standing.width = width;
        g.standing.height = height;
        g.standing.order.assign(static_cast<size_t>(width) * static_cast<size_t>(height), 0);
    }
    for (int y = 0; y < h; y++) {
        const pack::Paints::Span& span = coarse.rows[static_cast<size_t>(y)];
        const pack::Paint* const row = coarse.at.data() + static_cast<size_t>(y) * static_cast<size_t>(coarse.width);
        uint16_t* const standing = g.standing.order.data() + static_cast<size_t>(rect.top + y) * static_cast<size_t>(g.standing.width) + rect.left;
        for (int x = span.from; x < span.to; x++) {
            if (Solid(row[x]) >= 128 && shows(x, y)) {
                standing[x] = g.order;
            }
        }
    }
    if (!g.pointed && !g.all) {
        return;
    }

    marks::Halo halo;
    halo.factor = redrawn ? std::max(1, platform::sprites::WorldLayer().Factor()) : 1;
    halo.order = g.order;
    halo.colour = g.pointed ? g.colour : 0x000000;
    halo.alpha = g.pointed ? 255 : 170;
    halo.thickness = g.pointed ? 1.2 : 0.6;
    const pack::Paints* const moved = redrawn && between ? between(halo.factor) : nullptr;
    const pack::Paints& still = redrawn && moved == nullptr ? painted.FineOnes(halo.factor) : coarse;
    const pack::Paints& fine = moved != nullptr ? *moved : still;
    const int f = halo.factor;
    static std::vector<uint8_t> whole; // all of rect, the main thread's
    whole.assign(static_cast<size_t>(w * f) * static_cast<size_t>(h * f), 0);
    RECT box = { w * f, h * f, 0, 0 }; // what it takes of that
    for (int y = 0; y < h * f; y++) {
        const pack::Paints::Span& span = fine.rows[static_cast<size_t>(y)];
        const pack::Paint* const row = fine.at.data() + static_cast<size_t>(y) * static_cast<size_t>(fine.width);
        uint8_t* const cover = whole.data() + static_cast<size_t>(y) * static_cast<size_t>(w * f);
        for (int x = span.from; x < span.to; x++) {
            const uint8_t solid = Solid(row[x]);
            if (solid != 0 && shows(x / f, y / f)) {
                cover[x] = solid;
                box = { std::min<LONG>(box.left, x), std::min<LONG>(box.top, y), std::max<LONG>(box.right, x + 1), y + 1 };
            }
        }
    }
    if (box.left >= box.right) {
        return;
    }
    // With a pixel around it, where there is one.
    const RECT part = { std::max<LONG>(box.left / f - 1, 0), std::max<LONG>(box.top / f - 1, 0), std::min<LONG>((box.right + f - 1) / f + 1, w), std::min<LONG>((box.bottom + f - 1) / f + 1, h) };
    halo.rect = { rect.left + part.left, rect.top + part.top, rect.left + part.right, rect.top + part.bottom };
    halo.cover.reserve(static_cast<size_t>(part.right - part.left) * static_cast<size_t>(part.bottom - part.top) * static_cast<size_t>(f) * static_cast<size_t>(f));
    for (LONG y = part.top * f; y < part.bottom * f; y++) {
        const auto row = whole.begin() + static_cast<ptrdiff_t>(y) * w * f;
        halo.cover.insert(halo.cover.end(), row + part.left * f, row + part.right * f);
    }
    // A large creature comes in parts.
    if (!g.halos.empty() && g.halos.back().order == halo.order && g.halos.back().factor == halo.factor) {
        Join(&g.halos.back(), halo);
    } else {
        g.halos.push_back(std::move(halo));
    }
}

}
