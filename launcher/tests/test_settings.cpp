#include "launcher/core/settings.h"
#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

#include <utility>

using namespace launcher;
using namespace launcher_tests;

TEST_CASE("the defaults are the best-looking set")
{
    IniFile ini;
    Settings().ToIni(ini, {});
    const std::pair<const char*, const char*> wanted[] = {
        { "Resolution", "desktop" },
        { "Full Screen", "1" },
        { "Scale", "auto" },
        { "World Scale", "2" },
        { "Presenter", "gpu" },
        { "Scale Filter", "sharp" },
        { "Text Renderer", "scalable" },
        { "Smooth Creatures", "1" },
    };
    for (const auto& pair : wanted)
        CHECK(ini.Get("Program Options", pair.first) == std::string(pair.second));
    CHECK_FALSE(ini.Get("Program Options", "HD Pack"));
    CHECK_FALSE(ini.Get("Program Options", "Height"));
}

TEST_CASE("the game's paths always lead to the copy")
{
    IniFile ini;
    ini.Parse("[Alias]\r\nHD0:=C:\\Games\\IWD2\\\r\nCD1:=D:\\\r\nCD2:=D:\\\r\nCD3:=E:\\\r\n");
    PointAtCopy(ini, "vanilla");
    CHECK(ini.Text().find("C:\\Games") == std::string::npos);
    CHECK(ini.Text().find("D:\\") == std::string::npos);
    CHECK(ini.Text().find("E:\\") == std::string::npos);
    CHECK(ini.Get("Alias", "HD0:") == std::string("..\\vanilla\\"));
    CHECK(ini.Get("Alias", "CD2:") == std::string("..\\vanilla\\CD2\\"));
}

TEST_CASE("the world's size never makes the game refuse the screen")
{
    Settings settings;
    settings.uiSize = 2;
    CHECK(settings.WorldScale({ 1920, 1080 }) == "1"); // 960x540 is too small
    CHECK(settings.WorldScale({ 2560, 1440 }) == "2");
    CHECK(settings.WorldScale({}) == "auto");
    settings.width = 1280;
    settings.height = 720;
    CHECK(settings.WorldScale({ 3840, 2160 }) == "1");
    settings.uiSize = 1;
    settings.worldSize = 4;
    settings.width = 0;
    CHECK(settings.WorldScale({ 3840, 2160 }) == "1"); // never larger than the UI
}

