#define NOMINMAX
#include "render/lighting.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstring>
#include <map>
#include <string>
#include <tuple>
#include <utility>

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameStatic.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CResWED.h"
#include "CTimerWorld.h"
#include "platform/light_sources.h"
#include "platform/light_walls.h"

extern CBaldurChitin* g_pBaldurChitin;

namespace render::lighting {

namespace light = platform::lighting;

namespace {

    constexpr double kTicks = 15; // of the game's time in a second

    struct Fire {
        const light::Source* source;
        float x; // the flame, in the world
        float y;
        float floor; // the y of the floor under it
        uint32_t seed;
    };

    // The effects of this picture, on the surface.
    struct Shining {
        light::Shine shine;
        float x;
        float y;
    };

    // The drawing thread's alone.
    struct State {
        std::vector<Fire> fires;
        std::vector<Shining> effects;
        light::Glows glows;
        const CGameArea* area = nullptr;
        std::string name; // the area's; the next one can lie where the last one was
        // The flames' time: the game's, which stands in a pause, and between
        // its ticks the clock's.
        double seconds = 0;
        double drawn = 0; // the clock's at the last picture
        std::shared_ptr<const light::Scene> last; // the last picture's
        // How much of the darkness of an area with fires there is: it comes
        // in softly when the first one is found.
        float dark = 0;
        // 0 by day and 1 by night, and in between for some seconds.
        float night = 0;
        // The area's walls, as its doors stand now, and what they leave of each
        // fire's light.
        const CResWED* wed = nullptr;
        std::vector<BYTE> doors;
        light::Walls walls;
        std::map<std::tuple<int, int, int>, std::shared_ptr<const light::Reach>> reaches;
        std::vector<light::Painted> painted;
    };
    State g;
    std::atomic<bool> g_drawing { false }; // some thread is, so that the others need not look
    thread_local bool t_drawing = false;
    thread_local int t_static = 0;

    // The game's clock: a replay's is its own.
    double Now() { return GetTickCount() / 1000.0; }

    light::Colour Mix(const light::Colour& a, const light::Colour& b, float part)
    {
        return { a.r + (b.r - a.r) * part, a.g + (b.g - a.g) * part, a.b + (b.b - a.b) * part };
    }

    std::string Name(const RESREF& name)
    {
        std::string text;
        for (const char c : name) {
            if (c == '\0') {
                break;
            }
            text += static_cast<char>(c >= 'a' && c <= 'z' ? c - 'a' + 'A' : c);
        }
        return text;
    }

    // What is left of the painting's own light: less around the fires, and
    // bluer, so that they show; far from all of them next to nothing is taken.
    // An area without a fire keeps its own look (dark 0).
    void SetAmbient(const CGameArea& area, float dark, light::Scene* scene)
    {
        struct Ambient {
            light::Colour near;
            light::Colour far;
        };
        constexpr Ambient kInside { { 0.50f, 0.55f, 0.68f }, { 0.86f, 0.89f, 0.97f } };
        constexpr Ambient kDay { { 0.80f, 0.83f, 0.90f }, { 0.94f, 0.96f, 1.0f } };
        // The engine's own night is dark and blue already.
        constexpr Ambient kNight { { 0.74f, 0.77f, 0.86f }, { 0.90f, 0.93f, 1.0f } };
        constexpr light::Colour kPlain { 1, 1, 1 };
        const bool outside = (area.m_header.m_areaType & 1) != 0;
        const light::Colour near = outside ? Mix(kDay.near, kNight.near, g.night) : kInside.near;
        const light::Colour far = outside ? Mix(kDay.far, kNight.far, g.night) : kInside.far;
        // At the greatest strength it must not get black.
        const float much = dark * std::min(light::Strength(), 1.5f);
        scene->ambient = Mix(kPlain, near, much);
        scene->far = Mix(kPlain, far, much);
    }

    // The door bits of CSearchBitmap::m_pDynamicCost; the others are people.
    constexpr BYTE kDoorBits = 0x81;

    void ReadWalls(CGameArea& area)
    {
        CSearchBitmap& search = area.m_search;
        const int width = search.m_GridSquareDimensions.cx;
        const int height = search.m_GridSquareDimensions.cy;
        std::vector<light::Ground> ground(g.doors.size(), light::Ground::Open);
        const bool wide = search.m_resSearch.GetBitCount(TRUE) == 8;
        for (int y = 0; y < height; y++) {
            for (int x = 0; x < width; x++) {
                const size_t at = static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x);
                const BYTE door = g.doors[at] & kDoorBits;
                const int terrain = search.m_resSearch.GetPixelValue(x, y, TRUE) >> (wide ? 4 : 0) & 15;
                if (door != 0) {
                    ground[at] = (door & 1) != 0 ? light::Ground::Door : light::Ground::Bars;
                } else if (CGameObject::DEFAULT_VISIBLE_TERRAIN_TABLE[terrain] == CSearchBitmap::IMPASSABLE) {
                    ground[at] = light::Ground::Solid;
                }
            }
        }
        std::vector<std::vector<POINT>> polygons;
        const CResWED& wed = *area.m_pResWED;
        if (wed.m_bParsed && wed.m_pPolyHeader != NULL) {
            for (DWORD i = 0; i < wed.m_pPolyHeader->nPolys; i++) {
                const WED_POLYLIST& polygon = wed.m_pPolyList[i];
                std::vector<POINT>& points = polygons.emplace_back();
                for (DWORD k = 0; k < polygon.nNumPoints; k++) {
                    const WED_POLYPOINT& point = wed.m_pPolyPoints[polygon.nStartingPoint + k];
                    points.push_back({ point.x, point.y });
                }
            }
        }
        g.walls = light::MakeWalls(width, height, ground, polygons);
        g.reaches.clear();
    }

