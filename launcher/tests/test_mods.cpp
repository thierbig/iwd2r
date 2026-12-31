// The player's mods: reading them, the lists, and the games built with them.
// The mods are made up here, and a small stand-in installs them.
#include "fake_game.h"
#include "fake_server.h"
#include "fake_zip.h"

#include "launcher/core/ini.h"
#include "launcher/core/launcher.h"
#include "launcher/core/sha256.h"
#include "launcher/core/unzip.h"
#include "launcher/core/version.h"

#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <cstdlib>

using namespace launcher;
using namespace launcher_tests;

namespace {

// A mod's script with these choices, one line each (fake_weidu.cpp).
std::string Script(const std::string& choices, const std::string& head = {})
{
    return "BACKUP ~x~\r\nAUTHOR ~Somebody~\r\nVERSION ~v1~\r\n" + head + "LANGUAGE ~American English~ ~english~ ~x.tra~\r\n" + choices;
}

struct Files {
    std::vector<ZipFile> files;
};

// A usual mod: its folder with script, data and the .ini beside it.
Files MakeMod(const std::string& id, const std::string& choices, const std::string& ini = {}, const std::string& data = "data")
{
    Files mod;
    mod.files.push_back({ id + "/setup-" + id + ".tp2", Script(choices) });
    mod.files.push_back({ id + "/data.txt", data });
    mod.files.push_back({ "setup-" + id + ".exe", "never needed" });
    if (!ini.empty())
        mod.files.push_back({ id + "/" + id + ".ini", "[Metadata]\r\n" + ini });
    return mod;
}

struct World {
    TempFolder temp;
    FakeSystem system;
    FakeServer server;
    stdfs::path game = temp.Path() / "The Player's Game";
    stdfs::path root = temp.Path() / "iwd2r";
    stdfs::path program = temp.Path() / "new" / kProgramName;
    std::map<std::string, std::string> before;
    Iwd2eeSources sources = PinnedSources();
    AskPlayer ask;
    ApplyReport report;
    std::unique_ptr<Launcher> launcher;

    explicit World(bool enhanced = false)
    {
        MakeGame(game);
        before = Snapshot(game);
        Write(program, Read(FromUtf8(FAKE_PROGRAM)) + "iwd2r's IWD2EE Lua is not in");
        stdfs::permissions(program, stdfs::perms::owner_all);
        Write(program.parent_path() / "iwd2ee" / "iwd2r" / "iwd2r_Boot.lua", "boot");
        Write(program.parent_path() / "iwd2ee" / "ieex_override" / "IEex.lua", "lua");
        const std::string patch = "iwd2ee_mod_compatibility_patch";
        const std::string mod = MakeZip({ { "IWD2EE-1/iwd2ee/iwd2ee.tp2", "the parts\r\n" }, { "IWD2EE-1/" + patch + "/" + patch + ".tp2", Script("BEGIN ~Compatibility patch~ DESIGNATED 0\r\n") } });
#ifdef _WIN32
        const std::string name = "WeiDU/weidu.exe";
#else
        const std::string name = "WeiDU/weidu";
#endif
        const std::string weidu = MakeZip({ { name, Read(FromUtf8(FAKE_WEIDU)), true, 0100755 } });
        const auto serve = [&](Download& download, const std::string& path, const std::string& data) {
            download.url = server.Url(path);
            download.size = data.size();
            download.sha256 = Sha256Of(data);
            server.Serve(path, { data });
        };
        serve(sources.mod, "/mod.zip", mod);
        serve(sources.weidu, "/weidu.zip", weidu);
        sources.modContent.clear();
        sources.weiduProgram = name;
        Open();
        InstallRequest request;
        request.source = ToUtf8(game);
        request.allowMods = true; // it has a WeiDU.log
        request.game = enhanced ? Game::Iwd2ee : Game::Vanilla;
        Job job;
        REQUIRE(launcher->Install(request, job).Good());
        if (enhanced)
            Write(root / "games" / "iwd2ee" / "override" / "usInitialModifications.txt", "for the patch");
    }

    // The player's own game must be the same after everything a test did.
    ~World() { CHECK(Snapshot(game) == before); }

    void Open()
    {
        launcher.reset();
        launcher = std::make_unique<Launcher>(root, system);
        REQUIRE(launcher->Open().Good());
        launcher->SetBundledProgram(program);
        launcher->SetSources(sources);
        launcher->SetGitHub(server.Url(""));
    }

    Result AddFrom(const stdfs::path& path, bool enhanced = false)
    {
        Job job;
        std::vector<std::string> added;
        Result result = launcher->Mods().Add(path, {}, {}, launcher->ModLister(), job, added);
        for (const std::string& id : added) {
            const Result listed = launcher->Mods().Enlist(id, enhanced, launcher->Facts(enhanced ? Game::Iwd2ee : Game::Vanilla));
            result = listed.Good() ? result : listed;
        }
        return result;
    }

    Result Add(const Files& mod, bool enhanced = false)
    {
        Write(temp.Path() / "a mod.zip", MakeZip(mod.files));
        return AddFrom(temp.Path() / "a mod.zip", enhanced);
    }

    // Every mod with every choice, and in this order.
    void Choose(const std::vector<std::string>& ids, bool enhanced = false)
    {
        ModList list;
        for (const std::string& id : ids) {
            ListedMod mod;
            mod.id = id;
            REQUIRE(launcher->Mods().Find(id) != nullptr);
            for (const ModChoice& choice : launcher->Mods().Find(id)->choices)
                mod.choices.push_back(choice.number);
            list.push_back(mod);
        }
        REQUIRE(launcher->Mods().SetList(enhanced, list).Good());
    }

    Result Apply(Game base = Game::Vanilla, const std::string& stopAt = {}, bool bringSaves = false)
    {
        Job job;
        job.onChange = [&](const Progress& progress) {
            if (!stopAt.empty() && progress.doing.find(stopAt) != std::string::npos && (progress.total == 0 || !progress.bytes || progress.done > 0))
                job.Stop();
        };
        ApplyRequest request;
        request.game = base;
        request.bringSaves = bringSaves;
        request.ask = ask;
        return launcher->ApplyMods(request, job, report);
    }

    std::vector<std::string> Listed(bool enhanced = false) const
    {
        std::vector<std::string> ids;
        for (const ListedMod& mod : launcher->Mods().List(enhanced))
            ids.push_back(mod.id);
        return ids;
    }

    stdfs::path Base() const { return root / "games" / "vanilla"; }
    stdfs::path Modded() const { return root / "games" / "vanilla-mods"; }
    std::string Order() const { return Read(Modded() / "override" / "order.2da"); }
};

const char kOne[] = "BEGIN ~The only thing~ DESIGNATED 0\r\n";

const ChoiceResult* Of(const ApplyReport& report, const std::string& id, int number)
{
    for (const ModResult& mod : report.mods) {
        for (const ChoiceResult& choice : mod.choices) {
            if (mod.id == id && choice.number == number)
                return &choice;
        }
    }
    return nullptr;
}

using Names = std::vector<std::string>;

}