TEST_CASE("settings go to the ini and back")
{
    const TempFolder temp;
    const stdfs::path pack = temp.Path() / "HD pack";
    Settings settings;
    settings.width = 1600;
    settings.height = 900;
    settings.fullScreen = false;
    settings.uiSize = 2;
    settings.hdPack = ToUtf8(pack);
    settings.shortPauses = false;
    settings.muteBehind = true;
    settings.highlightKey = "Tab";
    settings.mainMenu = platform::main_menu::Choice::Original;
    settings.newChapters = false;
    settings.smoothCreatures = false;
    settings.smoothMotion = false;
    settings.vsync = true;
    settings.followCamera = true;
    settings.healthBars = true;
    settings.spellArea = true;
    settings.greyPause = true;
    settings.outline = "pointed";
    CHECK(settings.extras == decltype(settings.extras) {}); // off at first, all of them
    settings.extras.fill(true);
    CHECK(settings.quickSaves == 0);
    settings.quickSaves = 7;
    settings.lighting = true;
    settings.lightStrength = 70;
    settings.questXp = true;
    settings.heartOfFury = true;
    settings.cheats = true;
    settings.gameSpeed = 40;
    settings.volumes = { { 10, 20, 30, 40, 50 } };
    settings.pause[0] = true;
    settings.pause[9] = true;
    IniFile ini;
    settings.ToIni(ini, {});
    CHECK(ini.Get("Program Options", "Main Menu") == std::string("original"));
    CHECK(ini.Get("Program Options", "Smooth Motion") == std::string("off"));
    CHECK(ini.Get("Program Options", "V-Sync") == std::string("on"));
    CHECK(ini.Get("Program Options", "Follow Camera") == std::string("on"));
    CHECK(ini.Get("Program Options", "Health Bars") == std::string("on"));
    CHECK(ini.Get("Program Options", "Spell Area") == std::string("on"));
    CHECK(ini.Get("Program Options", "Grey Pause") == std::string("on"));
    CHECK(ini.Get("Program Options", "Creature Outline") == std::string("pointed"));
    for (const Extra& extra : kExtras)
        CHECK(ini.Get("Program Options", extra.key) == std::string("on"));
    CHECK(ini.Get("Program Options", "Quick Saves") == std::string("7"));
    CHECK(ini.Get("Program Options", "Lighting") == std::string("hd"));
    CHECK(ini.Get("Program Options", "Lighting Strength") == std::string("70"));
    CHECK(ini.Get("Program Options", "Short Music Pauses") == std::string("0"));
    CHECK(ini.Get("Program Options", "HD Chapters") == std::string("0"));
    CHECK(ini.Get("Program Options", "Mute In Background") == std::string("1"));
    CHECK(ini.Get("Program Options", "Highlight Key") == std::string("Tab"));
    CHECK(ini.Get("Game Options", "Show Quest XP") == std::string("1"));
    CHECK(ini.Get("Game Options", "Nightmare Mode") == std::string("1"));
    CHECK(ini.Get("Game Options", "Cheats") == std::string("1"));
    CHECK(ini.Get("Program Options", "Maximum Frame Rate") == std::string("40"));
    CHECK(ini.Get("Movies", "INTRO") == std::string("1")); // may be skipped
    Settings read;
    read.FromIni(ini);
    Json a;
    Json b;
    settings.ToJson(a);
    read.ToJson(b);
    CHECK(a.Write() == b.Write());

    Settings json;
    json.FromJson(a);
    Json c;
    json.ToJson(c);
    CHECK(a.Write() == c.Write());
}

TEST_CASE("the experience for quests stays as the game has it until the player chooses")
{
    IniFile ini;
    ini.Parse("[Game Options]\nShow Quest XP=1\n");
    Settings fresh;
    fresh.ToIni(ini, {});
    CHECK(ini.Get("Game Options", "Show Quest XP") == std::string("1"));
    fresh.FromIni(ini);
    CHECK(fresh.questXp == true);
    fresh.questXp = false;
    fresh.ToIni(ini, {});
    CHECK(ini.Get("Game Options", "Show Quest XP") == std::string("0"));
}

TEST_CASE("a game speed the engine refuses is the usual one")
{
    Settings settings;
    CHECK(settings.gameSpeed == 30);
    CHECK_FALSE(settings.cheats);
    for (const auto& [text, speed] : { std::pair("45", 45), std::pair("60", 60), std::pair("61", 30), std::pair("0", 30), std::pair("fast", 30) }) {
        INFO(text);
        IniFile ini;
        ini.Parse(std::string("[Program Options]\nMaximum Frame Rate=") + text + "\n");
        settings.FromIni(ini);
        CHECK(settings.gameSpeed == speed);
    }
}

TEST_CASE("sound off keeps the volumes for later")
{
    IniFile ini;
    Settings settings;
    settings.volumes = { { 10, 20, 30, 40, 50 } };
    settings.sound = false;
    settings.ToIni(ini, {});
    CHECK(ini.Get("Program Options", "Volume SFX") == std::string("0"));
    settings.FromIni(ini);
    CHECK_FALSE(settings.sound);
    CHECK(settings.volumes[3] == 40);
    settings.sound = true;
    settings.ToIni(ini, {});
    CHECK(ini.Get("Program Options", "Volume SFX") == std::string("40"));
}

TEST_CASE("auto-pause bits without a name stay")
{
    IniFile ini;
    ini.Parse("[Game Options]\nAuto Pause State=2051\n"); // 0x803
    Settings settings;
    settings.FromIni(ini);
    CHECK(settings.pause[1]); // attacked, 2
    CHECK(settings.pause[5]); // weapon unusable, 1
    settings.pause[1] = false;
    settings.ToIni(ini, {});
    CHECK(ini.Get("Game Options", "Auto Pause State") == std::string("2049"));
}

