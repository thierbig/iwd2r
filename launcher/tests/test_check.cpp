#include "launcher/core/game_check.h"
#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

using namespace launcher;
using namespace launcher_tests;

namespace {

// The made-up CHITIN.KEY can't have the original's hash, so the made-up game
// always counts as modded for that one reason.
bool OnlyTheKey(const GameReport& report)
{
    return report.mods.size() == 1 && report.mods[0].find("CHITIN.KEY") != std::string::npos;
}

}

TEST_CASE("a complete game")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    const GameReport report = CheckGame(temp.Path());
    CHECK(report.code == Code::Ok);
    CHECK(report.version == "2.01");
    CHECK(report.problems.empty());
    CHECK(OnlyTheKey(report));
    CHECK(LooksLikeGame(temp.Path()));
}

TEST_CASE("the game is found from a file, a folder inside it or the one around it")
{
    const TempFolder temp;
    const stdfs::path game = temp.Path() / "GOG Games" / "Icewind Dale 2";
    MakeGame(game);
    for (const stdfs::path& given : { game / "iwd2.exe", game / "Data", game / "CD2" / "Data", temp.Path() / "GOG Games", game }) {
        const GameReport report = CheckGame(given);
        CHECK(report.code == Code::Ok);
        CHECK(FromUtf8(report.folder) == game);
    }
    MakeGame(temp.Path() / "GOG Games" / "Second");
    const GameReport two = CheckGame(temp.Path() / "GOG Games");
    CHECK(two.code == Code::NotAGame);
    CHECK(two.summary.find("Second") != std::string::npos);
}

TEST_CASE("wrong folders say why")
{
    const TempFolder temp;
    CHECK(CheckGame(temp.Path() / "missing").summary == "There is no such folder.");
    CHECK(CheckGame({}).code == Code::NotAGame);
    CHECK(CheckGame(temp.Path()).code == Code::NotAGame);

    Write(temp.Path() / "bg2" / "CHITIN.KEY", "KEY V1  ");
    Write(temp.Path() / "bg2" / "BGMain.exe", "exe");
    const GameReport other = CheckGame(temp.Path() / "bg2");
    CHECK(other.code == Code::OtherGame);
    CHECK(other.summary == "This is Baldur's Gate II, not Icewind Dale II.");
}

TEST_CASE("missing and damaged files are named")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    SECTION("a missing archive")
    {
        stdfs::remove(temp.Path() / "Data" / "2DA.bif");
    }
    SECTION("an archive cut short")
    {
        stdfs::resize_file(temp.Path() / "Data" / "2DA.bif", 2999);
    }
    SECTION("an archive full of zeros")
    {
        Write(temp.Path() / "Data" / "2DA.bif", std::string(3000, '\0'));
    }
    const GameReport report = CheckGame(temp.Path());
    CHECK(report.code == Code::Incomplete);
    REQUIRE(report.problems.size() == 1);
    CHECK(report.problems[0].find("2DA.bif") != std::string::npos);
}

TEST_CASE("the French GOG archive sizes are recognised and their contents checked before copying")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    WriteKey(temp.Path(), { { "data\\GUImos.bif", 26991200 }, { "data\\SNDvo.bif", 102721547 } });
    const auto gui = temp.Path() / "Data" / "GUImos.bif";
    const auto voices = temp.Path() / "CD2" / "Data" / "SNDvo.bif";
    Write(gui, "BIFFV1  ");
    Write(voices, "BIFFV1  ");
    stdfs::resize_file(gui, 26991004);
    stdfs::resize_file(voices, 91648108);
    CHECK(CheckGame(temp.Path()).code == Code::Ok);
    // Both stand-ins have the French sizes but the wrong contents.
    const GameReport checked = CheckGame(temp.Path(), true);
    REQUIRE(checked.code == Code::Incomplete);
    REQUIRE(checked.problems.size() == 1);
    CHECK(checked.problems[0].find("GUImos.bif") != std::string::npos);
    CHECK(checked.problems[0].find("SNDvo.bif") != std::string::npos);
    stdfs::resize_file(gui, 26991003);
    CHECK(CheckGame(temp.Path()).code == Code::Incomplete);
}

