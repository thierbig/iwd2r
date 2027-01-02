#include "launcher/core/launcher.h"
#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

using namespace launcher;
using namespace launcher_tests;

namespace {

struct World {
    TempFolder temp;
    FakeSystem system;
    stdfs::path game = temp.Path() / "The Player's Game";
    stdfs::path root = temp.Path() / "iwd2r";
    std::map<std::string, std::string> before;

    World()
    {
        MakeGame(game);
        before = Snapshot(game);
    }

    // The original must be the same after everything a test did.
    ~World() { CHECK(Snapshot(game) == before); }

    InstallRequest Request() const
    {
        InstallRequest request;
        request.source = ToUtf8(game);
        request.allowMods = true;
        return request;
    }

    Result Install(const InstallRequest& request, int64_t stopAfter = -1)
    {
        Launcher launcher(root, system);
        REQUIRE(launcher.Open().Good());
        Job job;
        job.onChange = [&](const Progress& progress) {
            if (stopAfter >= 0 && progress.total > 0 && progress.done >= static_cast<uint64_t>(stopAfter))
                job.Stop();
        };
        return launcher.Install(request, job);
    }

    stdfs::path Copy() const { return root / "games" / "vanilla"; }

    CopyState State()
    {
        Launcher launcher(root, system);
        REQUIRE(launcher.Open().Good());
        return launcher.State();
    }
};

}

TEST_CASE("an install copies what the game needs and nothing else")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    CHECK(world.State() == CopyState::Ready);
    for (const char* name : { "CHITIN.KEY", "dialog.tlk", "Data/GUIbam.bif", "Data/Credits.mve", "CD2/Data/AR1000.bif", "Music/B1.mus", "Override/20Emma.STO", "Characters/ARIA.CHR", "Keymap.ini" })
        CHECK(Read(world.Copy() / name) == Read(world.game / name));
    for (const char* name : { "iwd2.exe", "binkw32.dll", "Manual.pdf", "Cheats.txt", "cache", "temp", "goggame-1207658891.info", "mpsave/000000004-Mine" })
        CHECK_FALSE(stdfs::exists(world.Copy() / name));
    CHECK(IsFolder(world.Copy() / "mpsave"));

    IniFile ini;
    REQUIRE(ini.Load(world.Copy() / "icewind2.ini"));
    CHECK(ini.Get("Program Options", "Resolution") == std::string("desktop"));
    CHECK(ini.Get("Program Options", "Gamma Correction") == std::string("2"));
    CHECK(ini.Get("Multiplayer", "Last Protocol Used") == std::string("0"));
    // The player's own auto-pause came along.
    CHECK(ini.Get("Game Options", "Auto Pause State") == std::string("2051"));
    CHECK(ini.Text().find("C:\\Games") == std::string::npos);
}

TEST_CASE("saves come along when asked, also later")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    Write(world.Copy() / "mpsave" / "000000005-New" / "ICEWIND2.GAM", "played here");
    Write(world.Copy() / "Characters" / "ARIA.CHR", "changed here");
    InstallRequest request = world.Request();
    request.withSaves = true;
    REQUIRE(world.Install(request).Good());
    CHECK(Read(world.Copy() / "mpsave" / "000000004-Mine" / "ICEWIND2.GAM") == "save");
    CHECK(Read(world.Copy() / "mpsave" / "000000005-New" / "ICEWIND2.GAM") == "played here");
    CHECK(Read(world.Copy() / "Characters" / "ARIA.CHR") == "changed here");
}

TEST_CASE("mods need a yes")
{
    World world;
    InstallRequest request = world.Request();
    request.allowMods = false;
    CHECK(world.Install(request).code == Code::Modded);
    CHECK(world.State() == CopyState::None);
    CHECK_FALSE(stdfs::exists(world.Copy()));
}

TEST_CASE("a full disk is noticed before the start")
{
    World world;
    world.system.room = kSpareRoom + 2000000;
    const Result result = world.Install(world.Request());
    CHECK(result.code == Code::NoSpace);
    CHECK(result.message.find("are needed") != std::string::npos);
    CHECK_FALSE(stdfs::exists(world.Copy() / "Data"));
    world.system.room = kSpareRoom + 3000000;
    CHECK(world.Install(world.Request()).Good());
}

