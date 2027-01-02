// The player's switches (platform/player_options.h) and which quick saves make
// room for a new one (platform/quick_saves.h).
#include <catch2/catch_test_macros.hpp>

#include "platform/player_options.h"
#include "platform/quick_saves.h"

#include <map>
#include <set>
#include <string>
#include <vector>

namespace options = platform::player_options;
namespace saves = platform::quick_saves;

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

TEST_CASE("quick saves: the option", "[quicksaves]")
{
    int keep = -1;
    CHECK((saves::ParseOption("off", &keep) && keep == 0));
    CHECK((saves::ParseOption("on", &keep) && keep == saves::kUsual));
    CHECK((saves::ParseOption("1", &keep) && keep == 1));
    CHECK((saves::ParseOption("10", &keep) && keep == 10));
    CHECK_FALSE(saves::ParseOption("11", &keep));
    CHECK(keep == 0);
    CHECK_FALSE(saves::ParseOption("", &keep));
    CHECK_FALSE(saves::ParseOption("-3", &keep));
}

namespace {

// mpsave: each folder with the number of the save in it.
struct Disk {
    std::map<std::string, int> folders;
    std::set<int> given;
    int next = 100;

    void Save(int keep)
    {
        std::set<std::string> there;
        for (const auto& folder : folders)
            there.insert(folder.first);
        const auto second = folders.find(saves::Folder(2));
        const auto backup = folders.find(saves::kBackup);
        const bool newer = backup != folders.end() && (second == folders.end() || backup->second > second->second);
        for (const saves::Step& step : saves::MakeRoom(there, keep, newer)) {
            REQUIRE(folders.count(step.from) == 1);
            if (step.to.empty())
                given.insert(folders[step.from]);
            else {
                REQUIRE(folders.count(step.to) == 0);
                folders[step.to] = folders[step.from];
            }
            folders.erase(step.from);
        }
        REQUIRE(folders.count(saves::Folder(1)) == 0);
        folders[saves::Folder(1)] = next++;
    }
    int At(int place) const
    {
        const auto it = folders.find(saves::Folder(place));
        return it == folders.end() ? 0 : it->second;
    }
};

}

TEST_CASE("quick saves: the last ones are kept in turn", "[quicksaves]")
{
    Disk disk;
    for (int i = 0; i < 6; i++)
        disk.Save(4);
    CHECK(disk.At(1) == 105);
    CHECK(disk.At(2) == 104);
    CHECK(disk.At(3) == 103);
    CHECK(disk.At(4) == 102);
    CHECK(disk.folders.size() == 4);
    CHECK(disk.given == std::set<int> { 100, 101 });

    // Fewer: the rest stays where it is.
    disk.Save(1);
    CHECK(disk.At(1) == 106);
    CHECK(disk.At(4) == 102);
    disk.Save(2);
    CHECK(disk.At(2) == 106);
    CHECK(disk.At(3) == 103);

    Disk ten;
    for (int i = 0; i < 12; i++)
        ten.Save(10);
    CHECK(ten.folders.size() == 10);
    CHECK(ten.At(10) == 102);
    CHECK(saves::Folder(9) < saves::Folder(10)); // as the list is sorted
}

TEST_CASE("quick saves: the original's two are not lost", "[quicksaves]")
{
    Disk disk;
    disk.folders = { { saves::Folder(1), 50 }, { saves::kBackup, 49 }, { "000000004-Mine", 7 } };
    disk.Save(4);
    CHECK(disk.At(2) == 50);
    CHECK(disk.At(3) == 49);
    CHECK(disk.folders.count(saves::kBackup) == 0);

    // Off for a while, and on again: no room, so it stays.
    disk.Save(4);
    disk.folders[saves::kBackup] = disk.next++;
    disk.Save(4);
    CHECK(disk.folders.count(saves::kBackup) == 1);
    CHECK(disk.folders.count("000000004-Mine") == 1);

    // Older than the others: it is no quick save of this row.
    Disk old;
    old.folders = { { saves::kBackup, 10 }, { saves::Folder(2), 20 } };
    old.Save(4);
    CHECK(old.folders.count(saves::kBackup) == 1);
}
