#define NOMINMAX
#include "platform/spell_area.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <cmath>
#include <cstdlib>

namespace platform::spell_area {

using smooth_line::Point;

namespace {

    std::atomic<bool> g_on { false };

    constexpr int kFine = 10; // CParticle::RESOLUTION_INC
    constexpr int kSquareX = 16; // CPathSearch::GRID_SQUARE_SIZEX
    constexpr int kSquareY = 12;
    const double kPi = std::acos(-1.0);

    // A projectile's place, which it keeps finer and with the ground seen from
    // straight above.
    struct Flight {
        explicit Flight(POINT from)
            : at(from)
            , fineX(from.x * (1 << kFine))
            , fineY(from.y * (1 << kFine) * 4 / 3)
        {
        }

        void Move()
        {
            fineX += stepX;
            fineY += stepY;
            at.x = fineX >> kFine;
            at.y = (fineY * 3 / 4) >> kFine;
        }

        // UpdateBasedOnTargetPoint.
        void MoveTo(POINT target, int speed)
        {
            const LONG dy = target.y * 4 / 3 - at.y * 4 / 3;
            const LONG dx = target.x - at.x;
            const LONG distance = static_cast<LONG>(std::sqrt(static_cast<double>(dx * dx + dy * dy)) + 0.5);
            stepX = distance == 0 ? 1 : dx * (1 << kFine) * speed / distance;
            stepY = distance == 0 ? 1 : dy * (1 << kFine) * speed / distance;
            Move();
        }

        bool Near(POINT target, int speed) const
        {
            const LONG dx = target.x - at.x;
            const LONG dy = target.y - at.y;
            return dy * dy * 16 / 9 + dx * dx <= (speed + 1) * (speed + 1);
        }

        POINT at;
        LONG fineX;
        LONG fineY;
        LONG stepX = 0;
        LONG stepY = 0;
    };