TEST_CASE("another language's game is not called damaged")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    WriteKey(temp.Path(), { { "data\\GUIfont.bif", 5000 }, { "data\\SNDvo.bif", 9000 } });
    const auto le = [](uint32_t v) { return std::string { static_cast<char>(v), static_cast<char>(v >> 8), static_cast<char>(v >> 16), static_cast<char>(v >> 24) }; };
    // One file of 100 bytes behind its table.
    const std::string archive = "BIFFV1  " + le(1) + le(0) + le(20) + le(0) + le(36) + le(100) + le(0) + std::string(100, 'x');
    const auto font = temp.Path() / "Data" / "GUIfont.bif";
    const auto voices = temp.Path() / "Data" / "SNDvo.bif";
    Write(font, archive);
    Write(voices, archive);
    const GameReport report = CheckGame(temp.Path());
    CHECK(report.code == Code::OtherLanguage);
    CHECK(report.summary.find("English") != std::string::npos);
    REQUIRE(report.problems.size() == 1);
    CHECK(report.problems[0].find("Damaged") == std::string::npos);
    SECTION("one of them cut short")
    {
        stdfs::resize_file(voices, archive.size() - 1);
        CHECK(CheckGame(temp.Path()).code == Code::Incomplete);
    }
    SECTION("the text is missing too")
    {
        stdfs::remove(temp.Path() / "dialog.tlk");
        CHECK(CheckGame(temp.Path()).code == Code::Incomplete);
    }
    SECTION("no table")
    {
        Write(font, "BIFFV1  ");
        CHECK(CheckGame(temp.Path()).code == Code::Incomplete);
    }
}

TEST_CASE("a compressed archive cut short is found by the thorough check")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    CHECK(CheckGame(temp.Path(), true).code == Code::Ok);
    const stdfs::path path = temp.Path() / "CD2" / "Data" / "AR1000.bif";
    stdfs::resize_file(path, stdfs::file_size(path) - 1);
    CHECK(CheckGame(temp.Path(), true).code == Code::Incomplete);
    stdfs::resize_file(path, 1500);
    CHECK(CheckGame(temp.Path(), true).code == Code::Incomplete);
}

TEST_CASE("missing text, music and a broken key")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    SECTION("text")
    {
        stdfs::remove(temp.Path() / "dialog.tlk");
    }
    SECTION("text cut short")
    {
        stdfs::resize_file(temp.Path() / "dialog.tlk", 40);
    }
    SECTION("music")
    {
        stdfs::remove_all(temp.Path() / "Music");
    }
    SECTION("key")
    {
        stdfs::resize_file(temp.Path() / "CHITIN.KEY", 30);
    }
    const GameReport report = CheckGame(temp.Path());
    CHECK(report.code == Code::Incomplete);
    CHECK(report.problems.size() == 1);
}

TEST_CASE("an old version")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    std::string exe = Read(temp.Path() / "iwd2.exe");
    exe[exe.find('1')] = '0';
    Write(temp.Path() / "iwd2.exe", exe);
    const GameReport report = CheckGame(temp.Path());
    CHECK(report.code == Code::WrongVersion);
    CHECK(report.version == "2.00");
}

TEST_CASE("mods")
{
    const TempFolder temp;
    MakeGame(temp.Path());
    SECTION("only removed ones leave a clean game")
    {
        Write(temp.Path() / "WeiDU.log", "// Log of Currently Installed WeiDU Mods\r\n// Recently Uninstalled: ~IWD2EE/IWD2EE.TP2~ #0 #1000 // IWD2EE Core\r\n");
        CHECK(OnlyTheKey(CheckGame(temp.Path())));
    }
    SECTION("GOG's graphics fix is none")
    {
        Write(temp.Path() / "WeiDU.log", "// Log of Currently Installed WeiDU Mods\r\n~SETUP-DDRAWFIX.TP2~ #0 #2 // DDrawFix\r\n");
        CHECK(OnlyTheKey(CheckGame(temp.Path())));
    }
    SECTION("a WeiDU mod")
    {
        Write(temp.Path() / "WeiDU.log", "~SETUP-TWEAKS.TP2~ #0 #1 // One\r\n~TWEAKS/TWEAKS.TP2~ #0 #2 // Two\r\n");
        const GameReport report = CheckGame(temp.Path());
        CHECK(report.code == Code::Ok);
        CHECK(report.modded);
        CHECK(report.mods[0] == "WeiDU installed TWEAKS (2 parts).");
    }
    SECTION("IWD2EE by its log")
    {
        Write(temp.Path() / "WeiDU.log", "~IWD2EE/IWD2EE.TP2~ #0 #1000 // IWD2EE Core\n");
        CHECK(CheckGame(temp.Path()).code == Code::HasIwd2ee);
    }
    SECTION("IWD2EE by its files")
    {
        Write(temp.Path() / "Override" / "M__IEex.lua", "lua");
        CHECK(CheckGame(temp.Path()).code == Code::HasIwd2ee);
    }
}

TEST_CASE("the check doesn't follow bad numbers in a key")
{
    std::vector<KeyArchive> archives;
    std::string key = "KEY V1  " + std::string(16, '\xff');
    CHECK_FALSE(ParseKey(key, archives));
    const TempFolder temp;
    MakeGame(temp.Path());
    key = Read(temp.Path() / "CHITIN.KEY");
    REQUIRE(ParseKey(key, archives));
    CHECK(archives.size() == 3);
    CHECK(archives[1].name == "data/GUIbam.bif");
    key[24 + 7] = '\x7f'; // the first name's place
    CHECK_FALSE(ParseKey(key, archives));
}