TEST_CASE("a mod's script says what it is")
{
    const ModScript script = ReadScript(
        "// BEGIN ~not this~\nBACKUP ~x~ AUTHOR \"Me\" VERSION ~v2~ README ~mod/readme-%LANGUAGE%.html~\n"
        "LANGUAGE ~English~ ~english~ ~mod/tra/english/setup.tra~\nLANGUAGE ~Deutsch~ ~german~ ~mod/tra/german/setup.tra~\n"
        "ALWAYS ACTION_DEFINE_ASSOCIATIVE_ARRAY x BEGIN ~a~ => ~b~ END END\n"
        "BEGIN @1 DESIGNATED 10 GROUP @90 LABEL ~l~ REQUIRE_PREDICATE GAME_IS ~bg2 tob~ @7\nCOPY ~BEGIN~ ~x~\n"
        "BEGIN ~two~ SUBCOMPONENT ~Pick~ (GAME_IS ~iwd2~) FORBID_COMPONENT ~setup-other.tp2~ ~3~ @8\n"
        "/* BEGIN ~nor this~ */ BEGIN @3 REQUIRE_PREDICATE (NOT GAME_IS ~iwd2~ OR FILE_EXISTS_IN_GAME ~a.itm~) @9 NO_LOG_RECORD\n");
    CHECK(script.author == "Me");
    CHECK(script.version == "v2");
    REQUIRE(script.languages.size() == 2);
    CHECK(script.languages[1].name == "Deutsch");
    CHECK(script.texts[0] == Names { "mod/tra/english/setup.tra" });
    REQUIRE(script.needs.size() == 3);
    GameFacts facts;
    facts.files = { "b.itm" };
    const auto fit = [&](int number) { return CheckFit({ number, "", "", "", script.needs.at(number) }, facts).kind; };
    CHECK(fit(10) == Fit::Kind::OtherGame);
    CHECK(fit(11) == Fit::Kind::Yes);
    CHECK(fit(12) == Fit::Kind::Missing);
    facts.parts = { { "other", 3 } };
    CHECK(fit(11) == Fit::Kind::NotWith);
    CHECK(CheckFit({ 11, "", "", "", script.needs.at(11) }, facts).part.mod == "other");
    facts.files = { "a.itm" };
    CHECK(fit(12) == Fit::Kind::Yes);
    facts.files.clear(); // not known: never held against it
    CHECK(fit(12) == Fit::Kind::Yes);
}

TEST_CASE("conditions of choices")
{
    const auto fit = [](const std::string& words, const std::vector<GameFacts::Part>& parts = {}) { return CheckFit({ 0, "", "", "", { words } }, { parts, {} }).kind; };
    CHECK(fit("GAME_IS ~BG2 IWD2~") == Fit::Kind::Yes);
    CHECK(fit("GAME_IS ~iwd iwd2ee~") == Fit::Kind::OtherGame);
    CHECK(fit("NOT GAME_IS ~iwd2~") == Fit::Kind::OtherGame);
    CHECK(fit("!GAME_IS ~iwd2~ || MOD_IS_INSTALLED ~x.tp2~ 1") == Fit::Kind::Needs);
    CHECK(fit("MOD_IS_INSTALLED ~x.tp2~ 1", { { "x", 1 } }) == Fit::Kind::Yes);
    CHECK(fit("!MOD_IS_INSTALLED ~setup-x.tp2~ ~1~", { { "x", 1 } }) == Fit::Kind::NotWith);
    CHECK(fit("(ENGINE_IS ~tob~ AND FILE_EXISTS ~x/y.txt~)") == Fit::Kind::OtherGame);
    CHECK(fit("FILE_CONTAINS ~x~ ~y~ AND IDS_OF_SYMBOL (~a~ ~b~) = 3") == Fit::Kind::Yes);
    CHECK(fit("0") == Fit::Kind::OtherGame);
    CHECK(fit("(((") == Fit::Kind::Yes);
    CHECK(fit("") == Fit::Kind::Yes);
    CHECK(fit(std::string(5000, '(') + "GAME_IS ~tob~") == Fit::Kind::Yes);
}

TEST_CASE("text of mods is shown as text")
{
    CHECK(Shown("caf\xE9 \x96 \x93x\x94\r\nnext\x07") == "caf\xC3\xA9 \xE2\x80\x93 \xE2\x80\x9Cx\xE2\x80\x9D\nnext ");
    CHECK(Shown("\xEF\xBB\xBF"
                "caf\xC3\xA9")
        == "caf\xC3\xA9");
    CHECK(ShownLine("  one\r\n\t two ") == "one two");
    CHECK(ModId("cdtweaks\\Setup-CDTweaks.TP2") == "cdtweaks");
    CHECK(ModId("iwd2-ease") == "iwd2-ease");
}

TEST_CASE("where a mod lies in an archive")
{
    const auto find = [](const Names& names) {
        std::string all;
        for (const FoundScript& found : FindScripts(names))
            all += "[" + found.prefix + "|" + found.script + "]";
        return all;
    };
    CHECK(find({ "a/a.tp2", "a/lib/other.tp2", "readme.txt" }) == "[|a/a.tp2]");
    CHECK(find({ "setup-a.tp2", "a/x" }) == "[|setup-a.tp2]");
    CHECK(find({ "Top-1.2/a/setup-a.tp2", "Top-1.2/README.md" }) == "[Top-1.2/|a/setup-a.tp2]");
    CHECK(find({ "Top/setup-a.tp2", "Top/a/x", "Top/b/b.tp2" }) == "[Top/|setup-a.tp2][Top/|b/b.tp2]");
    // Only the mod's own folder, under GitHub's name for it.
    CHECK(find({ "a-master/setup-a.tp2", "a-master/lib/x" }) == "[|a-master/setup-a.tp2]");
    CHECK(find({ "x/readme.txt" }).empty());
}

TEST_CASE("adding a mod")
{
    World world;
    REQUIRE(world.Add(MakeMod("gold", "BEGIN ~More gold~ DESIGNATED 5\r\nBEGIN ~A little~ DESIGNATED 6 SUBCOMPONENT ~How much~ GROUP ~Extras~\r\nBEGIN ~A lot~ DESIGNATED 7 SUBCOMPONENT ~How much~ GROUP ~Extras~\r\n",
                          "Name = Gold for all\r\nDescription = \"More of it.\"\r\nHomepage = https://example.org/gold\r\nForum = javascript:alert(1)\r\nBefore = other, third\r\n"))
                .Good());
    const Mod* const mod = world.launcher->Mods().Find("gold");
    REQUIRE(mod != nullptr);
    CHECK(mod->name == "Gold for all");
    CHECK(mod->author == "Somebody");
    CHECK(mod->about == "More of it.");
    CHECK(mod->version == "v1");
    CHECK(mod->page == "https://example.org/gold");
    CHECK(mod->forum.empty()); // no address a browser should get
    CHECK(mod->before == Names { "other", "third" });
    REQUIRE(mod->choices.size() == 3);
    CHECK(mod->choices[2].FullName() == "How much -> A lot");
    CHECK(mod->choices[2].heading == "Extras");
    CHECK(world.Listed() == Names { "gold" });
    CHECK(world.launcher->Mods().List(false)[0].choices.empty()); // the player's to make
    // Their installer program stays out.
    CHECK_FALSE(stdfs::exists(world.root / "mods" / "gold" / "files" / "setup-gold.exe"));
    // Only one answer to a question.
    world.Choose({ "gold" });
    CHECK(world.launcher->Mods().List(false)[0].choices == std::vector<int> { 5, 6 });
    // All of it is there again the next time.
    world.Open();
    REQUIRE(world.launcher->Mods().Find("gold") != nullptr);
    CHECK(world.launcher->Mods().Find("gold")->choices.size() == 3);
    CHECK(world.launcher->Mods().List(false)[0].choices == std::vector<int> { 5, 6 });
    // A newer version takes its place, and what is still there stays chosen.
    REQUIRE(world.Add(MakeMod("gold", "BEGIN ~More gold~ DESIGNATED 5\r\n")).Good());
    CHECK(world.Listed() == Names { "gold" });
    CHECK(world.launcher->Mods().List(false)[0].choices == std::vector<int> { 5 });
    REQUIRE(world.launcher->Mods().Remove("gold", false).Good());
    CHECK(world.launcher->Mods().All().empty());
    CHECK_FALSE(stdfs::exists(world.root / "mods" / "gold"));
}