    LONG Whole(double value) { return static_cast<LONG>(value); }

}

bool ParseOption(const std::string& text, bool* on)
{
    std::string word(text);
    std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    *on = word == "on" || word == "1";
    return *on || word == "off" || word == "0";
}

void SetOn(bool on) { g_on = on; }

bool Toggle()
{
    g_on = !g_on;
    return g_on;
}

bool On() { return g_on; }

POINT Launch(POINT pos, int direction, int ellipseX, int ellipseY)
{
    const int a = ellipseX * ellipseX;
    const int b = ellipseY * ellipseY;
    const int aslant = a + b == 0 ? 0 : static_cast<int>(std::sqrt(static_cast<double>(a * b / (a + b))));
    switch (direction / 2) {
    case 0:
        return { pos.x, pos.y + (ellipseY >> 1) };
    case 1:
        return { pos.x - 2 * aslant, pos.y + 2 * aslant };
    case 2:
        return { pos.x - 2 * ellipseX, pos.y + 1 };
    case 3:
        return { pos.x - 2 * aslant, pos.y - 2 * aslant };
    case 4:
        return { pos.x, pos.y - 2 * ellipseY };
    case 5:
        return { pos.x + 2 * aslant, pos.y - 2 * aslant };
    case 6:
        return { pos.x + 2 * ellipseX, pos.y + 1 };
    default:
        return { pos.x + 2 * aslant, pos.y + 2 * aslant };
    }
}

POINT Landing(POINT from, POINT target, int speed)
{
    Flight flight(from);
    // More than any way through an area takes.
    for (int i = 0; i < 2000 && speed > 0 && !flight.Near(target, speed); i++)
        flight.MoveTo(target, speed);
    return flight.at;
}

std::array<POINT, 4> Cone(POINT from, POINT target, int halfAtStart, int width, int length)
{
    const double dx = target.x - from.x;
    const double dy = target.y - from.y;
    const double squared = dx * dx + dy * dy;
    if (squared == 0)
        return { from, from, from, from };
    const auto scale = [squared](int size) { return std::sqrt(static_cast<double>(size) * size / squared); };
    const auto at = [](double x, double y) { return POINT { Whole(x), Whole(y) }; };

    const double start = scale(halfAtStart);
    const double reach = scale(halfAtStart + length);
    const double end = scale(halfAtStart + width / 2);
    const POINT tip = at(dx * reach + from.x, dy * reach + from.y);
    return { at(-dy * start + from.x, dx * start + from.y), at(dy * start + from.x, -dx * start + from.y),
        at(dy * end + tip.x, -dx * end + tip.y), at(-dy * end + tip.x, dx * end + tip.y) };
}

std::vector<POINT> Bolt(POINT from, POINT end, int speed, const std::function<bool(POINT place, bool entered)>& passes)
{
    std::vector<POINT> places;
    Flight flight(from);
    for (int tick = 0; tick < 2000; tick++) {
        const POINT before = flight.at;
        flight.Move();
        const bool entered = flight.at.x / kSquareX != before.x / kSquareX || flight.at.y / kSquareY != before.y / kSquareY;
        if (!passes(flight.at, entered))
            break;
        if (tick % 2 == 0)
            places.push_back(flight.at);
        const bool there = std::abs(end.x - flight.at.x) < 32 && std::abs(end.y - flight.at.y) < 24;
        if (there || (end.x / kSquareX == flight.at.x / kSquareX && end.y / kSquareY == flight.at.y / kSquareY) || flight.Near(end, speed))
            break;
        flight.MoveTo(end, speed);
    }
    return places;
}

std::vector<Point> Ring(Point centre, double radius)
{
    std::vector<Point> points = smooth_line::Arc(centre, radius, radius * 3 / 4, 0, 2 * kPi);
    points.pop_back(); // the first again
    return points;
}

std::vector<Point> Chain(const std::vector<POINT>& places, double radius)
{
    if (places.empty())
        return {};
    const auto point = [](POINT p) { return Point { static_cast<double>(p.x), static_cast<double>(p.y) }; };
    if (places.size() == 1)
        return Ring(point(places.front()), radius);

    // Once along one side and back along the other. Two neighbours' circles
    // meet half a turn less this much to either side of the way between them.
    std::vector<Point> points;
    const auto add = [&](POINT a, POINT b, POINT c, bool first, bool last) {
        // Around b, which a comes before and c after.
        const auto way = [](POINT p, POINT q) { return std::atan2((q.y - p.y) * 4 / 3.0, static_cast<double>(q.x - p.x)); };
        const auto half = [radius](POINT p, POINT q) { return std::acos(std::min(1.0, std::hypot(q.x - p.x, (q.y - p.y) * 4 / 3.0) / 2 / radius)); };
        const double ahead = way(b, c);
        const double from = first ? ahead - kPi : way(a, b) - kPi + half(a, b);
        double to = last ? way(a, b) : ahead - half(b, c);
        while (to < from)
            to += 2 * kPi;
        while (to - from > 2 * kPi)
            to -= 2 * kPi;
        const std::vector<Point> arc = smooth_line::Arc(point(b), radius, radius * 3 / 4, from, to);
        points.insert(points.end(), arc.begin(), arc.end());
    };
    const size_t n = places.size();
    for (size_t i = 0; i < n; i++)
        add(places[i == 0 ? 0 : i - 1], places[i], places[i == n - 1 ? i : i + 1], i == 0, i == n - 1);
    for (size_t i = n; i-- > 0;)
        add(places[i == n - 1 ? i : i + 1], places[i], places[i == 0 ? 0 : i - 1], i == n - 1, i == 0);
    return points;
}

bool CanProbe(int missile)
{
    constexpr struct {
        int first;
        int last;
    } kNot[] = { { 19, 19 }, { 39, 39 }, { 43, 44 }, { 46, 46 }, { 58, 58 }, { 61, 63 }, { 68, 78 }, { 81, 91 }, { 99, 99 }, { 106, 107 }, { 191, 191 },
        { 219, 226 }, { 259, 259 }, { 265, 265 }, { 282, 282 }, { 284, 285 }, { 324, 334 }, { 345, 345 }, { 348, 348 }, { 351, 351 }, { 363, 364 } };
    return missile >= 1 && missile <= 386
        && std::none_of(std::begin(kNot), std::end(kNot), [missile](const auto& range) { return missile >= range.first && missile <= range.last; });
}

bool Helps(const std::vector<Effect>& effects)
{
    // Cure poison, haste, heal, invisible, unstun, cure disease, mirror image,
    // bless, remove panic.
    constexpr int kGood[] = { 11, 16, 17, 20, 46, 79, 119, 130, 161 };
    // Berserk, charm, damage, death, panic, poison, silence, sleep, slow, stun,
    // slay, disease, blindness, deafness, hold, confusion, petrification,
    // entangle, web, grease, hold, slower.
    constexpr int kBad[] = { 3, 5, 12, 13, 24, 25, 38, 39, 40, 45, 55, 74, 78, 80, 109, 128, 134, 154, 157, 158, 175, 176 };
    // Constitution, strength, attack, damage dealt: more or less of them.
    constexpr int kEither[] = { 10, 44, 54, 73 };
    const auto in = [](const auto& list, int opcode) { return std::find(std::begin(list), std::end(list), opcode) != std::end(list); };
    bool helps = false;
    for (const Effect& effect : effects) {
        const bool either = in(kEither, effect.opcode);
        if (in(kBad, effect.opcode) || (either && effect.amount < 0)) {
            return false;
        }
        helps = helps || in(kGood, effect.opcode) || (either && effect.amount > 0);
    }
    return helps;
}

Mark MarkOf(bool friendly, bool harmful) { return friendly && harmful ? Mark::Warning : Mark::Inside; }

}
