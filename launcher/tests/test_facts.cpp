// What a player may share with us: only after a yes, only these fields, and
// nothing that says who or where he is.
#include "fake_game.h"
#include "fake_server.h"

#include "launcher/core/facts.h"
#include "launcher/core/json.h"
#include "launcher/core/launcher.h"
#include "launcher/core/unattended.h"

#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <set>

using namespace launcher;
using namespace launcher_tests;

namespace {

void Put(std::string& data, size_t at, uint32_t value)
{
    for (size_t i = 0; i < 4; ++i)
        data[at + i] = static_cast<char>(value >> (8 * i) & 0xFFu);
}

struct Hero {
    std::string name;
    std::vector<std::pair<size_t, int>> levels; // class and level
};

// A save as the game writes it, as far as it is read here.
std::string MakeSave(int chapter, uint32_t time, const std::vector<Hero>& heroes)
{
    constexpr size_t kHead = 0xB4;
    constexpr size_t kEntry = 0x340;
    constexpr size_t kCreature = 0x300;
    const size_t creatures = kHead + heroes.size() * kEntry;
    const size_t variables = creatures + heroes.size() * kCreature;
    std::string data(variables + 2 * 0x54, '\0');
    data.replace(0, 8, "GAMEV2.2");
    Put(data, 0x08, time);
    Put(data, 0x20, kHead);
    Put(data, 0x24, static_cast<uint32_t>(heroes.size()));
    Put(data, 0x38, static_cast<uint32_t>(variables));
    Put(data, 0x3C, 2);
    for (size_t i = 0; i < heroes.size(); ++i) {
        const size_t entry = kHead + i * kEntry;
        const size_t creature = creatures + i * kCreature;
        Put(data, entry + 4, static_cast<uint32_t>(creature));
        Put(data, entry + 8, kCreature);
        data.replace(entry + 0x1E2, heroes[i].name.size(), heroes[i].name);
        data.replace(creature, 8, "CRE V2.2");
        for (const auto& level : heroes[i].levels)
            data[creature + 0x8B + level.first] = static_cast<char>(level.second);
    }
    data.replace(variables, 12, "Someone_DEAD");
    data.replace(variables + 0x54, 7, "CHAPTER");
    Put(data, variables + 0x54 + 0x28, static_cast<uint32_t>(chapter));
    return data;
}

const std::vector<Hero> kParty = { { "Thoradin Oakhelm", { { 2, 3 }, { 4, 2 } } }, { "Elwing", { { 10, 5 } } } };

// Every key of a JSON value with the way to it: "newest_saves/heroes/fighter".
void Keys(const Json& json, const std::string& way, std::set<std::string>& keys)
{
    for (const auto& member : json.Members()) {
        const std::string here = way.empty() ? member.first : way + "/" + member.first;
        keys.insert(here);
        Keys(member.second, here, keys);
    }
    for (const Json& item : json.Items())
        Keys(item, way, keys);
}

struct World {
    TempFolder temp;
    FakeSystem system;
    FakeServer server;
    stdfs::path game = temp.Path() / "Marta's Game";
    stdfs::path root = temp.Path() / "Marta iwd2r";
    stdfs::path program = temp.Path() / "new" / kProgramName;
    std::string url = server.Url("/facts");
    std::unique_ptr<Launcher> launcher;

    explicit World(bool installed = true)
    {
        MakeGame(game);
        Write(program, Read(FromUtf8(FAKE_PROGRAM)));
        stdfs::permissions(program, stdfs::perms::owner_all);
        server.Serve("/facts", { "", 204 });
        Open();
        if (!installed)
            return;
        InstallRequest request;
        request.source = ToUtf8(game);
        request.allowMods = true;
        Job job;
        REQUIRE(launcher->Install(request, job).Good());
    }

    void Open()
    {
        launcher.reset();
        launcher = std::make_unique<Launcher>(root, system);
        launcher->SetFactsAddress(url);
        REQUIRE(launcher->Open().Good());
        launcher->SetBundledProgram(program);
    }

    // What the window does at each start.
    bool Start()
    {
        Open();
        if (!launcher->BeginFacts())
            return false;
        return SendFacts(FactsText(launcher->CollectFacts()), launcher->FactsGoTo(), system.Web(), Job());
    }

    void Yesterday() const
    {
        FactsNote note = ReadFactsNote(root / "facts.json");
        note.day = "20200101";
        REQUIRE(WriteFactsNote(root / "facts.json", note));
    }