TEST_CASE("a mod from a folder, from its script and under another name")
{
    World world;
    const stdfs::path folder = world.temp.Path() / "Downloads";
    Write(folder / "one" / "setup-one.tp2", Script(kOne));
    Write(folder / "one" / "data.txt", "x");
    REQUIRE(world.AddFrom(folder / "one").Good());
    Write(folder / "two" / "two.tp2", Script(kOne));
    REQUIRE(world.AddFrom(folder / "two" / "two.tp2").Good());
    // As GitHub packs a page whose top is the mod's folder.
    Write(folder / "three-mod-main" / "setup-three.tp2", Script(kOne, "README ~three/readme.txt~\r\n"));
    Write(folder / "three-mod-main" / "readme.txt", "read me");
    REQUIRE(world.AddFrom(folder / "three-mod-main").Good());
    CHECK(world.launcher->Mods().Find("three")->script == "three/setup-three.tp2");
    // Its folder beside its script, inside another one.
    Write(folder / "All of it" / "setup-four.tp2", Script(kOne));
    Write(folder / "All of it" / "four" / "data.txt", "x");
    Write(folder / "All of it" / "override" / "never.itm", "x");
    REQUIRE(world.AddFrom(folder / "All of it").Good());
    CHECK_FALSE(stdfs::exists(world.root / "mods" / "four" / "files" / "override"));
    CHECK(world.launcher->Mods().List(false).size() == 4);
    REQUIRE(world.Apply().Good());
    CHECK(world.Order().find("three 0") != std::string::npos);
    CHECK(Read(folder / "one" / "setup-one.tp2") == Script(kOne)); // theirs is as it was
}

TEST_CASE("what isn't a mod is refused, and says what to do")
{
    World world;
    const auto refused = [&](const Result& result, Code code, const std::string& words) {
        INFO(result.message);
        CHECK(result.code == code);
        CHECK(result.message.find(words) != std::string::npos);
    };
    Write(world.temp.Path() / "mod.rar", "Rar!....");
    refused(world.AddFrom(world.temp.Path() / "mod.rar"), Code::Refused, "Unpack it and drop the folder here");
    Write(world.temp.Path() / "setup.exe", "MZ....");
    refused(world.AddFrom(world.temp.Path() / "setup.exe"), Code::Refused, "Unpack it and drop the folder here");
    refused(world.AddFrom(world.game), Code::BadFolder, "whole game");
    refused(world.AddFrom(world.temp.Path() / "nowhere"), Code::ReadFailed, "Can't find");
    refused(world.Add({ { { "x/readme.txt", "x" } } }), Code::Refused, "no .tp2");
    refused(world.Add({ { { "x/mod.7z", "x" } } }), Code::Refused, "another archive");
    refused(world.Add(MakeMod("iwd2ee", kOne)), Code::Refused, "start page");
    refused(world.Add(MakeMod("bg", "BEGIN ~A~ DESIGNATED 0 REQUIRE_PREDICATE GAME_IS ~bg2 tob~ ~no~\r\n", "Name = For Baldur's Gate\r\n")), Code::OtherGame, "For Baldur's Gate is made for other games");
    refused(world.Add(MakeMod("bad", "broken\r\n")), Code::Refused, "parse error");
    refused(world.Add({ { { "a/a.tp2", Script(kOne) }, { "a/link", "/etc/passwd", true, 0120777 } } }), Code::Refused, "");
    refused(world.Add({ { { "a/a.tp2", Script(kOne) }, { "../b", "x" } } }), Code::Refused, "");
#ifndef _WIN32
    Write(world.temp.Path() / "linked" / "linked.tp2", Script(kOne));
    stdfs::create_directory_symlink(world.game, world.temp.Path() / "linked" / "game");
    refused(world.AddFrom(world.temp.Path() / "linked"), Code::Refused, "link");
#endif
    CHECK(world.launcher->Mods().All().empty());
    CHECK(ListNames(world.root / "mods").empty());
}

TEST_CASE("the order the mods want")
{
    World world;
    REQUIRE(world.Add(MakeMod("last", kOne, "After = first, middle\r\n")).Good());
    REQUIRE(world.Add(MakeMod("first", kOne)).Good());
    REQUIRE(world.Add(MakeMod("middle", kOne, "After = first\r\n")).Good());
    REQUIRE(world.Add(MakeMod("free", kOne)).Good());
    ModShelf& mods = world.launcher->Mods();
    CHECK(world.Listed() == Names { "first", "middle", "last", "free" });
    CHECK(mods.Troubles(mods.List(false)).empty());
    // The player has the last word, and is told.
    world.Choose({ "last", "free", "first", "middle" });
    CHECK(world.Listed() == Names { "last", "free", "first", "middle" });
    const std::vector<OrderTrouble> troubles = mods.Troubles(mods.List(false));
    REQUIRE(troubles.size() == 2);
    CHECK(troubles[0].first == "first");
    CHECK(troubles[0].then == "last");
    ModList list = mods.List(false);
    CHECK(mods.Sort(list).empty());
    REQUIRE(list.size() == 4);
    CHECK(list[0].id == "free");
    CHECK(list[1].id == "first");
    CHECK(list[3].id == "last");
    // A circle is named, and what isn't in it is put right all the same.
    REQUIRE(world.Add(MakeMod("first", kOne, "After = last\r\n")).Good());
    world.Choose({ "last", "middle", "first", "free" });
    list = mods.List(false);
    const Names circle = mods.Sort(list);
    CHECK(circle.size() >= 2);
    CHECK(std::find(circle.begin(), circle.end(), "free") == circle.end());
    CHECK(list.size() == 4);
}

TEST_CASE("a game with mods is built beside the clean one")
{
    World world;
    const auto clean = Snapshot(world.Base());
    REQUIRE(world.Add(MakeMod("one", "BEGIN ~First~ DESIGNATED 1\r\nBEGIN ~Second~ DESIGNATED 2 // warn a little\r\nBEGIN ~Quiet~ DESIGNATED 3 // unlogged\r\n")).Good());
    REQUIRE(world.Add(MakeMod("two", kOne)).Good());
    world.Choose({ "one", "two" });
    ModPlan plan = world.launcher->PlanMods(Game::Vanilla);
    CHECK(plan.needed);
    CHECK(plan.first);
    CHECK(plan.added == Names { "one", "two" });
    CHECK(world.launcher->ToPlay() == Game::Vanilla);
    const Result result = world.Apply();
    INFO(result.message);
    REQUIRE(result.Good());
    CHECK(world.Order() == "one 1 \none 2 \none 3 \ntwo 0 \n");
    REQUIRE(Of(world.report, "one", 2) != nullptr);
    CHECK(Of(world.report, "one", 2)->kind == ChoiceResult::Kind::Warned);
    CHECK(Of(world.report, "one", 2)->why.find("a little") != std::string::npos);
    CHECK(Of(world.report, "one", 3)->kind == ChoiceResult::Kind::Installed);
    CHECK(Snapshot(world.Base()) == clean);
    CHECK_FALSE(world.launcher->PlanMods(Game::Vanilla).needed);
    CHECK(world.launcher->ToPlay() == Game::VanillaMods);
    CHECK_FALSE(stdfs::exists(world.root / "games" / "vanilla-mods.new"));
    CHECK_FALSE(stdfs::exists(world.root / "games" / "vanilla-mods.old"));
    Job job;
    REQUIRE(world.launcher->Play(job, Game::VanillaMods).Good());
    CHECK(Read(FromUtf8(world.launcher->Last().log)).find("vanilla-mods") != std::string::npos);
    IniFile ini;
    REQUIRE(ini.Load(world.Modded() / "icewind2.ini"));
    CHECK(ini.Get("Alias", "HD0:").value_or("") == "..\\vanilla-mods\\");
    world.Open();
    CHECK(world.launcher->Ready(Game::VanillaMods));
    CHECK(world.launcher->Last().game == Game::VanillaMods);
    CHECK(world.launcher->ModResults(Game::Vanilla).size() == 2);
    CHECK_FALSE(world.launcher->PlanMods(Game::Vanilla).needed);
    std::string path;
    REQUIRE(world.launcher->SaveReport(path).Good());
    CHECK(Read(FromUtf8(path)).find("Mod: one v1, choices 1 2 3") != std::string::npos);
    // Settings reach it as well.
    Settings settings = world.launcher->CurrentSettings();
    settings.smoothCreatures = !settings.smoothCreatures;
    REQUIRE(world.launcher->SaveSettings(settings).Good());
    CHECK(world.launcher->CurrentSettings().smoothCreatures == settings.smoothCreatures);

    // Without one of them: built anew without it.
    ModList list = world.launcher->Mods().List(false);
    list[0].on = false;
    REQUIRE(world.launcher->Mods().SetList(false, list).Good());
    plan = world.launcher->PlanMods(Game::Vanilla);
    CHECK(plan.needed);
    CHECK(plan.removed == Names { "one" });
    REQUIRE(world.Apply().Good());
    CHECK(world.Order() == "two 0 \n");
    CHECK_FALSE(stdfs::exists(world.Modded() / "one"));
}

