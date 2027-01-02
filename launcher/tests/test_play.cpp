#include "launcher/core/launcher.h"
#include "launcher/core/process.h"
#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

#include <chrono>
#include <thread>

using namespace launcher;
using namespace launcher_tests;

namespace {

void SetEnd(const char* value)
{
#ifdef _WIN32
    _putenv_s("FAKE_END", value);
#else
    if (*value == '\0')
        ::unsetenv("FAKE_END");
    else
        ::setenv("FAKE_END", value, 1);
#endif
}

struct Installed {
    TempFolder temp;
    FakeSystem system;
    stdfs::path root = temp.Path() / "iwd2r";
    Launcher launcher { root, system };
    Job job;

    Installed()
    {
        SetEnd("");
        MakeGame(temp.Path() / "game");
        REQUIRE(launcher.Open().Good());
        launcher.SetBundledProgram(FromUtf8(FAKE_PROGRAM));
        InstallRequest request;
        request.source = ToUtf8(temp.Path() / "game");
        request.allowMods = true;
        REQUIRE(launcher.Install(request, job).Good());
    }
    ~Installed() { SetEnd(""); }
};

}

TEST_CASE("play starts the program on the copy")
{
    Installed world;
    REQUIRE(world.launcher.PlayedVersion());
    CHECK(world.launcher.PlayedVersion()->version == OwnVersion());
    REQUIRE(world.launcher.Play(world.job).Good());
    const LastRun& run = world.launcher.Last();
    CHECK(run.exitCode == 0);
    CHECK_FALSE(run.crashed);
    CHECK(FromGamePath(Trim(Read(FromUtf8(run.log)).substr(6))) == world.root / "games" / "vanilla");
}

TEST_CASE("the achievements the game writes are read")
{
    Installed world;
    CHECK(world.launcher.Achievements().earned.empty());
    REQUIRE(world.launcher.Play(world.job).Good());
    CHECK(stdfs::exists(world.root / "achievements.txt"));
    CHECK(world.launcher.Achievements().Has(platform::achievements::Id::Ghost));
    Write(world.root / "achievements.txt", "\xFF\xFE not ours");
    CHECK(world.launcher.Achievements().earned.empty());
}

TEST_CASE("an ini that leads to the original is put right before the start")
{
    Installed world;
    const stdfs::path path = world.launcher.GameFolder() / "icewind2.ini";
    IniFile ini;
    REQUIRE(ini.Load(path));
    ini.Set("Alias", "HD0:", "C:\\Games\\Icewind Dale II\\");
    REQUIRE(ini.Save(path));
    REQUIRE(world.launcher.Play(world.job).Good());
    REQUIRE(ini.Load(path));
    CHECK(ini.Get("Alias", "HD0:") == std::string("..\\vanilla\\"));
}

TEST_CASE("an error at the start is told in the game's own words")
{
    Installed world;
    SetEnd("error");
    const Result result = world.launcher.Play(world.job);
    CHECK(result.code == Code::GameFailed);
    CHECK(result.message.find("the screen size is too small") != std::string::npos);
    CHECK(world.launcher.Last().exitCode == 4);
    CHECK_FALSE(world.launcher.Last().crashed);
}

TEST_CASE("a quiet end because of a missing file isn't taken for a good one")
{
    Installed world;
    SetEnd("missing");
    CHECK(world.launcher.Play(world.job).code == Code::GameFailed);
}

TEST_CASE("a crash is seen, remembered and can be saved as a report")
{
    Installed world;
    SetEnd("crash");
    CHECK(world.launcher.Play(world.job).code == Code::GameFailed);
    CHECK(world.launcher.Last().crashed);
    CHECK_FALSE(world.launcher.Last().how.empty());
    std::string path;
    REQUIRE(world.launcher.SaveReport(path).Good());
    const std::string text = Read(FromUtf8(path));
    CHECK(text.find("crash: made up") != std::string::npos);
    CHECK(text.find("Presenter=gpu") != std::string::npos);
    CHECK(text.find("Last Protocol Used") == std::string::npos);
    CHECK(world.launcher.Last().seen);
}

TEST_CASE("one game at a time, also after the launcher is gone")
{
    Installed world;
    SetEnd("wait");
    std::thread game([&] {
        Job own;
        world.launcher.Play(own);
    });
    // Until the program runs.
    const stdfs::path lock = world.root / "games" / "vanilla.lock";
    FileLock other;
    for (int i = 0; i < 100 && ListNames(world.root / "logs").empty(); ++i)
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
    CHECK(other.Take(lock) == FileLock::Answer::Held);
    game.join();
    CHECK(other.Take(lock) == FileLock::Answer::Taken);
    // While someone has it, nothing in the copy changes.
    CHECK(world.launcher.Play(world.job).code == Code::GameRunning);
    CHECK(world.launcher.SaveSettings(Settings()).code == Code::GameRunning);
    RepairReport report;
    CHECK(world.launcher.Repair(world.job, report).code == Code::GameRunning);
}

TEST_CASE("a program that can't start says so")
{
    const TempFolder temp;
    ProcessRequest request;
    request.program = temp.Path() / "missing";
    request.folder = temp.Path();
    request.log = temp.Path() / "log";
    const ProcessEnd end = RunProcess(request);
    CHECK_FALSE(end.started);
    CHECK_FALSE(end.error.empty());
}

