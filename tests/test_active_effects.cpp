// What is active on a character, in words (platform/active_effects.h).
#include <catch2/catch_test_macros.hpp>

#include "platform/active_effects.h"

namespace active = platform::active_effects;

TEST_CASE("active effects: the time left in plain words", "[activeeffects]")
{
    CHECK(active::TimeLeft(1) == "1 round");
    CHECK(active::TimeLeft(7 * 15) == "1 round");
    CHECK(active::TimeLeft(3 * 7 * 15) == "3 rounds");
    CHECK(active::TimeLeft(3 * 7 * 15 + 1) == "4 rounds");
    CHECK(active::TimeLeft(300 * 15) == "1 hour");
    CHECK(active::TimeLeft(8 * 300 * 15) == "8 hours");
    CHECK(active::TimeLeft(3 * 7200 * 15) == "3 days");
    CHECK(active::TimeLeft(-1).empty());
    CHECK(active::TimeLeft(3600000L * 15).empty()); // a changed shape
}

TEST_CASE("active effects: each spell once, with its longest time", "[activeeffects]")
{
    const auto name = [](const std::string& source) {
        return source == "BLESS" ? std::string("Bless") : source == "MIRROR" ? std::string("Mirror Image")
            : source == "HASTE"                                              ? std::string("Haste")
                                                                             : std::string();
    };
    const auto state = [](int icon) { return "state " + std::to_string(icon); };
    const long round = 7 * 15;
    const std::vector<active::Effect> effects {
        { 130, 0, "BLESS", 3 * round }, // gives icon 17
        { 50, 0, "BLESS", 9 * round }, // its glow
        { 142, 17, "BLESS", 5 * round },
        { 119, 0, "MIRROR", 9 * round }, // has no icon
        { 174, 0, "HASTE", round }, // only a sound
        { 142, 60, "NONAME", 2 * round },
        { 142, 12, "", -1 }, // armour that is worn
        { 0, 0, "BLESS", -1 }, // its own, for good: no icon, nothing to tell
    };
    const std::vector<active::Row> rows = active::Rows(effects, { 17, 60, 12, 5 }, name, state);
    const std::vector<active::Row> want { { "state 60", "2 rounds" }, { "Bless", "5 rounds" }, { "Mirror Image", "9 rounds", false }, { "state 12", "" }, { "state 5", "" } };
    CHECK(rows == want);
}
