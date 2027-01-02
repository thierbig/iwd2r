// The text cards over the picture (platform/cards.h).
#include <catch2/catch_test_macros.hpp>

#include "platform/cards.h"

namespace cards = platform::cards;

TEST_CASE("cards: a card stands beside what it is about, inside the window", "[cards]")
{
    const auto apart = [](const RECT& a, const RECT& b) { return a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top; };
    // A portrait at the lower edge, one at the right edge, one in a corner.
    for (const RECT about : { RECT { 600, 950, 700, 1080 }, RECT { 1800, 100, 1920, 260 }, RECT { 0, 0, 120, 160 } }) {
        const RECT r = cards::Beside(about, 300, 400, 1920, 1080, 8);
        CHECK((r.right - r.left == 300 && r.bottom - r.top == 400));
        CHECK((r.left >= 8 && r.top >= 8 && r.right <= 1912 && r.bottom <= 1072));
        CHECK(apart(r, about));
    }
}

TEST_CASE("cards: shown until it is hidden or empty", "[cards]")
{
    cards::Card card;
    card.lines.push_back({ "Bless", "3 rounds" });
    card.about = { 10, 10, 50, 60 };
    cards::Show(cards::Place::Hover, card);
    CHECK(cards::Any());
    CHECK(cards::On(cards::Place::Hover));
    CHECK_FALSE(cards::On(cards::Place::Journal));
    cards::Hide(cards::Place::Hover);
    CHECK_FALSE(cards::On(cards::Place::Hover));
    CHECK_FALSE(cards::Any());
    cards::Show(cards::Place::Hover, cards::Card {});
    CHECK_FALSE(cards::Any());

    // Drawn in the region its place lies in, and nowhere else.
    cards::Show(cards::Place::Hover, card);
    const std::vector<platform::text::Placement> nowhere;
    CHECK(cards::Compose(nowhere, 640, 480, nullptr) == nullptr);
    platform::text::Placement p = {};
    p.frame = { 0, 0, 800, 600 };
    p.sx = 1;
    p.sy = 1;
    const platform::text::Overlay* const drawn = cards::Compose({ p }, 800, 600, nullptr);
    REQUIRE(drawn != nullptr);
    CHECK_FALSE(drawn->empty);
    const RECT where = cards::Where(cards::Place::Hover);
    CHECK(where.right > where.left);
    CHECK(drawn->pixels[static_cast<size_t>(where.top + 2) * 800 + static_cast<size_t>(where.left + 2)] != 0);
    cards::Hide(cards::Place::Hover);
    CHECK(cards::Where(cards::Place::Hover).right == 0);
}