TEST_CASE("the order decides, and another one is a change")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Add(MakeMod("two", kOne)).Good());
    REQUIRE(world.Apply().Good());
    CHECK(Read(world.Modded() / "override" / "shared.2da") == "two");
    world.Choose({ "two", "one" });
    CHECK(world.launcher->PlanMods(Game::Vanilla).moved);
    REQUIRE(world.Apply().Good());
    CHECK(Read(world.Modded() / "override" / "shared.2da") == "one");
}

TEST_CASE("new mods at the end go on top of what is there")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Apply().Good());
    REQUIRE(world.Add(MakeMod("two", kOne)).Good());
    Names installed;
    Job job;
    std::string doing;
    job.onChange = [&](const Progress& progress) {
        if (progress.doing != doing && progress.doing.find("Installing") == 0)
            installed.push_back(progress.doing);
        doing = progress.doing;
    };
    ApplyRequest request;
    REQUIRE(world.launcher->ApplyMods(request, job, world.report).Good());
    CHECK(installed == Names { "Installing two (2 of 2)" });
    CHECK(world.report.mods.size() == 2);
    CHECK(world.Order() == "one 0 \ntwo 0 \n");
    const auto quick = Snapshot(world.Modded() / "override");
    // The same as from the start.
    installed.clear();
    request.afresh = true;
    REQUIRE(world.launcher->ApplyMods(request, job, world.report).Good());
    CHECK(installed.size() == 2);
    CHECK(Read(world.Modded() / "override" / "order.2da") == "one 0 \ntwo 0 \n");
    CHECK(quick.size() == Snapshot(world.Modded() / "override").size());
    // Not on top of a game something happened to.
    Write(world.Modded() / "override" / "one-0.2da", "something else");
    REQUIRE(world.Add(MakeMod("three", kOne)).Good());
    REQUIRE(world.Apply().Good());
    CHECK(Read(world.Modded() / "override" / "one-0.2da") == "data");
}

TEST_CASE("a mod may leave a choice out by itself")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", "BEGIN ~First~ DESIGNATED 1\r\nBEGIN ~Stacks~ DESIGNATED 2 // skip The other mod does this already\r\n")).Good());
    world.Choose({ "one" });
    const Result result = world.Apply();
    INFO(result.message);
    REQUIRE(result.Good());
    REQUIRE(Of(world.report, "one", 2) != nullptr);
    CHECK(Of(world.report, "one", 2)->kind == ChoiceResult::Kind::LeftOut);
    CHECK(Of(world.report, "one", 2)->why == "The other mod does this already");
    CHECK_FALSE(world.launcher->PlanMods(Game::Vanilla).needed);
}

TEST_CASE("a mod that fails is named, and the game stays")
{
    World world;
    REQUIRE(world.Add(MakeMod("good", kOne)).Good());
    REQUIRE(world.Apply().Good());
    const auto before = Snapshot(world.Modded());
    REQUIRE(world.Add(MakeMod("bad", "BEGIN ~Fine~ DESIGNATED 1\r\nBEGIN ~Breaks~ DESIGNATED 2 // fail it likes nothing\r\n", "Name = The bad one\r\n")).Good());
    world.Choose({ "good", "bad" });
    Result result = world.Apply();
    CHECK(result.code == Code::InstallFailed);
    CHECK(result.message.find("The bad one couldn't be installed") != std::string::npos);
    CHECK(result.message.find("it likes nothing") != std::string::npos);
    CHECK(world.report.failed == "bad");
    CHECK(world.report.words.find("rolling back") != std::string::npos);
    CHECK(Of(world.report, "bad", 1)->kind == ChoiceResult::Kind::Installed);
    CHECK(Of(world.report, "bad", 2)->kind == ChoiceResult::Kind::Failed);
    CHECK(Snapshot(world.Modded()) == before);
    CHECK_FALSE(stdfs::exists(world.root / "games" / "vanilla-mods.new"));
    CHECK(world.launcher->PlanMods(Game::Vanilla).needed);
    // WeiDU ends without a word.
    REQUIRE(world.Add(MakeMod("bad", "BEGIN ~Gone~ DESIGNATED 1 // vanish\r\n")).Good());
    world.Choose({ "good", "bad" });
    CHECK(world.Apply().code == Code::InstallFailed);
    // One that takes another one out.
    REQUIRE(world.Add(MakeMod("bad", "BEGIN ~Greedy~ DESIGNATED 1 // remove\r\n")).Good());
    world.Choose({ "good", "bad" });
    result = world.Apply();
    CHECK(result.code == Code::InstallFailed);
    CHECK(result.message.find("removed a part of another mod (good") != std::string::npos);
    CHECK(Snapshot(world.Modded()) == before);
    // Files that aren't as they were added.
    REQUIRE(world.Add(MakeMod("bad", kOne)).Good());
    world.Choose({ "good", "bad" });
    Write(world.root / "mods" / "bad" / "files" / "bad" / "data.txt", "other");
    CHECK(world.Apply().code == Code::Damaged);
    CHECK(Snapshot(world.Modded()) == before);
    // Without it all is well again.
    world.Choose({ "good" });
    CHECK_FALSE(world.launcher->PlanMods(Game::Vanilla).needed);
}

TEST_CASE("mods for iwd2.exe are named")
{
    World world;
    Files mod = MakeMod("hack", "BEGIN ~Patch~ DESIGNATED 1 // program\r\nBEGIN ~Hook~ DESIGNATED 2 // library\r\n");
    mod.files.push_back({ "hack/lib/patch.tpa", "COPY ~iwd2.exe~ ~.~" });
    REQUIRE(world.Add(mod).Good());
    CHECK(world.launcher->Mods().Find("hack")->changesProgram);
    world.Choose({ "hack" });
    REQUIRE(world.Apply().Good());
    REQUIRE(world.report.mods.size() == 1);
    CHECK(world.report.mods[0].changedProgram);
    CHECK(world.report.mods[0].libraries == Names { "hook.dll" });
}