TEST_CASE("an interrupted copy goes on where it stopped")
{
    World world;
    REQUIRE(world.Install(world.Request(), 1500000).code == Code::Stopped);
    CHECK(world.State() == CopyState::Unfinished);
    CHECK_FALSE(stdfs::exists(world.Copy() / "Data" / "GUIbam.bif"));
    const stdfs::path done = world.Copy() / "Data" / "2DA.bif";
    REQUIRE(IsFile(done));
    const auto time = stdfs::last_write_time(done);

    SECTION("the finished files stay")
    {
        // Room only for what is missing, not for all of it again.
        world.system.room = kSpareRoom + 2600000;
        REQUIRE(world.Install(world.Request()).Good());
        CHECK((stdfs::last_write_time(done) == time)); // Catch2 cannot print macOS's 128-bit file times
    }
    SECTION("a file that a power cut damaged is copied again")
    {
        Write(done, std::string(3000, '\0'));
        REQUIRE(world.Install(world.Request()).Good());
    }
    SECTION("a list cut off in the middle of a line")
    {
        const stdfs::path list = world.root / "games" / "vanilla.files";
        const std::string text = Read(list);
        Write(list, text.substr(0, text.size() - 20));
        REQUIRE(world.Install(world.Request()).Good());
    }
    CHECK(Read(done) == Read(world.game / "Data" / "2DA.bif"));
    CHECK(Read(world.Copy() / "Data" / "GUIbam.bif") == Read(world.game / "Data" / "GUIbam.bif"));
    CHECK(world.State() == CopyState::Ready);
}

TEST_CASE("a stop before the first byte leaves the half copy alone")
{
    World world;
    CHECK(world.Install(world.Request(), 3000).code == Code::Stopped);
    const std::map<std::string, std::string> half = Snapshot(world.Copy());
    REQUIRE(!half.empty());
    for (const char* step : { "Checking your game", "Looking at the game's files" }) {
        Launcher launcher(world.root, world.system);
        REQUIRE(launcher.Open().Good());
        Job job;
        job.onChange = [&](const Progress& progress) {
            if (progress.doing == step)
                job.Stop();
        };
        CHECK(launcher.Install(world.Request(), job).code == Code::Stopped);
        CHECK(job.Now().doing == step);
        CHECK(launcher.State() == CopyState::Unfinished);
        CHECK(Snapshot(world.Copy()) == half);
    }
    CHECK(world.Install(world.Request()).Good());
}

TEST_CASE("an unfinished copy of another game leaves nothing behind")
{
    World world;
    const stdfs::path other = world.temp.Path() / "modded";
    MakeGame(other);
    Write(other / "Data" / "1MOD.bif", "BIFFmod");
    InstallRequest request = world.Request();
    request.source = ToUtf8(other);
    REQUIRE(world.Install(request, 1500000).code == Code::Stopped);
    REQUIRE(IsFile(world.Copy() / "Data" / "1MOD.bif"));
    REQUIRE(world.Install(world.Request()).Good());
    CHECK_FALSE(stdfs::exists(world.Copy() / "Data" / "1MOD.bif"));
}

TEST_CASE("a second install changes nothing")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    Write(world.Copy() / "mpsave" / "mine" / "ICEWIND2.GAM", "played here");
    const auto first = Snapshot(world.Copy());
    Launcher launcher(world.root, world.system);
    REQUIRE(launcher.Open().Good());
    InstallRequest request = world.Request();
    request.settings = launcher.CurrentSettings();
    Job job;
    REQUIRE(launcher.Install(request, job).Good());
    auto second = Snapshot(world.Copy());
    // The INI is written again with the same content.
    CHECK(second["icewind2.ini"].substr(0, 64) == first.at("icewind2.ini").substr(0, 64));
    second["icewind2.ini"] = first.at("icewind2.ini");
    CHECK(second == first);
}

TEST_CASE("a finished copy isn't mixed with another game")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    const stdfs::path other = world.temp.Path() / "other";
    MakeGame(other);
    InstallRequest request = world.Request();
    request.source = ToUtf8(other);
    CHECK(world.Install(request).code == Code::BadFolder);
    CHECK(world.State() == CopyState::Ready);
}

TEST_CASE("folders that overlap are refused")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    InstallRequest request = world.Request();
    request.source = ToUtf8(world.Copy());
    // The copy has no exe, but it is a game all the same.
    CHECK(world.Install(request).code == Code::BadFolder);

    Launcher inside(world.temp.Path() / "second" / "iwd2r", world.system);
    MakeGame(world.temp.Path() / "second");
    REQUIRE(inside.Open().Good());
    request.source = ToUtf8(world.temp.Path() / "second");
    Job job;
    CHECK(inside.Install(request, job).code == Code::BadFolder);
}

