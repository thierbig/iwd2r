// The player's switches (platform/player_options.h).
#include <catch2/catch_test_macros.hpp>

#include "platform/player_options.h"

#include <string>
#include <vector>

namespace options = platform::player_options;

TEST_CASE("player options: all are off unless the INI says on", "[options]")
{
    std::vector<std::string> warned;
    const auto warn = [&](const std::string& line) { warned.push_back(line); };
    options::Load([](const char*) { return std::string(); }, warn);
    CHECK_FALSE(options::On(options::Option::SpaceContinues));
    options::Load([](const char* key) { return std::string(key == std::string("Space Continues") ? "On" : "off"); }, warn);
    CHECK(options::On(options::Option::SpaceContinues));
    CHECK(warned.empty());
    CHECK_FALSE(options::Toggle(options::Option::SpaceContinues));
    options::Load([](const char* key) { return std::string(key == std::string("Space Continues") ? "maybe" : ""); }, warn);
    CHECK(warned.size() == 1);
    CHECK_FALSE(options::On(options::Option::SpaceContinues));
}