    stdfs::path Saves() const { return root / "games" / "vanilla" / "mpsave"; }
};

// All that may ever be sent. A new field needs a new decision: the player said
// yes to these (docs/telemetry.md, server/facts/worker.js).
const std::set<std::string> kFields = {
    "format", "number", "iwd2r", "system", "games",
    "enhanced_edition", "enhanced_edition/version", "enhanced_edition/parts",
    "hd_pack", "hd_pack/part", "hd_pack/version",
    "mods", "mods/game", "mods/name", "mods/version", "mods/parts", "other_mods",
    "newest_saves", "newest_saves/game", "newest_saves/chapter", "newest_saves/hours", "newest_saves/difficulty", "newest_saves/heroes",
    "newest_saves/heroes/barbarian", "newest_saves/heroes/bard", "newest_saves/heroes/cleric", "newest_saves/heroes/druid", "newest_saves/heroes/fighter", "newest_saves/heroes/monk",
    "newest_saves/heroes/paladin", "newest_saves/heroes/ranger", "newest_saves/heroes/rogue", "newest_saves/heroes/sorcerer", "newest_saves/heroes/wizard"
};

FactsSource Everything(const stdfs::path& folder)
{
    std::vector<Hero> party(1);
    for (size_t i = 0; i < kClasses; ++i)
        party[0].levels.emplace_back(i, static_cast<int>(i) + 1);
    Write(folder / "mpsave" / "000000004-Marta's save" / "ICEWIND2.GAM", MakeSave(2, 3000, party));
    Write(folder / "icewind2.ini", "[Game Options]\r\nDifficulty Level=4\r\n");
    FactsSource source;
    source.number = std::string(32, 'a');
    source.version = "0.1.0";
    source.games = { { "enhanced", folder } };
    source.enhancedVersion = "3.4.2";
    source.enhancedParts = { 1000, 30 };
    source.pack = { { "maps", 3 } };
    source.mods = { { "enhanced-mods", "repairs", "v18", { 1, 2 } } };
    source.otherMods = 2;
    return source;
}

}

TEST_CASE("facts: nothing is sent without a yes")
{
    World world;
    CHECK(world.launcher->HasFacts());
    CHECK(world.launcher->SharesFacts() == FactsAnswer::Open);
    CHECK(!world.Start());
    CHECK(world.launcher->FactsNumber().empty());
    CHECK(!stdfs::exists(world.root / "facts.json"));

    REQUIRE(world.launcher->AnswerFacts(false).Good());
    CHECK(!world.Start());
    CHECK(world.launcher->SharesFacts() == FactsAnswer::No);
    CHECK(world.server.Asked().empty());
}

TEST_CASE("facts: after the yes once a day, after the no never again")
{
    World world;
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    CHECK(world.server.Asked().empty()); // the window sends, right after it
    const std::string number = world.launcher->FactsNumber();
    CHECK(number.size() == 32);
    CHECK(number.find_first_not_of("0123456789abcdef") == std::string::npos);

    CHECK(world.Start());
    CHECK(!world.Start());
    CHECK(world.server.Asked() == std::vector<std::string> { "POST /facts" });
    CHECK(world.server.LastBody().find(number) != std::string::npos);
    CHECK(world.launcher->FactsNumber() == number);

    world.Yesterday();
    CHECK(world.Start());
    CHECK(world.server.Asked().size() == 2);

    // A yes after a no is a new number, and no second time on the same day.
    REQUIRE(world.launcher->AnswerFacts(false).Good());
    CHECK(Read(world.root / "facts.json").find(number) == std::string::npos);
    CHECK(!world.Start());
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    CHECK(world.launcher->FactsNumber() != number);
    CHECK(!world.Start());
    CHECK(world.server.Asked().size() == 2);
}

TEST_CASE("facts: right after the yes, and then not at the next start of that day")
{
    World world;
    CHECK(!world.launcher->BeginFacts());
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    CHECK(world.launcher->BeginFacts());
    CHECK(!world.launcher->BeginFacts());
    CHECK(!world.Start());
    // Nothing to tell without a game.
    World empty(false);
    REQUIRE(empty.launcher->AnswerFacts(true).Good());
    CHECK(!empty.launcher->BeginFacts());
}

TEST_CASE("facts: a failure is silent and waits for the next day")
{
    World world;
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    world.server.Serve("/facts", { "no", 500 });
    CHECK(!world.Start());
    CHECK(!world.Start());
    CHECK(world.server.Asked().size() == 1);
    // Nobody is sent on to another place.
    Served moved;
    moved.redirect = "/elsewhere";
    world.server.Serve("/facts", moved);
    world.Yesterday();
    CHECK(!world.Start());
    CHECK(world.server.Asked().size() == 2);
    // No server at all.
    world.url = "http://127.0.0.1:1/facts";
    world.Yesterday();
    CHECK(!world.Start());
    CHECK(ReadFactsNote(world.root / "facts.json").day != "20200101");
}