    // The walls again when a door has opened or closed since the last picture.
    void WatchWalls(CGameArea& area, bool fresh)
    {
        const CSearchBitmap& search = area.m_search;
        if (area.m_pResWED == NULL || search.m_pDynamicCost == NULL) {
            g.walls = {};
            g.reaches.clear();
            g.wed = nullptr;
            return;
        }
        const size_t squares = static_cast<size_t>(search.m_GridSquareDimensions.cx) * static_cast<size_t>(search.m_GridSquareDimensions.cy);
        bool changed = fresh || g.wed != area.m_pResWED || g.doors.size() != squares;
        if (!changed) {
            BYTE differs = 0;
            for (size_t i = 0; i < squares; i++) {
                differs |= static_cast<BYTE>(search.m_pDynamicCost[i] ^ g.doors[i]);
            }
            if ((differs & kDoorBits) == 0) {
                return;
            }
        }
        g.wed = area.m_pResWED;
        g.doors.assign(search.m_pDynamicCost, search.m_pDynamicCost + squares);
        for (BYTE& door : g.doors) {
            door &= kDoorBits;
        }
        ReadWalls(area);
    }

    std::shared_ptr<const light::Reach> ReachOf(float x, float y, float radius)
    {
        std::shared_ptr<const light::Reach>& reach = g.reaches[{ static_cast<int>(x), static_cast<int>(y), static_cast<int>(radius) }];
        if (reach == nullptr) {
            reach = std::make_shared<light::Reach>(light::Spread(g.walls, x, y, radius, 0.04f));
        }
        return reach;
    }

    // The engine tints the whole picture by the time of day; what a fire lights
    // has its own colours again. So a light gets this much stronger.
    light::Colour Untinted(CGameArea& area)
    {
        // As CInfinity::GetGlobalLighting has it, without a fade or lightning.
        const COLORREF time = area.GetInfinity()->m_rgbTimeOfDayGlobalLighting;
        const COLORREF clouds = area.GetInfinity()->m_rgbOverCastGlobalLighting;
        const auto channel = [](int a, int b) { return 1 / std::pow(std::clamp(static_cast<float>(std::min(a, b)) / 255, 0.38f, 1.0f), 2.2f); };
        return { channel(GetRValue(time), GetRValue(clouds)), channel(GetGValue(time), GetGValue(clouds)), channel(GetBValue(time), GetBValue(clouds)) };
    }

}

bool Drawing() { return g_drawing.load(std::memory_order_relaxed) && t_drawing; }

void Begin()
{
    t_drawing = true;
    g_drawing = true;
    g.fires.clear();
    g.effects.clear();
}