TEST_CASE("an installer's questions")
{
    World world;
    Files mod = MakeMod("asks", "BEGIN ~Gold~ DESIGNATED 1 // ask twice\r\n");
    mod.files.push_back({ "asks/lib/ask.tpa", "ACTION_READLN gold" });
    REQUIRE(world.Add(mod).Good());
    // Nobody there to answer: it finds the end at once and fails.
    CHECK(world.Apply().code == Code::InstallFailed);
    std::vector<ModQuestion> asked;
    int waits = 0;
    world.ask = [&](const ModQuestion* question) -> std::optional<std::string> {
        if (question == nullptr || ++waits < 3)
            return std::nullopt;
        waits = 0;
        asked.push_back(*question);
        return asked.size() % 2 == 1 ? "50" : "60";
    };
    REQUIRE(world.Apply().Good());
    REQUIRE(asked.size() == 2);
    CHECK(asked[0].text == "How much gold?");
    CHECK(asked[1].text == "How much gold? Once more:");
    CHECK(asked[0].choiceName == "Gold");
    CHECK(world.launcher->Mods().Took("asks") < 0); // mostly the player's time
    CHECK(world.Order() == "asks 1 50;60;\n");
    CHECK_FALSE(world.launcher->PlanMods(Game::Vanilla).needed);
    // The next time it answers itself.
    REQUIRE(world.Add(MakeMod("other", kOne)).Good());
    world.Choose({ "other", "asks" });
    ModList list = world.launcher->Mods().List(false);
    list[1].answers = { { 1, { { "How much gold?", "50" }, { "Another question", "7" } } } };
    REQUIRE(world.launcher->Mods().SetList(false, list).Good());
    asked.clear();
    REQUIRE(world.Apply().Good());
    REQUIRE(asked.size() == 1); // only what wasn't the same question
    CHECK(asked[0].before == "7");
    CHECK(world.Order() == "other 0 \nasks 1 50;50;\n");
    // Stopped while it waits.
    world.Choose({ "asks" });
    list = world.launcher->Mods().List(false);
    list[0].answers.clear();
    REQUIRE(world.launcher->Mods().SetList(false, list).Good());
    Job job;
    ApplyRequest request;
    request.ask = [&](const ModQuestion*) -> std::optional<std::string> { job.Stop(); return std::nullopt; };
    CHECK(world.launcher->ApplyMods(request, job, world.report).code == Code::Stopped);
    CHECK(world.Order() == "other 0 \nasks 1 50;50;\n");
}

TEST_CASE("saves of the game with mods are its own")
{
    World world;
    Write(world.Base() / "mpsave" / "000-Mine" / "icewind2.gam", "from the clean game");
    REQUIRE(world.Add(MakeMod("one", "BEGIN ~Face~ DESIGNATED 0 // portrait\r\n")).Good());
    SECTION("brought along when asked")
    {
        REQUIRE(world.Apply(Game::Vanilla, {}, true).Good());
        CHECK(Read(world.Modded() / "mpsave" / "000-Mine" / "icewind2.gam") == "from the clean game");
    }
    SECTION("not brought along")
    {
        REQUIRE(world.Apply().Good());
        CHECK_FALSE(stdfs::exists(world.Modded() / "mpsave" / "000-Mine"));
    }
    CHECK(stdfs::exists(world.Modded() / "portraits" / "one.bmp"));
    // What the player does there stays through every change.
    Write(world.Modded() / "mpsave" / "001-Modded" / "icewind2.gam", "with mods");
    Write(world.Modded() / "Characters" / "new.chr", "mine");
    Write(world.Modded() / "portraits" / "me.bmp", "my face");
    stdfs::remove_all(world.Modded() / "mpsave" / "000-Mine");
    REQUIRE(world.Add(MakeMod("two", kOne)).Good());
    world.Choose({ "two" });
    REQUIRE(world.Apply(Game::Vanilla, {}, true).Good());
    CHECK(Read(world.Modded() / "mpsave" / "001-Modded" / "icewind2.gam") == "with mods");
    CHECK_FALSE(stdfs::exists(world.Modded() / "mpsave" / "000-Mine"));
    CHECK(Read(world.Modded() / "Characters" / "new.chr") == "mine");
    CHECK(Read(world.Modded() / "portraits" / "me.bmp") == "my face");
    CHECK_FALSE(stdfs::exists(world.Modded() / "portraits" / "one.bmp")); // the removed mod's
    CHECK_FALSE(stdfs::exists(world.Base() / "mpsave" / "001-Modded"));
    // Taking the whole of it away leaves them in the player's hands.
    Job job;
    stdfs::path saves;
    REQUIRE(world.launcher->RemoveModded(Game::Vanilla, job, saves).Good());
    CHECK(Read(saves / "Icewind Dale II with mods" / "mpsave" / "001-Modded" / "icewind2.gam") == "with mods");
    CHECK_FALSE(stdfs::exists(world.Modded()));
    CHECK(world.launcher->State(Game::VanillaMods) == CopyState::None);
    CHECK(world.launcher->ToPlay() == Game::Vanilla);
    CHECK(world.launcher->PlanMods(Game::Vanilla).first);
}

TEST_CASE("a stop at any point leaves the game with mods as it was")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Apply().Good());
    Write(world.Modded() / "mpsave" / "001-Modded" / "icewind2.gam", "with mods");
    const auto before = Snapshot(world.Modded());
    REQUIRE(world.Add(MakeMod("two", "BEGIN ~Slow~ DESIGNATED 0 // slow\r\n")).Good());
    world.Choose({ "two", "one" });
    for (const char* phase : { "Making room", "Looking at the game", "Copying the game", "Unpacking WeiDU", "Bringing two", "Installing two", "Installing one", "Finishing", "Bringing your saves" }) {
        INFO(phase);
        CHECK(world.Apply(Game::Vanilla, phase).code == Code::Stopped);
        CHECK(Snapshot(world.Modded()) == before);
        CHECK(world.Listed() == Names { "two", "one" });
        world.Open();
        CHECK(world.launcher->Ready(Game::VanillaMods));
        CHECK(world.launcher->PlanMods(Game::Vanilla).needed);
        CHECK_FALSE(stdfs::exists(world.root / "games" / "vanilla-mods.new"));
    }
    REQUIRE(world.Apply().Good());
    CHECK(world.Order() == "two 0 \none 0 \n");
    CHECK(Read(world.Modded() / "mpsave" / "001-Modded" / "icewind2.gam") == "with mods");
}

TEST_CASE("a full disk leaves the game with mods as it was")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Apply().Good());
    const auto before = Snapshot(world.Modded());
    REQUIRE(world.Add(MakeMod("two", "BEGIN ~Breaks~ DESIGNATED 0 // fail no space left on device\r\n")).Good());
    world.system.room = 1000;
    CHECK(world.Apply().code == Code::NoSpace);
    // It fills up on the way.
    struct Filling : FakeSystem {
        int asked = 0;
        uint64_t FreeSpace(const stdfs::path&) override { return ++asked < 2 ? 100ull * 1000 * 1000 * 1000 : 1000; }
    } filling;
    world.launcher.reset();
    Launcher launcher(world.root, filling);
    REQUIRE(launcher.Open().Good());
    launcher.SetSources(world.sources);
    Job job;
    const Result result = launcher.ApplyMods(ApplyRequest(), job, world.report);
    CHECK(result.code == Code::NoSpace);
    CHECK(Snapshot(world.Modded()) == before);
    CHECK_FALSE(stdfs::exists(world.root / "games" / "vanilla-mods.new"));
}