TEST_CASE("facts: without an address there is nothing to agree to")
{
    World world;
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    for (const char* url : { "", "http://example.org/facts", "ftp://example.org", "http://127.0.0.10/facts" }) {
        world.url = url;
        CHECK(!world.Start());
        CHECK(!world.launcher->HasFacts());
        CHECK(!SendFacts("{}", url, world.system.Web(), Job()));
    }
    CHECK(IsFactsAddress("https://example.org/facts"));
    CHECK(world.server.Asked().empty());
}

TEST_CASE("facts: nothing before a game is installed")
{
    World world(false);
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    CHECK(!world.Start());
    CHECK(world.server.Asked().empty());
}

TEST_CASE("facts: a note that can't be read is a no")
{
    const TempFolder temp;
    const stdfs::path file = temp.Path() / "facts.json";
    CHECK(ReadFactsNote(file).answer == FactsAnswer::Open);
    for (const char* text : { "", "{", "[]", "{\"answer\":\"yes\"}", "{\"answer\":\"yes\",\"number\":\"Marta\"}", "{\"answer\":1}" }) {
        Write(file, text);
        CHECK(ReadFactsNote(file).answer == FactsAnswer::No);
        CHECK(ReadFactsNote(file).number.empty());
    }
}

TEST_CASE("facts: exactly these fields")
{
    const TempFolder temp;
    const std::optional<Json> json = Json::Parse(FactsText(Everything(temp.Path())));
    REQUIRE(json);
    std::set<std::string> keys;
    Keys(*json, "", keys);
    CHECK(keys == kFields);
    CHECK((*json)["format"].AsInt() == 1);
    CHECK((*json)["games"].Items().size() == 1);
    CHECK((*json)["enhanced_edition"]["parts"].Items().size() == 2);
    CHECK((*json)["other_mods"].AsInt() == 2);
    const Json& save = (*json)["newest_saves"].Items().at(0);
    CHECK(save["chapter"].AsInt() == 2);
    CHECK(save["hours"].AsInt() == 10);
    CHECK(save["difficulty"].AsInt() == 4);
    CHECK(save["heroes"].Items().at(0)["wizard"].AsInt() == 11);
}

TEST_CASE("facts: no name, no folder and nothing about the computer")
{
    World world;
    Write(world.Saves() / "000000004-Marta's own save" / "ICEWIND2.GAM", MakeSave(3, 90000, kParty));
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    REQUIRE(world.Start());
    const std::string sent = world.server.LastBody() + world.server.LastHead();
    CHECK(world.server.LastBody() == FactsText(world.launcher->CollectFacts())); // what the window shows
    CHECK(sent.find("\"chapter\": 3") != std::string::npos);
    CHECK(sent.find("{ \"cleric\": 3, \"fighter\": 2 }") != std::string::npos);
    for (const char* secret : { "Marta", "Thoradin", "Oakhelm", "Elwing", "save\"", "mpsave", "000000004", "games/", "\\\\", "DEAD" })
        CHECK(sent.find(secret) == std::string::npos);
    const std::string body = world.server.LastBody();
    CHECK(body.find('/') == std::string::npos);
    CHECK(body.find('\\') == std::string::npos);
    CHECK(body.find(ToUtf8(HomeFolder().filename())) == std::string::npos);
    // Only these lines go along with it.
    std::set<std::string> lines;
    const std::string head = LowerAscii(world.server.LastHead());
    for (size_t at = head.find("\r\n") + 2; at < head.size(); at = head.find("\r\n", at) + 2) {
        const size_t colon = head.find(':', at);
        if (head.compare(at, 2, "\r\n") == 0 || colon == std::string::npos)
            break;
        lines.insert(head.substr(at, colon - at));
    }
    for (const std::string& line : lines) {
        const std::set<std::string> known = { "host", "user-agent", "accept", "content-type", "content-length", "connection", "cache-control", "pragma" };
        INFO(line);
        CHECK(known.count(line) == 1);
    }
    CHECK(head.find("user-agent: game-launcher\r\n") != std::string::npos);
}

