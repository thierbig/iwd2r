// Achievements (platform/achievements.h): when one is earned, and the file.
#include "platform/achievements.h"

#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <filesystem>
#include <fstream>
#include <map>

using namespace platform::achievements;

namespace {

struct Game {
    std::map<std::string, long> variables;
    World world;

    Game()
    {
        world.variable = [this](const std::string& name) { return variables.count(name) != 0 ? variables.at(name) : 0L; };
        world.clock = kTicksADay;
        for (int i = 0; i < 4; ++i)
            world.party.push_back({ "Hero " + std::to_string(i), "charbase", 10, i + 1, false });
    }
};

bool Has(const std::vector<Id>& ids, Id id) { return std::find(ids.begin(), ids.end(), id) != ids.end(); }

}

TEST_CASE("achievements: what a save shows counts at any time")
{
    Game game;
    CHECK(Standing(game.world).empty());
    game.variables = { { "CHAPTER", 2 }, { "BattleSquareWinRank4", 1 }, { "52Morohem_Master", 8 }, { "50HGhost", 1 } };
    game.world.visited = 74;
    game.world.party[2].kills = 499;
    CHECK(Standing(game.world) == std::vector<Id> { Id::Prologue, Id::ChapterOne });
    game.variables["BattleSquareWinRank7"] = 1;
    game.variables["52Morohem_Master"] = 9;
    game.variables["50HGhost"] = 2;
    game.variables["SH_Free_All_Slaves"] = 1;
    game.world.visited = 75;
    game.world.party[2].kills = 500;
    const std::vector<Id> ids = Standing(game.world);
    CHECK(ids.size() == 8);
    for (const Id id : { Id::BattleSquares, Id::EightChambers, Id::FellWood, Id::Slaves, Id::Travelled, Id::FiveHundred })
        CHECK(Has(ids, id));
}

TEST_CASE("achievements: how a chapter was finished counts when the next one begins")
{
    Game game;
    const Record none;
    CHECK(AtChapter(game.world, 3, none).empty());
    game.world.heartOfFury = true;
    game.world.party.resize(2);
    game.world.party[1].deadCat = true;
    CHECK(AtChapter(game.world, 3, none) == std::vector<Id> { Id::HeartOfFury, Id::SmallCompany, Id::DeadCat });

    Game six;
    six.world.party.assign(6, { "Bard", "charbase", 0, 2, false });
    CHECK(AtChapter(six.world, 1, none) == std::vector<Id> { Id::SixOfAKind });
    six.world.party[3].onlyClass = 0; // two classes
    CHECK(AtChapter(six.world, 1, none).empty());
    six.world.party.clear();
    CHECK(AtChapter(six.world, 1, none).empty());
}

TEST_CASE("achievements: Chapter One's own two need that its beginning was seen")
{
    Game game;
    game.variables["CHAPTER"] = 2;
    Record record;
    // An old save, loaded in Chapter Two or taken there from Chapter One.
    CHECK_FALSE(Has(Standing(game.world), Id::AllPresent));
    CHECK_FALSE(Has(Standing(game.world), Id::FourteenDays));
    CHECK(AtChapter(game.world, 2, record).empty());

    AddMark(record, Mark(game.world, 1));
    AddMark(record, Mark(game.world, 1));
    CHECK(record.watched.size() == 1);
    record = Read(Write(record)); // the game was closed in between
    game.world.clock = 14 * kTicksADay;
    CHECK(AtChapter(game.world, 2, record) == std::vector<Id> { Id::AllPresent, Id::FourteenDays });
    CHECK(AtChapter(game.world, 3, record).empty());
    game.world.clock += 1;
    CHECK(AtChapter(game.world, 2, record) == std::vector<Id> { Id::AllPresent });
    game.variables["_DEADcharbase"] = 1;
    CHECK(AtChapter(game.world, 2, record).empty());
    game.variables.erase("_DEADcharbase");
    game.world.party[1].script = "Nobody";
    game.variables["_DEADNobody"] = 1;
    CHECK(AtChapter(game.world, 2, record).empty());
    game.variables.erase("_DEADNobody");

    // Another party, and a clock before the beginning that was seen.
    Game other;
    for (Hero& hero : other.world.party)
        hero.name += " the Other";
    CHECK(AtChapter(other.world, 2, record).empty());
    game.world.clock = kTicksADay - 1;
    CHECK(AtChapter(game.world, 2, record).empty());

    // A cheat in it.
    game.world.clock = 2 * kTicksADay;
    CHECK_FALSE(Forget(record, other.world));
    CHECK(Forget(record, game.world));
    CHECK(AtChapter(game.world, 2, record).empty());
}

TEST_CASE("achievements: the file is written whole, and a broken one is no error")
{
    namespace stdfs = std::filesystem;
    const stdfs::path folder = stdfs::temp_directory_path() / "iwd2r-achievements-test";
    stdfs::create_directories(folder);
    const stdfs::path file = folder / "achievements.txt";
    stdfs::remove(file);
    SetFile(file.string());
    CHECK(Load().earned.empty());

    Record record;
    record.Add(Id::Ghost, "2027-01-01");
    record.Add(Id::Ghost, "2027-02-02");
    record.earned.push_back({ "of-a-later-version", "" });
    REQUIRE(Save(record));
    CHECK_FALSE(stdfs::exists(folder / "achievements.txt.new"));
    record = Load();
    REQUIRE(record.earned.size() == 2);
    CHECK(record.Has(Id::Ghost));
    CHECK(record.earned[0].day == "2027-01-01");
    CHECK(record.Find("of-a-later-version") != nullptr);

    std::ofstream(file, std::ios::binary) << std::string(1, '\0') + "\xFF earned\n earned\nearned Not/An/Id 1\r\nearned xvim someday\r\nwatched x\nwatched 1 99\n\n";
    record = Load();
    CHECK(record.watched.empty());
    REQUIRE(record.earned.size() == 1);
    CHECK(record.Has(Id::Xvim));
    CHECK(record.earned[0].day.empty());

    SetFile((folder / "missing" / "achievements.txt").string());
    CHECK_FALSE(Save(record));
    CHECK(Load().earned.empty());
    SetFile("");
}

TEST_CASE("achievements: every one has words, and several make one note")
{
    for (int i = 0; i < kCount; ++i) {
        const About& one = Of(static_cast<Id>(i));
        CHECK(Read(std::string("earned ") + one.id).Has(static_cast<Id>(i)));
        CHECK_FALSE(std::string(one.name).empty());
        CHECK(std::string(one.how).back() == '.');
    }
    CHECK(NoteFor({ Id::DeadCat }).title == "Good luck in the North");
    const Note many = NoteFor({ Id::Prologue, Id::ChapterOne, Id::ChapterTwo, Id::Ghost, Id::Xvim, Id::DeadCat });
    CHECK(many.title == "6 achievements earned");
    CHECK(many.lines.size() == 5);
    CHECK(many.lines.back() == "and 2 more");
}