TEST_CASE("the unattended run")
{
    const TempFolder temp;
    const stdfs::path game = temp.Path() / "game";
    MakeGame(game);
    const auto before = Snapshot(game);
    const std::string root = ToUtf8Generic(temp.Path() / "iwd2r");
    const auto run = [&](const std::string& answers) {
        Write(temp.Path() / "answers.json", answers);
        // Through the shell: this is how a script calls it.
        const std::string command = std::string("\"") + LAUNCHER_PROGRAM + "\" --unattended \"" + *ToGamePath(temp.Path() / "answers.json") + "\" > \"" + *ToGamePath(temp.Path() / "out.txt") + "\"";
#ifdef _WIN32
        const int status = std::system(("\"" + command + "\"").c_str());
#else
        const int status = std::system(command.c_str());
#endif
        return std::make_pair(status == 0, Read(temp.Path() / "out.txt"));
    };
    const std::string common = "\"folder\": \"" + root + "\", \"game\": \"" + ToUtf8Generic(game) + "\", \"program\": \"" + ToUtf8Generic(FromUtf8(FAKE_PROGRAM)) + "\"";

    auto result = run("{ \"do\": [\"install\"], " + common + " }");
    CHECK_FALSE(result.first);
    CHECK(result.second.find("result: modded") != std::string::npos);
    result = run("{ \"do\": [\"install\"], \"allow_mods\": true, \"test\": { \"free_space\": 1000 }, " + common + " }");
    CHECK(result.second.find("result: no-space") != std::string::npos);
    result = run("{ \"do\": [\"install\"], \"allow_mods\": true, \"test\": { \"stop_after_bytes\": 1000 }, " + common + " }");
    CHECK(result.second.find("result: stopped") != std::string::npos);
    result = run("{ \"do\": [\"install\", \"repair\", \"play\"], \"allow_mods\": true, \"settings\": { \"ui_size\": 2 }, \"screen\": \"2560x1440\", " + common + " }");
    CHECK(result.first);
    CHECK(result.second.find("result: ok") != std::string::npos);
    CHECK(result.second.find("exit: 0") != std::string::npos);
    result = run("{ \"do\": [\"dance\"], " + common + " }");
    CHECK(result.second.find("result: bad-answers") != std::string::npos);
    result = run("{ \"do\": ");
    CHECK(result.second.find("result: bad-answers") != std::string::npos);
    CHECK(Snapshot(game) == before);
}

TEST_CASE("the game program lies in a folder beside the launcher, or beside it")
{
    TempFolder temp;
    CHECK(BundledProgram(temp.Path()).empty());
    Write(temp.Path() / kProgramName, "a build");
    CHECK(BundledProgram(temp.Path()) == temp.Path() / kProgramName);
    Write(temp.Path() / "program" / kProgramName, "unpacked");
    CHECK(BundledProgram(temp.Path()) == temp.Path() / "program" / kProgramName);
    // A Mac app.
    const stdfs::path contents = temp.Path() / "iwd2r.app" / "Contents";
    CHECK(BundledProgram(contents / "MacOS").empty());
    Write(contents / "Resources" / "program" / kProgramName, "program");
    CHECK(BundledProgram(contents / "MacOS") == contents / "Resources" / "program" / kProgramName);
}

TEST_CASE("the launcher's folder lies beside it, or where it was before")
{
    // The tests' folders are temporary ones, which never count as a place to
    // stay, so this one lies beside the tests.
    const stdfs::path base = OwnProgram().parent_path() / "choose root";
    stdfs::remove_all(base);
    const stdfs::path own = base / "unpacked";
    const stdfs::path usual = base / "usual";
    stdfs::create_directories(own);
    CHECK(ChooseRoot(own, usual) == own / "iwd2r data");
    CHECK(ListNames(own).empty());
    SECTION("used before")
    {
        Write(own / "iwd2r data" / "state.json", "{}");
        Write(usual / "state.json", "{}");
        CHECK(ChooseRoot(own, usual) == own / "iwd2r data");
    }
    SECTION("an earlier installation in the usual place")
    {
        Write(usual / "state.json", "{}");
        CHECK(ChooseRoot(own, usual) == usual);
    }
    SECTION("another launcher's folder")
    {
        stdfs::create_directories(base / "other" / "iwd2r data");
        Write(usual / "location.json", Json::Object().Set("folder", ToUtf8(base / "other" / "iwd2r data")).Write());
        CHECK(ChooseRoot(own, usual) == base / "other" / "iwd2r data");
        stdfs::remove_all(base / "other");
        CHECK(ChooseRoot(own, usual) == own / "iwd2r data");
    }
    SECTION("inside a game")
    {
        Write(base / "CHITIN.KEY", "key");
        CHECK(ChooseRoot(own, usual) == usual);
    }
    SECTION("a temporary folder")
    {
        TempFolder temp;
        CHECK(ChooseRoot(temp.Path(), usual) == usual);
    }
#ifndef _WIN32
    SECTION("no right to write")
    {
        stdfs::permissions(own, stdfs::perms::owner_read | stdfs::perms::owner_exec);
        CHECK(ChooseRoot(own, usual) == usual);
        stdfs::permissions(own, stdfs::perms::owner_all);
    }
#endif
    stdfs::remove_all(base);
}