TEST_CASE("a power cut at any point leaves a game with mods that works")
{
    World world;
    const stdfs::path games = world.root / "games";
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Apply().Good());
    const std::string stateBefore = Read(world.root / "state.json");
    const stdfs::path kept = world.temp.Path() / "kept";
    stdfs::copy(world.Modded(), kept, stdfs::copy_options::recursive);
    const std::string listBefore = Read(games / "vanilla-mods.files");
    REQUIRE(world.Add(MakeMod("two", kOne)).Good());
    REQUIRE(world.Apply().Good());
    const std::string stateAfter = Read(world.root / "state.json");
    const std::string listAfter = Read(games / "vanilla-mods.files");
    // What is written just before the folders change places.
    Json next = *Json::Parse(stateBefore);
    Json list = next["games"];
    list.Set("vanilla-mods.new", (*Json::Parse(stateAfter))["games"]["vanilla-mods"]);
    next.Set("games", list);
    world.launcher.reset();
    SECTION("in the middle of the work")
    {
        stdfs::rename(world.Modded(), games / "vanilla-mods.new");
        stdfs::copy(kept, world.Modded(), stdfs::copy_options::recursive);
        Write(games / "vanilla-mods.new.files", "half a li");
        Write(games / "vanilla-mods.files", listBefore);
        Write(world.root / "state.json", stateBefore);
        world.Open();
        CHECK(world.Order() == "one 0 \n");
        CHECK(world.launcher->PlanMods(Game::Vanilla).needed);
        CHECK_FALSE(stdfs::exists(games / "vanilla-mods.new"));
        CHECK_FALSE(stdfs::exists(games / "vanilla-mods.new.files"));
        REQUIRE(world.Apply().Good());
    }
    SECTION("before the first folder moved")
    {
        stdfs::rename(world.Modded(), games / "vanilla-mods.new");
        stdfs::copy(kept, world.Modded(), stdfs::copy_options::recursive);
        Write(games / "vanilla-mods.new.files", listAfter);
        Write(games / "vanilla-mods.files", listBefore);
        Write(world.root / "state.json", next.Write());
        world.Open();
    }
    SECTION("between the two folders")
    {
        stdfs::rename(world.Modded(), games / "vanilla-mods.new");
        stdfs::copy(kept, games / "vanilla-mods.old", stdfs::copy_options::recursive);
        Write(games / "vanilla-mods.new.files", listAfter);
        Write(games / "vanilla-mods.files", listBefore);
        Write(world.root / "state.json", next.Write());
        world.Open();
    }
    SECTION("before it was noted")
    {
        stdfs::copy(kept, games / "vanilla-mods.old", stdfs::copy_options::recursive);
        Write(world.root / "state.json", next.Write());
        world.Open();
    }
    CHECK(world.launcher->Ready(Game::VanillaMods));
    CHECK(world.Order() == "one 0 \ntwo 0 \n");
    CHECK_FALSE(world.launcher->PlanMods(Game::Vanilla).needed);
    CHECK_FALSE(stdfs::exists(games / "vanilla-mods.old"));
    CHECK_FALSE(stdfs::exists(games / "vanilla-mods.new"));
    Job job;
    RepairReport report;
    CHECK(world.launcher->Repair(job, report, Game::VanillaMods).Good());
    CHECK(report.repaired.empty());
}

TEST_CASE("an interruption while a mod is replaced")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    world.launcher.reset();
    const stdfs::path mods = world.root / "mods";
    SECTION("the new one was half there")
    {
        Write(mods / "one.new" / "files" / "one" / "x", "half");
    }
    SECTION("the old one had lost its name")
    {
        stdfs::rename(mods / "one", mods / "one.old");
        Write(mods / "one.new" / "files" / "one" / "x", "half");
    }
    SECTION("the old one wasn't gone yet")
    {
        stdfs::copy(mods / "one", mods / "one.old", stdfs::copy_options::recursive);
    }
    world.Open();
    CHECK(world.launcher->Mods().Find("one") != nullptr);
    CHECK(world.Listed() == Names { "one" });
    CHECK(ListNames(mods) == Names { "one" });
    CHECK(world.Apply().Good());
}

TEST_CASE("Repair of a game with mods")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Apply().Good());
    // What came from the clean game comes from there again.
    Write(world.Modded() / "dialog.tlk", "damaged");
    Job job;
    RepairReport report;
    REQUIRE(world.launcher->Repair(job, report, Game::VanillaMods).Good());
    CHECK(report.repaired == Names { "dialog.tlk" });
    // What a mod made needs the mods again.
    Write(world.Modded() / "override" / "one-0.2da", "damaged");
    const Result result = world.launcher->Repair(job, report, Game::VanillaMods);
    CHECK(result.code == Code::Damaged);
    CHECK(result.message.find("Apply your mods again") != std::string::npos);
    CHECK(world.launcher->PlanMods(Game::Vanilla).damaged);
    REQUIRE(world.Apply().Good());
    CHECK(Read(world.Modded() / "override" / "one-0.2da") == "data");
    CHECK_FALSE(world.launcher->PlanMods(Game::Vanilla).needed);
    // A damaged clean game is no ground to build on.
    REQUIRE(world.Add(MakeMod("two", kOne)).Good());
    world.Choose({ "two" });
    Write(world.Base() / "dialog.tlk", "damaged");
    const Result refused = world.Apply();
    CHECK(refused.code == Code::Damaged);
    CHECK(refused.message.find("Repair it") != std::string::npos);
    CHECK(world.Order() == "one 0 \n");
}

TEST_CASE("an address on GitHub is read as a browser writes it")
{
    const auto read = [](const std::string& text) {
        const std::optional<GitHubPlace> place = ReadGitHub(text);
        return place ? place->owner + " " + place->name + " " + place->release : std::string("none");
    };
    CHECK(read("https://github.com/Someone/a.mod-2") == "Someone a.mod-2 ");
    CHECK(read("  github.com/Someone/mod/\r\n") == "Someone mod ");
    CHECK(read("http://www.GitHub.com/Someone/mod.git") == "Someone mod ");
    CHECK(read("https://github.com/Someone/mod/tree/main/lang?tab=readme#top") == "Someone mod ");
    CHECK(read("https://github.com/Someone/mod/releases/tag/v1.2") == "Someone mod v1.2");
    CHECK(read("https://github.com/Someone/mod/releases/download/v1.2/lin-mod.zip") == "Someone mod v1.2");
    CHECK(read("https://github.com/Someone/mod/releases/latest") == "Someone mod ");
    CHECK(read("https://github.com/Someone") == "none");
    CHECK(read("https://github.com/Some one/mod") == "none");
    CHECK(read("https://github.com/../mod") == "none");
    CHECK(read("https://github.com/Someone/..") == "none");
    CHECK(read("https://example.org/github.com/Someone/mod") == "none");
    CHECK(read("https://github.com.example.org/Someone/mod") == "none");
    CHECK(read("C:\\Mods\\mod.zip") == "none");
}