std::shared_ptr<const light::Scene> End(CGameArea& area, int left, int top, int atX, int atY)
{
    t_drawing = false;
    g_drawing = false;
    const double now = Now();
    const double tick = g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->m_gameTime / kTicks;
    const double was = g.seconds;
    g.seconds = std::clamp(g.seconds + std::min(now - g.drawn, 0.25), tick, tick + 1 / kTicks);
    g.drawn = now;
    std::string name = Name(area.m_header.m_areaName);
    const bool fresh = g.area != &area || g.name != name;
    if (fresh) {
        g.area = &area;
        g.name = std::move(name);
        g.glows.Clear();
        g.last = nullptr;
        g.painted = light::PaintedIn(g.name);
    }
    WatchWalls(area, fresh);
    for (const light::Painted& p : g.painted) {
        if (area.m_visibility.IsTileExplored(area.m_visibility.PointToTile(CPoint(static_cast<int>(p.x), static_cast<int>(p.y))))) {
            g.fires.push_back({ p.source, p.x, p.y, p.y + p.source->drop, static_cast<uint32_t>(p.x) * 31u + static_cast<uint32_t>(p.y) });
        }
    }

    const float worldX = static_cast<float>(left - atX);
    const float worldY = static_cast<float>(top - atY);
    const CRect& view = area.GetInfinity()->rViewPort;
    auto scene = std::make_shared<light::Scene>();
    const float step = static_cast<float>(std::clamp(g.seconds - was, 0.0, 0.25));
    const float night = g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->IsNight() != FALSE ? 1.0f : 0.0f;
    if (fresh) {
        g.dark = g.fires.empty() ? 0.0f : 1.0f;
        g.night = night;
    } else {
        g.night += std::clamp(night - g.night, -step / 4, step / 4);
        g.dark = std::clamp(g.dark + (g.fires.empty() ? -step : step), 0.0f, 1.0f);
    }
    scene->left = worldX;
    scene->top = worldY;
    SetAmbient(area, g.dark, scene.get());
    // The sun outshines a fire.
    const float daylight = (area.m_header.m_areaType & 1) != 0 ? 0.7f + 0.3f * g.night : 1.0f;
    for (const Fire& fire : g.fires) {
        const light::Source& source = *fire.source;
        light::Light l;
        l.x = fire.x - worldX;
        l.y = fire.y + source.drop - worldY;
        const float wide = source.radius * light::kDarkReach;
        if (l.x + wide < 0 || l.y + wide < 0 || l.x - wide > static_cast<float>(view.right) || l.y - wide > static_cast<float>(view.bottom)) {
            continue;
        }
        const float burns = light::Burn(source.way, fire.seed, g.seconds);
        // A flame that burns higher also reaches further.
        l.radius = source.radius * (0.9f + 0.1f * burns);
        const float strength = source.strength * burns * light::Strength() * daylight;
        l.colour = { source.colour.r * strength, source.colour.g * strength, source.colour.b * strength };
        l.halo = source.halo * burns * std::min(light::Strength(), 1.3f);
        l.rise = source.drop;
        constexpr float kGreat = 1.8f; // a fire around which it is as dark as it gets
        l.dark = std::min(source.strength / kGreat, 1.0f);
        l.reach = ReachOf(fire.x, fire.floor, wide);
        scene->lights.push_back(l);
    }
    for (const Shining& s : g.effects) {
        g.glows.Add(s.shine, s.x + worldX, s.y + worldY);
    }
    g.glows.Step(step);
    const size_t fires = scene->lights.size();
    g.glows.Lights(worldX, worldY, &scene->lights);
    for (size_t i = fires; i < scene->lights.size(); i++) {
        // A spell burns high over the floor and moves: a wall keeps less of it.
        light::Light& l = scene->lights[i];
        l.colour = { l.colour.r * light::Strength(), l.colour.g * light::Strength(), l.colour.b * light::Strength() };
        l.reach = std::make_shared<light::Reach>(light::Spread(g.walls, l.x + worldX, l.y + worldY, l.radius, 0.25f));
    }
    scene->boost = Untinted(area);
    g.last = scene;
    return scene;
}

COLORREF InfravisionTint(const POINT& at, COLORREF grey, COLORREF tint, COLORREF global)
{
    if (!t_drawing || g.last == nullptr) {
        return grey;
    }
    const float light = light::At(*g.last, static_cast<float>(at.x) - g.last->left, static_cast<float>(at.y) - g.last->top);
    const float much = std::clamp(light * 1.7f, 0.0f, 1.0f);
    const auto channel = [much](int a, int b, int c) { return static_cast<BYTE>(std::lround(static_cast<float>(a) + (static_cast<float>(b * c) / 255 - static_cast<float>(a)) * much)); };
    return RGB(channel(GetRValue(grey), GetRValue(tint), GetRValue(global)), channel(GetGValue(grey), GetGValue(tint), GetGValue(global)), channel(GetBValue(grey), GetBValue(tint), GetBValue(global)));
}

Static::Static(const CGameStatic& object)
{
    t_static++;
    if (!t_drawing) {
        return;
    }
    if (const light::Source* const source = light::FindSource(Name(object.m_header.m_resRef))) {
        const float x = static_cast<float>(object.m_pos.x);
        const float y = static_cast<float>(object.m_pos.y);
        g.fires.push_back({ source, x + source->x, y - static_cast<float>(object.m_posZ) + source->y, y,
            static_cast<uint32_t>(object.m_header.m_posX) * 31u + object.m_header.m_posY });
    }
}

Static::~Static() { t_static--; }

void Effect(const std::vector<platform::creature_pack::Cell>& cells, SIZE size, int x, int y, int nRefPointX, int nRefPointY, DWORD dwFlags)
{
    if (!t_drawing || t_static > 0) {
        return;
    }
    const bool mirrorX = (dwFlags & 0x10) != 0;
    const bool mirrorY = (dwFlags & 0x20) != 0;
    const int left = x - (mirrorX ? size.cx - nRefPointX : nRefPointX);
    const int top = y - (mirrorY ? size.cy - nRefPointY : nRefPointY);
    for (const platform::creature_pack::Cell& cell : cells) {
        const light::Shine shine = light::ShineOf(cell);
        if (shine.energy > 0) {
            g.effects.push_back({ shine, static_cast<float>(left) + (mirrorX ? static_cast<float>(size.cx) - shine.x : shine.x),
                static_cast<float>(top) + (mirrorY ? static_cast<float>(size.cy) - shine.y : shine.y) });
        }
    }
}

}
