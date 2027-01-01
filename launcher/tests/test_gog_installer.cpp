#include "launcher/core/launcher.h"
#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

// Windows runs GOG's installer itself.
#ifndef _WIN32

using namespace launcher;
using namespace launcher_tests;

namespace {

struct World {
    TempFolder temp;
    FakeSystem system;
    stdfs::path root = temp.Path() / "iwd2r";
    stdfs::path installer = temp.Path() / "Downloads" / "setup_icewind_dale_2_2.01_(77030).exe";
    stdfs::path holds = temp.Path() / "Downloads" / "setup_icewind_dale_2_2.01_(77030).exe.holds";
    Launcher launcher { root, system };
    Job job;

    World()
    {
        const stdfs::path program = temp.Path() / "app" / "program" / kProgramName;
        Write(program, "program");
        stdfs::copy_file(FromUtf8(FAKE_INNOEXTRACT), program.parent_path() / "innoextract");
        launcher.SetBundledProgram(program);
        REQUIRE(launcher.Open().Good());
        Write(installer, "MZ installer");
        MakeGame(holds);
        // As GOG's: these come into the game's folder only at the end.
        stdfs::create_directories(holds / "__support" / "app");
        stdfs::rename(*FindChild(holds, "iwd2.exe"), holds / "__support" / "app" / "IWD2.exe");
        Write(holds / "Keymap.ini", "old");
        Write(holds / "__support" / "app" / "Keymap.ini", "new");
    }

    bool Nothing() const { return !stdfs::exists(launcher.UnpackedGame()) && !stdfs::exists(root / "downloads" / "gog.new"); }
};

}

TEST_CASE("GOG's installer is unpacked into a game that can be installed")
{
    World world;
    const auto before = Snapshot(world.temp.Path() / "Downloads");
    REQUIRE(world.launcher.CanUnpackInstaller());
    const Result result = world.launcher.UnpackGogInstaller(world.installer, world.job);
    INFO(result.message);
    REQUIRE(result.Good());
    const stdfs::path game = world.launcher.UnpackedGame();
    CHECK(Read(game / "Keymap.ini") == "new");
    CHECK(FindChild(game, "iwd2.exe"));
    CHECK(CheckGame(game).code == Code::Ok);
    CHECK_FALSE(stdfs::exists(world.root / "downloads" / "gog.new"));
    InstallRequest request;
    request.source = ToUtf8(game);
    request.allowMods = true;
    const Result installed = world.launcher.Install(request, world.job);
    INFO(installed.message);
    CHECK(installed.Good());
    CHECK(Snapshot(world.temp.Path() / "Downloads") == before);
    // Once more: the same again, nothing doubled.
    const auto unpacked = Snapshot(game);
    CHECK(world.launcher.UnpackGogInstaller(world.installer, world.job).Good());
    CHECK(Snapshot(game).size() == unpacked.size());
    // iwd2r's own copy still is no game to install from.
    request.source = ToUtf8(world.root / "games" / "vanilla");
    CHECK(world.launcher.Install(request, world.job).code == Code::BadFolder);
    UninstallReport report;
    REQUIRE(world.launcher.Uninstall(false, world.job, report).Good());
    CHECK_FALSE(stdfs::exists(world.root));
}

TEST_CASE("an installer that can't be unpacked leaves nothing")
{
    World world;
    SECTION("its .bin is missing")
    {
        stdfs::remove_all(world.holds);
        const Result result = world.launcher.UnpackGogInstaller(world.installer, world.job);
        CHECK(result.code == Code::Incomplete);
        CHECK(result.message.find(".bin") != std::string::npos);
    }
    SECTION("another game")
    {
        stdfs::remove(*FindChild(world.holds, "CHITIN.KEY"));
        CHECK(world.launcher.UnpackGogInstaller(world.installer, world.job).code == Code::NotAGame);
    }
    SECTION("another program")
    {
        const stdfs::path other = world.installer.parent_path() / "setup_baldurs_gate_2.exe";
        Write(other, "MZ");
        CHECK(world.launcher.UnpackGogInstaller(other, world.job).code == Code::NotAGame);
    }
    SECTION("no program at all")
    {
        Write(world.installer, "<html>");
        CHECK(world.launcher.UnpackGogInstaller(world.installer, world.job).code == Code::NotAGame);
    }
    SECTION("a full disk")
    {
        world.system.room = 1000;
        CHECK(world.launcher.UnpackGogInstaller(world.installer, world.job).code == Code::NoSpace);
    }
    SECTION("the player stops it")
    {
        Write(world.holds / "slow", "");
        world.job.Stop();
        CHECK(world.launcher.UnpackGogInstaller(world.installer, world.job).code == Code::Stopped);
    }
    SECTION("a launcher without innoextract")
    {
        stdfs::remove(world.temp.Path() / "app" / "program" / "innoextract");
        CHECK_FALSE(world.launcher.CanUnpackInstaller());
        CHECK(world.launcher.UnpackGogInstaller(world.installer, world.job).code == Code::NoProgram);
    }
    CHECK(world.Nothing());
}

TEST_CASE("a failed unpacking keeps the game that was unpacked before")
{
    World world;
    REQUIRE(world.launcher.UnpackGogInstaller(world.installer, world.job).Good());
    const auto before = Snapshot(world.launcher.UnpackedGame());
    stdfs::remove_all(world.holds);
    CHECK_FALSE(world.launcher.UnpackGogInstaller(world.installer, world.job).Good());
    CHECK(Snapshot(world.launcher.UnpackedGame()) == before);
}

#endif
