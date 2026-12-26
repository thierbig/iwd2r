#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

using namespace launcher;
using namespace launcher_tests;

TEST_CASE("games are found once each, and only Icewind Dale II")
{
    const TempFolder temp;
    const stdfs::path shelf = temp.Path() / "GOG Games";
    MakeGame(shelf / "Icewind Dale 2");
    MakeGame(temp.Path() / "elsewhere");
    Write(shelf / "Baldur's Gate 2" / "CHITIN.KEY", "KEY");
    FakeSystem system;
    // What GOG's registry entries say: this game, another one, one that is gone.
    system.named = { temp.Path() / "elsewhere", shelf / "Baldur's Gate 2", temp.Path() / "gone", shelf / "Icewind Dale 2" };
    system.shelves = { shelf, temp.Path() / "no such shelf" };
    const std::vector<stdfs::path> games = FindGames(system);
    REQUIRE(games.size() == 2);
    CHECK(games[0] == temp.Path() / "elsewhere");
    CHECK(games[1] == shelf / "Icewind Dale 2");
}

TEST_CASE("the usual places on Linux")
{
    const TempFolder temp;
    const stdfs::path home = temp.Path();
    const std::vector<stdfs::path> places {
        home / "GOG Games" / "a",
        home / ".wine" / "drive_c" / "GOG Games" / "b",
        home / "Games" / "icewind-dale-2" / "drive_c" / "GOG Games" / "c",
        home / "Games" / "Heroic" / "d",
        home / ".local" / "share" / "Steam" / "steamapps" / "compatdata" / "12345" / "pfx" / "drive_c" / "Program Files (x86)" / "GOG Galaxy" / "Games" / "e",
        home / ".var" / "app" / "com.usebottles.bottles" / "data" / "bottles" / "bottles" / "Old" / "drive_c" / "Program Files (x86)" / "Black Isle" / "f",
    };
    for (const stdfs::path& place : places)
        MakeGame(place);
    FakeSystem system;
    system.shelves = HomeShelves(home);
    CHECK(FindGames(system).size() == places.size());
}

TEST_CASE("Heroic's own list")
{
    const TempFolder temp;
    MakeGame(temp.Path() / "far" / "iwd2");
    Write(temp.Path() / ".config" / "heroic" / "gog_store" / "installed.json",
        "{\"installed\":[{\"appName\":\"1\",\"install_path\":\"" + ToUtf8Generic(temp.Path() / "far" / "iwd2") + "\"},{\"appName\":\"2\"}]}");
    FakeSystem system;
    system.named = HeroicGames(temp.Path());
    REQUIRE(system.named.size() == 1);
    CHECK(FindGames(system).size() == 1);
}

TEST_CASE("the free room of a folder that isn't there yet")
{
    const TempFolder temp;
    CHECK(RealSystem()->FreeSpace(temp.Path() / "not" / "yet") > 0);
}
