#define NOMINMAX
#include "platform/active_effects.h"

#include <algorithm>
#include <climits>
#include <set>

namespace platform::active_effects {

namespace {

    constexpr int kPortraitIcon = 142;

    // The engine's effects that put an icon at the portrait themselves
    // (CGameEffect::AddPortraitIcon's callers).
    struct Given {
        int opcode;
        int icon;
    };
    constexpr Given kGives[] = {
        { 3, 4 }, { 3, 76 }, // berserk
        { 5, 0 }, { 5, 53 }, // charmed, dominated
        { 15, 75 }, // dexterity
        { 16, 38 }, // haste
        { 20, 110 }, { 20, 144 }, // invisible
        { 24, 36 }, { 236, 36 }, // panic
        { 25, 6 }, { 25, 13 }, // poison
        { 38, 34 }, // silence
        { 39, 14 }, // sleep
        { 40, 41 }, { 441, 41 }, // slow
        { 45, 44 }, // stun
        { 48, 139 }, // vocalize
        { 65, 109 }, // blur
        { 74, 8 }, // blind
        { 76, 54 }, // feebleminded
        { 78, 7 }, { 78, 8 }, // disease
        { 80, 83 }, // deaf
        { 98, 42 }, // regeneration
        { 109, 13 }, { 175, 13 }, { 185, 13 }, // held
        { 128, 3 }, // confused
        { 129, 57 }, // aid
        { 130, 17 }, // bless
        { 131, 18 }, { 131, 35 }, // chant
        { 132, 59 }, // holy might
        { 153, 91 }, // sanctuary
        { 154, 92 }, // entangled
        { 157, 95 }, // web
        { 158, 94 }, // grease
        { 166, 28 }, // resistance to magic
        { 218, 46 }, { 218, 89 }, // stone and iron skins
        { 244, 62 }, { 244, 35 }, // prayer
        { 249, 64 }, { 249, 35 }, // recitation
        { 278, 98 }, // shroud of flame
        { 400, 47 }, // hopelessness
        { 401, 9 }, // protection from evil
        { 403, 84 }, // armor of faith
        { 404, 43 }, // nauseous
        { 405, 90 }, // enfeebled
        { 406, 121 }, { 406, 122 }, // fireshield
        { 407, 87 }, // death ward
        { 408, 86 }, // holy power
        { 409, 67 }, // righteous wrath
        { 414, 100 }, // resilient sphere
        { 415, 20 }, // barkskin
        { 416, 85 }, // bleeding
        { 418, 19 }, // free action
        { 419, 88 }, // unconscious
        { 421, 103 }, // entropy shield
        { 422, 105 }, // storm shell
        { 423, 93 }, // protection from the elements
        { 426, 119 }, // aegis
        { 427, 120 }, // executioner's eyes
        { 431, 123 }, // energy drain
        { 432, 125 }, // tortoise shell
        { 433, 130 }, { 433, 145 }, // blink, empty body
        { 438, 138 }, // heroic inspiration
        { 444, 55 }, // Tenser's transformation
        { 450, 96 }, { 450, 97 }, // globes
        { 452, 35 }, // bane
    };

    // Colours, pictures and sounds, and what a spell keeps so that it doesn't
    // work twice: alone they are nothing to tell.
    constexpr int kUnseen[] = { 7, 8, 9, 41, 50, 51, 52, 61, 66, 114, 121, 138, 139, 140, 141, 165, 169, 170, 174, 187, 206, 215, 290 };

    bool Gives(const Effect& e, int icon)
    {
        if (e.opcode == kPortraitIcon)
            return e.icon == icon;
        return std::any_of(std::begin(kGives), std::end(kGives), [&](const Given& g) { return g.opcode == e.opcode && g.icon == icon; });
    }

    bool Tells(const Effect& e)
    {
        return std::find(std::begin(kUnseen), std::end(kUnseen), e.opcode) == std::end(kUnseen);
    }

    std::string Count(long n, const char* one)
    {
        return std::to_string(n) + " " + one + (n == 1 ? "" : "s");
    }

    constexpr long kTick = 15; // a second
    constexpr long kRound = 7 * kTick; // as the spells' files count theirs
    constexpr long kHour = 300 * kTick;
    constexpr long kDay = 24 * kHour;

    struct Found {
        std::string name;
        long left = -1;
        bool icon = false;
    };

    // How long it still takes, one without an end longest.
    long Span(long left) { return left < 0 ? LONG_MAX : left; }

}

std::string TimeLeft(long ticks)
{
    if (ticks < 0 || ticks >= 60 * kDay)
        return std::string();
    if (ticks < kHour)
        return Count(std::max(1L, (ticks + kRound - 1) / kRound), "round");
    if (ticks < 2 * kDay)
        return Count((ticks + kHour / 2) / kHour, "hour");
    return Count((ticks + kDay / 2) / kDay, "day");
}

std::vector<Row> Rows(const std::vector<Effect>& effects, const std::vector<int>& icons, const std::function<std::string(const std::string&)>& nameOf, const std::function<std::string(int)>& stateOf)
{
    std::vector<Found> found;
    const auto add = [&](const std::string& name, long left, bool icon) {
        const auto same = std::find_if(found.begin(), found.end(), [&](const Found& f) { return f.name == name; });
        if (same == found.end())
            found.push_back({ name, left, icon });
        else {
            same->icon |= icon;
            if (Span(left) > Span(same->left))
                same->left = left;
        }
    };
    std::set<int> told; // the icons whose spell is in the list
    for (const Effect& e : effects) {
        const std::string name = e.source.empty() ? std::string() : nameOf(e.source);
        bool shown = false;
        for (const int icon : icons) {
            if (!Gives(e, icon))
                continue;
            shown = true;
            told.insert(icon);
            if (name.empty())
                add(stateOf(icon), e.left, true);
        }
        // Without an icon only what ends by itself: the rest is the
        // character's own, or an item's that is worn.
        if (!name.empty() && (shown || (e.left > 0 && Tells(e))))
            add(name, e.left, shown);
    }
    for (const int icon : icons) {
        if (told.count(icon) == 0)
            add(stateOf(icon), -1, true);
    }
    std::stable_sort(found.begin(), found.end(), [](const Found& a, const Found& b) { return Span(a.left) < Span(b.left); });
    std::vector<Row> rows;
    for (const Found& f : found) {
        if (!f.name.empty())
            rows.push_back({ f.name, TimeLeft(f.left), f.icon });
    }
    return rows;
}

}