TEST_CASE("a new player's game pauses for enemies and traps only")
{
    IniFile ini;
    ini.Parse("[Game Options]\nSubtitles=1\n");
    Settings settings;
    settings.FromIni(ini);
    settings.ToIni(ini, {});
    CHECK(ini.Get("Game Options", "Auto Pause State") == std::string("512"));
    CHECK(ini.Get("Game Options", "Pause On Trap") == std::string("1"));

    ini.Parse("[Game Options]\nAuto Pause State=0\nPause On Trap=0\n");
    settings.FromIni(ini);
    settings.ToIni(ini, {});
    CHECK(ini.Get("Game Options", "Auto Pause State") == std::string("0"));
    CHECK(ini.Get("Game Options", "Pause On Trap") == std::string("0"));
}

TEST_CASE("the interface's sizes that fit")
{
    using Sizes = std::vector<double>;
    Settings settings;
    CHECK(settings.UiSizes({ 800, 600 }) == Sizes { 0, 1 });
    CHECK(settings.UiSizes({ 1366, 768 }) == Sizes { 0, 1, 1.25, 1.5 });
    CHECK(settings.UiSizes({ 1920, 1080 }) == Sizes { 0, 1, 1.25, 1.5, 1.75, 2 });
    // The world is at 2 there, and stays.
    CHECK(settings.UiSizes({ 2560, 1440 }) == Sizes { 0, 1, 2, 2.5, 3 });
    settings.worldSize = 1;
    CHECK(settings.UiSizes({ 2560, 1440 }) == Sizes { 0, 1, 1.25, 1.5, 1.75, 2, 2.5, 3 });
    settings.worldSize = 0;
    // What was chosen before stays to be seen.
    settings.uiSize = 1.35;
    CHECK(settings.UiSizes({ 2560, 1440 }) == Sizes { 0, 1, 1.35, 2, 2.5, 3 });
    CHECK_FALSE(settings.ShowsHd({ 2560, 1440 }));
    settings.uiSize = 4;
    CHECK(settings.UiSizes({ 1920, 1080 }) == Sizes { 0, 1, 1.25, 1.5, 1.75, 2, 4 });

    settings.uiSize = 1.5;
    IniFile ini;
    settings.ToIni(ini, { 1920, 1080 });
    CHECK(ini.Get("Program Options", "Scale") == std::string("1.5"));
    CHECK(ini.Get("Program Options", "World Scale") == std::string("1"));
    Settings back;
    back.FromIni(ini);
    CHECK(back.uiSize == 1.5);
    Json json;
    settings.ToJson(json);
    back.uiSize = 0;
    back.FromJson(*Json::Parse(json.Write()));
    CHECK(back.uiSize == 1.5);

    // An HD pack that can't be seen there takes nothing away; one that can
    // gets its room.
    settings.TurnOnHd({ 1920, 1080 });
    CHECK(settings.uiSize == 1.5);
    settings.TurnOnHd({ 2560, 1440 });
    CHECK(settings.uiSize == 0);
}

TEST_CASE("strange values in settings.json do no harm")
{
    const auto json = Json::Parse(R"({ "resolution": "12x9", "ui_size": 99, "world_size": -3, "volumes": { "music": 5000 }, "sound": "yes", "auto_pause": ["nonsense"] })");
    REQUIRE(json);
    Settings settings;
    settings.FromJson(*json);
    CHECK(settings.width == 0);
    CHECK(settings.uiSize == 4);
    CHECK(settings.worldSize == 0);
    CHECK(settings.volumes[0] == 100);
    CHECK(settings.sound);
}

TEST_CASE("pack folders are checked")
{
    const TempFolder temp;
    CHECK_FALSE(CheckHdPack(temp.Path()).empty());
    CHECK_FALSE(CheckHdPack(temp.Path() / "none").empty());
    stdfs::create_directories(temp.Path() / "Movies");
    CHECK(CheckHdPack(temp.Path()).empty());
    CHECK_FALSE(CheckCreaturePack(temp.Path()).empty());
    Write(temp.Path() / "ACOWG1.I2C", "x");
    CHECK(CheckCreaturePack(temp.Path()).empty());
}