TEST_CASE("facts: names of mods are only what a public page may hold")
{
    const TempFolder temp;
    FactsSource source = Everything(temp.Path());
    source.mods = {
        { "original-mods", "C:\\Users\\Marta\\mod", "1", { 1 } },
        { "original-mods", "marta@example.org", "1", { 1 } },
        { "original-mods", std::string(65, 'a'), "1", { 1 } },
        { "original-mods", "", "1", { 1 } },
        { "original-mods", "tweaks", "/home/marta", { 1, -4, 100000000 } },
    };
    source.otherMods = 0;
    const std::optional<Json> json = Json::Parse(FactsText(source));
    REQUIRE(json);
    CHECK((*json)["other_mods"].AsInt() == 4);
    REQUIRE((*json)["mods"].Items().size() == 1);
    CHECK((*json)["mods"].Items()[0]["version"].AsText() == "unknown");
    CHECK((*json)["mods"].Items()[0]["parts"].Items().size() == 1);
}

TEST_CASE("facts: only the newest save counts")
{
    World world;
    const auto save = [&](const std::string& name, int chapter, int minutes) {
        const stdfs::path file = world.Saves() / name / "ICEWIND2.GAM";
        Write(file, MakeSave(chapter, 300, kParty));
        stdfs::last_write_time(file, stdfs::file_time_type::clock::now() - std::chrono::minutes(minutes));
    };
    save("000000001-Quick-Save", 1, 30);
    save("000000002-Later", 4, 10);
    save("000000003-Earlier", 6, 20);
    save("default", 5, 0);
    const auto saves = [&] { return (*Json::Parse(FactsText(world.launcher->CollectFacts())))["newest_saves"]; };
    REQUIRE(saves().Items().size() == 1);
    CHECK(saves().Items()[0]["chapter"].AsInt() == 4);
    CHECK(saves().Items()[0].Find("difficulty") == nullptr);
    // When it is broken, there is nothing to say; the rest still goes.
    Write(world.Saves() / "000000009-Broken" / "ICEWIND2.GAM", "GAMEV2.2 and then nothing");
    CHECK(saves().Items().empty());
    CHECK((*Json::Parse(FactsText(world.launcher->CollectFacts())))["games"].Items().size() == 1);
}

TEST_CASE("facts: a broken save is none, and never more than that")
{
    const std::string good = MakeSave(5, 1200, kParty);
    const std::optional<SaveFacts> read = ReadSaveFacts(good);
    REQUIRE(read);
    CHECK(read->chapter == 5);
    CHECK(read->hours == 4);
    REQUIRE(read->heroes.size() == 2);
    CHECK(read->heroes[1][10] == 5);

    CHECK(!ReadSaveFacts(""));
    for (size_t size = 0; size < good.size(); size += 7)
        CHECK(!ReadSaveFacts(good.substr(0, size)));
    // Every place and number in the head and the tables, set to what hurts.
    const std::vector<size_t> places = { 0, 0x20, 0x24, 0x38, 0x3C, 0xB4 + 4, 0xB4 + 0x340 + 4 };
    for (const size_t place : places) {
        for (const uint32_t value : { 0u, 7u, 0x7FFFFFFFu, 0x80000000u, 0xFFFFFFFFu, 0xFFFFFFF8u, static_cast<uint32_t>(good.size()), static_cast<uint32_t>(good.size() - 4) }) {
            std::string bad = good;
            Put(bad, place, value);
            const std::optional<SaveFacts> save = ReadSaveFacts(bad);
            INFO(place << " " << value);
            // Without a chapter it is the start of the story.
            CHECK((!save || ((place == 0x38 || place == 0x3C) && save->chapter == 0)));
        }
    }
    std::string high = good;
    Put(high, good.size() - 0x54 + 0x28, 4000);
    CHECK(!ReadSaveFacts(high));
}

TEST_CASE("facts: the unattended run neither asks nor sends")
{
    World world;
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    world.launcher.reset();
    const std::string before = Read(world.root / "facts.json");
    Write(world.temp.Path() / "answers.json", "{\"folder\":\"" + ToUtf8Generic(world.root) + "\",\"program\":\"" + ToUtf8Generic(world.program) + "\",\"do\":[\"settings\",\"play\"],\"test\":{\"facts\":{\"url\":\"" + world.url + "\"}}}");
    CHECK(RunUnattended(ToUtf8(world.temp.Path() / "answers.json"), world.system) == 0);
    CHECK(world.server.Asked().empty());
    CHECK(Read(world.root / "facts.json") == before);
}

TEST_CASE("facts: Uninstall takes the note along")
{
    World world;
    REQUIRE(world.launcher->AnswerFacts(true).Good());
    Job job;
    UninstallReport report;
    REQUIRE(world.launcher->Uninstall(false, job, report).Good());
    CHECK(!stdfs::exists(world.root));
}
