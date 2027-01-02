#include "launcher/core/launcher.h"
#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

using namespace launcher;
using namespace launcher_tests;

namespace {

struct World {
    TempFolder temp;
    FakeSystem system;
    stdfs::path game = temp.Path() / "game";
    stdfs::path root = temp.Path() / "iwd2r";
    std::unique_ptr<Launcher> launcher;
    Job job;
    UninstallReport report;

    World() { MakeGame(game); }
    void Install()
    {
        launcher.reset();
        launcher = std::make_unique<Launcher>(root, system);
        REQUIRE(launcher->Open().Good());
        launcher->SetBundledProgram(FromUtf8(FAKE_PROGRAM));
        InstallRequest request;
        request.source = ToUtf8(game);
        request.allowMods = true;
        REQUIRE(launcher->Install(request, job).Good());
        REQUIRE(launcher->Play(job).Good());
    }
    Result Uninstall(bool keepSaves) { return launcher->Uninstall(keepSaves, job, report); }
};

}

TEST_CASE("uninstall leaves nothing behind, and the player's own game as it was")
{
    World world;
    const auto before = Snapshot(world.game);
    world.Install();
    const stdfs::path file = world.launcher->GameFolder() / "from the disc.bif";
    Write(file, "read-only");
    stdfs::permissions(file, stdfs::perms::owner_read);
    Write(world.launcher->GameFolder() / "mpsave" / "000000001-Mine" / "icewind2.gam", "mine");
    Write(world.root / "packs" / "hd" / "areas" / "AR1000.pack", "map");
    Write(world.root / "packs" / "maps.json", "{}");
    Write(world.root / "downloads" / (PinnedSources().mod.file + ".part"), "half");
    Write(world.root / "reports" / "iwd2r-report-20261230-180000.txt", "report");
    REQUIRE(world.Uninstall(false).Good());
    CHECK_FALSE(stdfs::exists(world.root));
    CHECK(world.report.saves.empty());
    CHECK(world.report.left.empty());
    CHECK(Snapshot(world.game) == before);
}

TEST_CASE("uninstall keeps the saves, also beside ones kept earlier")
{
    World world;
    for (const char* folder : { "Icewind Dale II", "Icewind Dale II 2" }) {
        world.Install();
        Write(world.launcher->GameFolder() / "mpsave" / "000000001-Mine" / "icewind2.gam", folder);
        Write(world.launcher->GameFolder() / "characters" / "hero.chr", folder);
        REQUIRE(world.Uninstall(true).Good());
        CHECK(world.report.saves == world.root / "Saved games");
        CHECK(ListNames(world.root) == std::vector<std::string> { "Saved games", "achievements.txt" });
        const stdfs::path kept = world.report.saves / folder;
        CHECK(Read(kept / "mpsave" / "000000001-Mine" / "icewind2.gam") == folder);
        CHECK(Read(FindChild(kept, "characters").value() / "hero.chr") == folder);
    }
    CHECK(Read(world.report.saves / "Icewind Dale II" / "mpsave" / "000000001-Mine" / "icewind2.gam") == "Icewind Dale II");
}

TEST_CASE("uninstall removes nothing it didn't make")
{
    World world;
    const std::vector<stdfs::path> others = {
        world.root / "holiday.jpg",
        world.root / "games" / "Another Game" / "game.exe",
        world.root / "downloads" / "tax.pdf",
        world.root / "logs" / "diary.txt",
        world.root / "packs" / "backpack" / "list.txt",
        world.root / "reports" / "work.txt",
        world.root / "versions" / "old letters" / "letter.txt",
    };
    for (const stdfs::path& path : others)
        Write(path, "the player's");
    const auto before = Snapshot(world.root);
    world.Install();
    REQUIRE(world.Uninstall(false).Good());
    CHECK(Snapshot(world.root) == before);
}

TEST_CASE("uninstall waits for the game")
{
    World world;
    world.Install();
    const auto before = Snapshot(world.root / "games" / "vanilla");
    FileLock running;
    REQUIRE(running.Take(world.root / "games" / "vanilla.lock") == FileLock::Answer::Taken);
    CHECK(world.Uninstall(true).code == Code::GameRunning);
    CHECK(Snapshot(world.root / "games" / "vanilla") == before);
    running.Release();
    CHECK(world.Uninstall(true).Good());
}

#ifndef _WIN32
TEST_CASE("uninstall doesn't follow links")
{
    World world;
    world.Install();
    Write(world.temp.Path() / "elsewhere" / "photo.jpg", "photo");
    stdfs::create_directory_symlink(world.temp.Path() / "elsewhere", world.launcher->GameFolder() / "link");
    REQUIRE(world.Uninstall(false).Good());
    CHECK_FALSE(stdfs::exists(world.root));
    CHECK(Read(world.temp.Path() / "elsewhere" / "photo.jpg") == "photo");
}
#endif