TEST_CASE("a mod comes from its page on GitHub")
{
    World world;
    const std::string api = "/repos/Someone/ravens";
    const std::string zip = MakeZip(MakeMod("ravens", "BEGIN ~Ravens~\r\n").files);
    const auto asset = [&](const std::string& name, const std::string& data, bool digest) {
        world.server.Serve("/files/" + name, { data });
        return "{\"name\":\"" + name + "\",\"size\":" + std::to_string(data.size()) + ",\"browser_download_url\":\"" + world.server.Url("/files/" + name) + "\"" + (digest ? ",\"digest\":\"sha256:" + Sha256Of(data) + "\"" : std::string()) + "}";
    };
    const auto release = [&](const std::string& assets) { world.server.Serve(api + "/releases/latest", { "{\"tag_name\":\"v2 b\",\"assets\":[" + assets + "]}" }); };
    Job job;
    std::vector<std::string> added;
    const auto asked = [&](const std::string& path) {
        const std::vector<std::string> all = world.server.Asked();
        return std::find(all.begin(), all.end(), path) != all.end();
    };
    const auto get = [&](const std::string& address = "https://github.com/Someone/ravens") { return world.launcher->AddModFrom(address, job, added); };

    SECTION("the archive for every system comes first")
    {
        release(asset("ravens.exe", "MZ", true) + "," + asset("lin-ravens.zip", "x", true) + "," + asset("win-ravens.zip", "x", true) + "," + asset("mac-ravens.zip", "x", true) + "," + asset("ravens.iemod", zip, true));
        REQUIRE(get().message == "");
        CHECK(added == std::vector<std::string> { "ravens" });
        const Mod* const mod = world.launcher->Mods().Find("ravens");
        REQUIRE(mod != nullptr);
        CHECK(mod->from == "https://github.com/Someone/ravens");
        CHECK(mod->address == "https://github.com/Someone/ravens");
        CHECK(mod->release == "v2 b");
        CHECK(asked("/files/ravens.iemod"));
        CHECK(!asked("/files/lin-ravens.zip"));
        // Nothing about the player is said.
        const std::string head = LowerAscii(world.server.LastHead());
        CHECK(head.find("authorization") == std::string::npos);
        CHECK(head.find("cookie") == std::string::npos);
        CHECK(head.find("referer") == std::string::npos);
        CHECK(!stdfs::exists(world.root / "downloads" / "mods" / "Someone-ravens.iemod"));
    }
    SECTION("else the one for this system, also without a checksum")
    {
#ifdef _WIN32
        const std::string own = "ravens-windows.zip";
#elif defined(__APPLE__)
        const std::string own = "osx-ravens.zip";
#else
        const std::string own = "lin-ravens.zip";
#endif
        release(asset("ravens-extra.zip", std::string(5000, 'x'), false) + "," + asset(own, zip, false));
        CHECK(get().message == "");
        CHECK(asked("/files/" + own));
        CHECK(!asked("/files/ravens-extra.zip"));
    }
    SECTION("else its files as they lie there")
    {
        release(asset("ravens.exe", "MZ", true));
        Files source = MakeMod("ravens", "BEGIN ~Ravens~\r\n");
        for (auto& file : source.files)
            file.name.insert(0, "Someone-ravens-1a2b3c4/");
        world.server.Serve(api + "/zipball/v2%20b", { MakeZip(source.files), 200, true, false });
        CHECK(get().message == "");
        CHECK(world.launcher->Mods().Find("ravens") != nullptr);
    }
    SECTION("a page without releases")
    {
        world.server.Serve(api + "/releases?per_page=1", { "[]" });
        world.server.Serve(api + "/commits?per_page=1", { "[{\"sha\":\"1a2b3c4d5e6f\",\"commit\":{\"committer\":{\"date\":\"2026-03-04T10:00:00Z\"}}}]" });
        world.server.Serve(api + "/zipball/1a2b3c4d5e6f", { zip });
        CHECK(get().message == "");
        REQUIRE(world.launcher->Mods().Find("ravens") != nullptr);
        CHECK(world.launcher->Mods().Find("ravens")->release == "2026-03-04 1a2b3c4");
    }
    SECTION("only an early release")
    {
        world.server.Serve(api + "/releases?per_page=1", { "[{\"tag_name\":\"beta\",\"assets\":[" + asset("ravens.zip", zip, true) + "]}]" });
        CHECK(get().message == "");
        CHECK(world.launcher->Mods().Find("ravens")->release == "beta");
    }
    SECTION("a file from somewhere else is never fetched")
    {
        release("{\"name\":\"ravens.zip\",\"size\":10,\"browser_download_url\":\"http://127.0.0.2:1/ravens.zip\"}");
        CHECK(get().code == Code::NoNetwork);
        CHECK(world.server.Asked().back() == api + "/zipball/v2%20b");
    }
    SECTION("what can go wrong is said")
    {
        CHECK(get().message.find("There is no page github.com/Someone/ravens") == 0);
        world.server.Serve(api + "/releases/latest", { "", 403 });
        CHECK(get().message.find("asked too often") != std::string::npos);
        world.server.Serve(api + "/releases/latest", { "<html>" });
        CHECK(get().message.find("can't be read") != std::string::npos);
        CHECK(get("https://example.org/ravens").code == Code::Refused);
        release(asset("ravens.zip", "not an archive", true));
        CHECK(get().code == Code::Refused);
        CHECK(world.launcher->Mods().All().empty());
    }
}

TEST_CASE("only what can be compared is a newer version")
{
    const auto newer = [](const std::string& version, const std::string& had, const std::string& release) {
        Mod mod;
        mod.version = version;
        mod.release = had;
        return IsNewer(mod, release);
    };
    CHECK(newer("v18", "", "v19") == true);
    CHECK(newer("1.9", "", "v1.10") == true);
    CHECK(newer("1.2", "", "Version 1.2.1") == true);
    CHECK(newer("v18", "", "18") == false);
    CHECK(newer("2.0", "", "v2") == false);
    CHECK(newer("v19", "", "v18") == false);
    CHECK(newer("beta", "", "v1").has_value() == false);
    CHECK(newer("v1", "", "first").has_value() == false);
    CHECK(newer("v5", "", "2026-03-04 1a2b3c4").has_value() == false);
    CHECK(newer("v5", "", "").has_value() == false);
    CHECK(newer("v5", "2026-03-04 1a2b3c4", "2026-04-04 9a2b3c4") == true);
    CHECK(newer("whatever", "a", "b") == true);
    CHECK(newer("1.0", "v2", "v2") == false);
}

TEST_CASE("a list of mods goes from one player to another")
{
    const std::string choices = "BEGIN ~One~ DESIGNATED 0\r\nBEGIN ~Two~ DESIGNATED 1\r\nBEGIN ~Three~ DESIGNATED 2\r\n";
    const std::string zip = MakeZip(MakeMod("ravens", choices).files);
    const auto publish = [&](World& world, const std::string& tag) {
        world.server.Serve("/files/ravens.zip", { zip });
        const std::string release = "{\"tag_name\":\"" + tag + "\",\"assets\":[{\"name\":\"ravens.zip\",\"size\":" + std::to_string(zip.size()) + ",\"browser_download_url\":\"" + world.server.Url("/files/ravens.zip") + "\"}]}";
        world.server.Serve("/repos/Someone/ravens/releases/latest", { release });
        world.server.Serve("/repos/Someone/ravens/releases/tags/" + tag, { release });
    };
    std::string text;
    {
        World first;
        publish(first, "v1");
        Job job;
        std::vector<std::string> added;
        REQUIRE(first.launcher->AddModFrom("github.com/Someone/ravens", job, added).message == "");
        REQUIRE(first.Add(MakeMod("lamps", choices, "Name = Lamps\r\nHomepage = https://example.org/lamps\r\n")).Good());
        ModList list { { "ravens", true, { 2, 0 }, { { 2, { { "Name?", "Hearth" } } } } }, { "lamps", false, { 1 }, {} } };
        REQUIRE(first.launcher->Mods().SetList(false, list).Good());
        text = WriteShared(first.launcher->Mods(), false);
        // Nothing of this computer is in it.
        CHECK(text.find(ToUtf8(first.temp.Path())) == std::string::npos);

        NewerReport newer;
        REQUIRE(first.launcher->LookForNewerMods(job, newer).Good());
        CHECK(newer.asked == 1);
        CHECK(newer.newer.empty());
        CHECK(newer.unknown == std::vector<std::string> { "Lamps" });
        publish(first, "v2");
        REQUIRE(first.launcher->LookForNewerMods(job, newer).Good());
        REQUIRE(newer.newer.size() == 1);
        CHECK(newer.newer[0].release == "v2");
        CHECK(newer.newer[0].address == "https://github.com/Someone/ravens");
        // A page that is gone doesn't hide what the others say.
        REQUIRE(first.Add(MakeMod("gone", choices, "Name = Gone\r\nDownload = https://github.com/Someone/gone\r\n")).Good());
        REQUIRE(first.launcher->LookForNewerMods(job, newer).Good());
        CHECK(newer.newer.size() == 1);
        REQUIRE(newer.unsure.size() == 1);
        CHECK(newer.unsure[0].name == "Gone");
    }
    SharedList shared;
    REQUIRE(ReadShared(text, shared));
    CHECK(!shared.enhanced);
    REQUIRE(shared.mods.size() == 2);
    CHECK(shared.mods[1].name == "Lamps");
    CHECK(shared.mods[1].address == "https://example.org/lamps");

    World second;
    publish(second, "v1");
    Job job;
    SharedReport report;
    REQUIRE(second.launcher->LoadModList(shared, job, report).message == "");
    REQUIRE(report.missing.size() == 1);
    CHECK(report.missing[0].listed.id == "lamps");
    REQUIRE(second.launcher->Mods().List(false).size() == 1);
    CHECK(second.launcher->Mods().List(false)[0].choices == std::vector<int> { 0, 2 });
    CHECK(second.launcher->Mods().List(false)[0].answers.at(2)[0].answer == "Hearth");
    CHECK(second.launcher->Mods().Find("ravens")->release == "v1");

    // Found by hand and loaded once more it is whole.
    REQUIRE(second.Add(MakeMod("lamps", choices)).Good());
    REQUIRE(second.launcher->LoadModList(shared, job, report).message == "");
    CHECK(report.missing.empty());
    REQUIRE(second.launcher->Mods().List(false).size() == 2);
    CHECK(second.launcher->Mods().List(false)[1].choices == std::vector<int> { 1 });
    CHECK(!second.launcher->Mods().List(false)[1].on);

    // When nothing of it can be had, the player's own list stays.
    World third;
    REQUIRE(third.Add(MakeMod("own", kOne)).Good());
    CHECK_FALSE(third.launcher->LoadModList(shared, job, report).Good());
    CHECK(report.missing.size() == 2);
    REQUIRE(third.launcher->Mods().List(false).size() == 1);
    CHECK(third.launcher->Mods().List(false)[0].id == "own");
}