TEST_CASE("repair fetches damaged and missing files again")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    Write(world.Copy() / "Data" / "2DA.bif", std::string(3000, 'x'));
    stdfs::remove(world.Copy() / "Music" / "B1.mus");
    stdfs::remove(world.Copy() / "icewind2.ini");
    Write(world.Copy() / "Characters" / "ARIA.CHR", "changed here");
    Launcher launcher(world.root, world.system);
    REQUIRE(launcher.Open().Good());
    Job job;
    RepairReport report;
    REQUIRE(launcher.Repair(job, report).Good());
    CHECK(report.repaired == std::vector<std::string> { "Data/2DA.bif", "Music/B1.mus", "icewind2.ini" });
    CHECK(Read(world.Copy() / "Data" / "2DA.bif") == Read(world.game / "Data" / "2DA.bif"));
    CHECK(Read(world.Copy() / "Characters" / "ARIA.CHR") == "changed here");
    IniFile ini;
    REQUIRE(ini.Load(world.Copy() / "icewind2.ini"));
    CHECK(ini.Get("Alias", "HD0:") == std::string("..\\vanilla\\"));

    REQUIRE(launcher.Repair(job, report).Good());
    CHECK(report.repaired.empty());
    CHECK(report.checked > 10);

    SECTION("without the list")
    {
        stdfs::remove(world.root / "games" / "vanilla.files");
        Write(world.Copy() / "Data" / "2DA.bif", "broken");
        REQUIRE(launcher.Repair(job, report).Good());
        CHECK(Read(world.Copy() / "Data" / "2DA.bif") == Read(world.game / "Data" / "2DA.bif"));
        CHECK(Read(world.Copy() / "Characters" / "ARIA.CHR") == "changed here");
    }
}

TEST_CASE("repair doesn't take a file the original has changed since")
{
    World world;
    const stdfs::path other = world.temp.Path() / "other";
    MakeGame(other);
    InstallRequest request = world.Request();
    request.source = ToUtf8(other);
    REQUIRE(world.Install(request).Good());
    Write(world.Copy() / "Data" / "2DA.bif", "broken");
    Write(other / "Data" / "2DA.bif", "BIFFmodded since");
    Launcher launcher(world.root, world.system);
    REQUIRE(launcher.Open().Good());
    Job job;
    RepairReport report;
    CHECK(launcher.Repair(job, report).code == Code::Damaged);
    CHECK(report.lost == std::vector<std::string> { "Data/2DA.bif" });
}

TEST_CASE("one launcher per folder")
{
    World world;
    Launcher first(world.root, world.system);
    Launcher second(world.root, world.system);
    REQUIRE(first.Open().Good());
    CHECK(second.Open().code == Code::Busy);
}

TEST_CASE("broken settings and state files start afresh")
{
    World world;
    Write(world.root / "settings.json", "{ \"ui_size\": ");
    Write(world.root / "state.json", "");
    CHECK(world.State() == CopyState::None);
    REQUIRE(world.Install(world.Request()).Good());
}

TEST_CASE("V-Sync is turned on once, and whoever turns it off keeps that")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    const stdfs::path ini = world.root / "games" / "vanilla" / "icewind2.ini";
    const auto inGame = [&] {
        IniFile file;
        REQUIRE(file.Load(ini));
        return file.Get("Program Options", "V-Sync").value_or("");
    };
    // As 0.1.5 left it.
    Write(world.root / "settings.json", "{ \"later\": 1, \"v_sync\": false }");
    IniFile old;
    REQUIRE(old.Load(ini));
    old.Set("Program Options", "V-Sync", "off");
    REQUIRE(old.Save(ini));
    {
        Launcher launcher(world.root, world.system);
        REQUIRE(launcher.Open().Good());
        CHECK(launcher.CurrentSettings().vsync);
        CHECK(inGame() == "on");
        CHECK(Read(world.root / "settings.json").find("\"later\"") != std::string::npos);
        Settings settings = launcher.CurrentSettings();
        settings.vsync = false;
        REQUIRE(launcher.SaveSettings(settings).Good());
    }
    Launcher again(world.root, world.system);
    REQUIRE(again.Open().Good());
    CHECK(!again.CurrentSettings().vsync);
    CHECK(inGame() == "off");
}

TEST_CASE("settings the launcher doesn't know stay in settings.json")
{
    World world;
    Write(world.root / "settings.json", "{ \"later\": [1, 2], \"ui_size\": 2 }");
    Launcher launcher(world.root, world.system);
    REQUIRE(launcher.Open().Good());
    Settings settings = launcher.CurrentSettings();
    CHECK(settings.uiSize == 2);
    settings.hdPack = ToUtf8(world.temp.Path()); // not a pack
    CHECK(launcher.SaveSettings(settings).code == Code::BadFolder);
    settings.hdPack.clear();
    REQUIRE(launcher.SaveSettings(settings).Good());
    CHECK(Read(world.root / "settings.json").find("\"later\"") != std::string::npos);
}