TEST_CASE("a file that isn't a list is no list")
{
    SharedList list;
    CHECK(!ReadShared("", list));
    CHECK(!ReadShared("a readme", list));
    CHECK(!ReadShared("{\"mods\":[]}", list));
    CHECK(!ReadShared("[1,2]", list));
    CHECK(ReadShared("{\"iwd2r_mods\":1,\"mods\":[{\"id\":\"\"},{\"id\":\"a\",\"address\":\"file:///etc/passwd\",\"name\":\"A\\nB\"},7]}", list));
    REQUIRE(list.mods.size() == 1);
    CHECK(list.mods[0].address.empty());
    CHECK(list.mods[0].name.find('\n') == std::string::npos);
}

TEST_CASE("the game can't change while it runs")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Apply().Good());
    for (const char* name : { "vanilla.lock", "vanilla-mods.lock" }) {
        FileLock running;
        REQUIRE(running.Take(world.root / "games" / name) == FileLock::Answer::Taken);
        CHECK(world.Apply().code == Code::GameRunning);
    }
}

TEST_CASE("mods on the Enhanced Edition")
{
    World world(true);
    Job job;
    const auto apply = [&] { return world.Apply(Game::Iwd2ee); };
    const stdfs::path modded = world.root / "games" / "iwd2ee-mods";
    REQUIRE(world.Add(MakeMod("one", kOne), true).Good());
    CHECK(world.Listed(false).empty());
    const Result result = apply();
    INFO(result.message);
    INFO(world.report.words);
    REQUIRE(result.Good());
    CHECK(world.launcher->Mods().Took(":patch") >= 0);
    CHECK(world.launcher->PlanMods(Game::Iwd2ee).seconds >= world.launcher->Mods().Took(":patch"));
    // The patch for mods comes last, also with one more mod.
    CHECK(Read(modded / "override" / "order.2da") == "one 0 \niwd2ee_mod_compatibility_patch 0 \n");
    CHECK(world.report.mods.size() == 1);
    REQUIRE(world.Add(MakeMod("two", kOne), true).Good());
    REQUIRE(apply().Good());
    CHECK(Read(modded / "override" / "order.2da") == "one 0 \ntwo 0 \niwd2ee_mod_compatibility_patch 0 \n");
    CHECK(world.launcher->ToPlay() == Game::Iwd2eeMods);
    CHECK(world.launcher->Play(job, Game::Iwd2eeMods).Good());
    CHECK_FALSE(world.launcher->PlanMods(Game::Iwd2ee).needed);
    // A new Enhanced Edition makes it old.
    InstallRequest request;
    request.game = Game::Iwd2ee;
    request.source = ToUtf8(world.game);
    request.again = true;
    request.allowMods = true;
    request.parts = { 0, 1 };
    REQUIRE(world.launcher->Install(request, job).Good());
    CHECK(world.launcher->PlanMods(Game::Iwd2ee).baseIsNew);
    world.Open();
    CHECK(world.launcher->PlanMods(Game::Iwd2ee).baseIsNew);
    REQUIRE(apply().Good());
    CHECK_FALSE(world.launcher->PlanMods(Game::Iwd2ee).needed);
    CHECK(Read(modded / "WeiDU.log").find("#0 #2 ") == std::string::npos);
}

TEST_CASE("Uninstall takes the mods along")
{
    World world;
    REQUIRE(world.Add(MakeMod("one", kOne)).Good());
    REQUIRE(world.Apply().Good());
    Write(world.Modded() / "mpsave" / "001-Modded" / "icewind2.gam", "with mods");
    Write(world.root / "mods" / "The player's own" / "x.txt", "mine");
    Job job;
    UninstallReport report;
    REQUIRE(world.launcher->Uninstall(true, job, report).Good());
    CHECK(Read(world.root / "Saved games" / "Icewind Dale II with mods" / "mpsave" / "001-Modded" / "icewind2.gam") == "with mods");
    CHECK(Read(world.root / "mods" / "The player's own" / "x.txt") == "mine");
    CHECK(ListNames(world.root) == Names { "Saved games", "mods" });
    CHECK(ListNames(world.root / "mods").size() == 1);
}

TEST_CASE("the unattended run handles mods")
{
    World world;
    world.launcher.reset();
    Write(world.temp.Path() / "one.zip", MakeZip(MakeMod("one", "BEGIN ~First~ DESIGNATED 1\r\nBEGIN ~Second~ DESIGNATED 2 // skip No\r\n").files));
    const auto run = [&](const std::string& steps) {
        const auto quoted = [](const stdfs::path& path) { return Json(ToUtf8(path)).Write(); };
        const std::string test = "\"test\": {\"weidu\": {\"url\": \"" + world.sources.weidu.url + "\", \"size\": " + std::to_string(world.sources.weidu.size) + ", \"sha256\": \"" + world.sources.weidu.sha256 + "\", \"program\": \"" + world.sources.weiduProgram + "\"}}";
        Write(world.temp.Path() / "answers.json", "{\"folder\": " + quoted(world.root) + ", \"program\": " + quoted(world.program) + ", \"mods_add\": [" + quoted(world.temp.Path() / "one.zip") + "], " + test + ", " + steps + "}");
        const std::string command = std::string("\"") + LAUNCHER_PROGRAM + "\" --unattended \"" + *ToGamePath(world.temp.Path() / "answers.json") + "\" > \"" + *ToGamePath(world.temp.Path() / "out.txt") + "\"";
#ifdef _WIN32
        const int status = std::system(("\"" + command + "\"").c_str());
#else
        const int status = std::system(command.c_str());
#endif
        return std::make_pair(status == 0, Read(world.temp.Path() / "out.txt"));
    };
    auto result = run("\"do\": [\"mods-add\", \"mods-set\", \"mods-apply\", \"mods-list\", \"play\"], \"play\": \"vanilla-mods\", \"mods\": [{\"id\": \"one\", \"choices\": [1, 2]}]");
    INFO(result.second);
    CHECK(result.first);
    CHECK(result.second.find("result: one 1 installed") != std::string::npos);
    CHECK(result.second.find("result: one 2 left out: No") != std::string::npos);
    CHECK(result.second.find("apply: nothing to do") != std::string::npos);
    CHECK(world.Order() == "one 1 \n");
    result = run("\"do\": [\"mods-remove\", \"mods-take-away\"], \"mods_remove\": [\"one\"]");
    INFO(result.second);
    CHECK(result.first);
    CHECK(stdfs::exists(world.Base()));
    CHECK_FALSE(stdfs::exists(world.Modded()));
}
