#include "launcher/core/iwd2ee.h"
#include "launcher/core/launcher.h"
#include "launcher/core/process.h"
#include "launcher/core/sha256.h"
#include "launcher/tests/fake_game.h"
#include "launcher/tests/fake_server.h"
#include "launcher/tests/fake_zip.h"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdlib>
#include <thread>

#ifndef _WIN32
#include <csignal>
#endif

using namespace launcher;
using namespace launcher_tests;

namespace {

void SetVariable(const char* name, const char* value)
{
#ifdef _WIN32
    _putenv_s(name, value);
#else
    if (*value == '\0')
        ::unsetenv(name);
    else
        ::setenv(name, value, 1);
#endif
}

// The stand-in for WeiDU only wants to see one.
const char kPartList[] = "the parts\r\n";

struct World {
    TempFolder temp;
    FakeSystem system;
    FakeServer server;
    stdfs::path game = temp.Path() / "The Player's Game";
    stdfs::path root = temp.Path() / "iwd2r";
    stdfs::path program = temp.Path() / "new" / kProgramName;
    std::map<std::string, std::string> before;
    Iwd2eeSources sources = PinnedSources();
    std::string mod;
    std::string weidu;

    World()
    {
        SetVariable("FAKE_WEIDU", "");
        MakeGame(game);
        before = Snapshot(game);
        // A program built with IWD2EE has this message and this folder.
        Write(program, Read(FromUtf8(FAKE_PROGRAM)) + "iwd2r's IWD2EE Lua is not in");
        stdfs::permissions(program, stdfs::perms::owner_all);
        Write(program.parent_path() / "iwd2ee" / "iwd2r" / "iwd2r_Boot.lua", "boot");
        Write(program.parent_path() / "iwd2ee" / "ieex_override" / "IEex.lua", "lua");

        mod = MakeZip({ { "IWD2EE-1/", "" }, { "IWD2EE-1/Setup-iwd2ee.exe", "never needed" }, { "IWD2EE-1/iwd2ee/iwd2ee.tp2", kPartList }, { "IWD2EE-1/iwd2ee/tra/English/a.tra", "@1 = ~x~\r\n" },
            { "IWD2EE-1/iwd2ee/ddrawfix/Shaders/one.glsl", "shader\r\n" } });
        weidu = MakeZip({ { "WeiDU/weidu", Read(FromUtf8(FAKE_WEIDU)), true, 0100755 }, { "WeiDU/README", "text" } });
        sources.mod.url = server.Url("/mod.zip");
        sources.mod.size = mod.size();
        sources.mod.sha256 = Sha256Of(mod);
        sources.modContent.clear();
        sources.weidu.url = server.Url("/weidu.zip");
        sources.weidu.size = weidu.size();
        sources.weidu.sha256 = Sha256Of(weidu);
#ifdef _WIN32
        // Windows starts only what is called .exe.
        weidu = MakeZip({ { "WeiDU/weidu.exe", Read(FromUtf8(FAKE_WEIDU)) } });
        sources.weidu.size = weidu.size();
        sources.weidu.sha256 = Sha256Of(weidu);
        sources.weiduProgram = "WeiDU/weidu.exe";
#else
        sources.weiduProgram = "WeiDU/weidu";
#endif
        server.Serve("/mod.zip", { mod });
        server.Serve("/weidu.zip", { weidu });
    }

    // The original must be the same after everything a test did.
    ~World()
    {
        SetVariable("FAKE_WEIDU", "");
        CHECK(Snapshot(game) == before);
    }

    std::unique_ptr<Launcher> Open()
    {
        auto launcher = std::make_unique<Launcher>(root, system);
        REQUIRE(launcher->Open().Good());
        launcher->SetBundledProgram(program);
        launcher->SetSources(sources);
        return launcher;
    }

    InstallRequest Request() const
    {
        InstallRequest request;
        request.game = Game::Iwd2ee;
        request.source = ToUtf8(game);
        request.allowMods = true;
        return request;
    }

    Result Install(const InstallRequest& request, const std::string& stopAt = {})
    {
        Job job;
        job.onChange = [&](const Progress& progress) {
            if (!stopAt.empty() && progress.doing.find(stopAt) != std::string::npos && (progress.total == 0 || progress.done > 0))
                job.Stop();
        };
        return Open()->Install(request, job);
    }

    stdfs::path Copy() const { return root / "games" / "iwd2ee"; }
    stdfs::path Staging() const { return root / "games" / "iwd2ee.new"; }
};

std::string Ini(const stdfs::path& folder, const char* section, const char* key)
{
    IniFile ini;
    REQUIRE(ini.Load(folder / "icewind2.ini"));
    return ini.Get(section, key).value_or("");
}

}

TEST_CASE("the choice of parts")
{
    std::vector<int> parts = RecommendedParts();
    CHECK(parts.size() == 43);
    CHECK(PutInOrder(parts).empty());
    CHECK(parts == RecommendedParts());
    parts = { 92, 53, 36, 0, 0 };
    CHECK(PutInOrder(parts).empty());
    CHECK(parts == std::vector<int> { 1000, 0, 36, 53, 92 });
    parts = { 6, 7 };
    CHECK_FALSE(PutInOrder(parts).empty());
    parts = { 52 };
    CHECK_FALSE(PutInOrder(parts).empty());
    parts = { 84 };
    CHECK_FALSE(PutInOrder(parts).empty());
    parts = { 12345 };
    CHECK_FALSE(PutInOrder(parts).empty());
    parts.clear();
    CHECK(PutInOrder(parts).empty());
    CHECK(parts == std::vector<int> { kIwd2eeCore });
}

TEST_CASE("the pinned downloads are complete")
{
    const Iwd2eeSources sources = PinnedSources();
    for (const Download* download : { &sources.mod, &sources.weidu }) {
        CHECK(StartsWithNoCase(download->url, "https://" + download->page + "/"));
        CHECK(download->size > 1000000);
        CHECK(download->sha256.size() == 64);
    }
}

TEST_CASE("DDrawFix leaves the copy's WeiDU.log, or WeiDU would fail to uninstall it")
{
    const std::string others = "// Log of Currently Installed WeiDU Mods\r\n~TWEAKS/TWEAKS.TP2~ #0 #2 // Two\r\n";
    World world;
    for (const char* name : { "DDRAWFIX.TP2", "SETUP-DDRAWFIX.TP2", "ddrawfix/ddrawfix.tp2" })
        CHECK(WithoutDdrawFix(others + "~" + name + "~ #0 #2 // DDrawFix") == others);
    Write(world.game / "WeiDU.log", "~DDRAWFIX.TP2~ #0 #2 // DDrawFix\r\n" + others);
    InstallRequest request = world.Request();
    request.allowMods = true;
    world.before = Snapshot(world.game);
    REQUIRE(world.Install(request).Good());
    const std::string log = Read(world.Copy() / "WeiDU.log");
    CHECK(log.compare(0, others.size(), others) == 0);
    CHECK(log.find("DDRAWFIX") == std::string::npos);
    CHECK(Snapshot(world.game) == world.before); // the player's own keeps it
}

TEST_CASE("the parts in a WeiDU.log")
{
    CHECK(PartsInWeiduLog("// Log\r\n~IWD2EE/IWD2EE.TP2~ #0 #1000 // Core\r\n~OTHER/OTHER.TP2~ #0 #5 // x\n// ~IWD2EE/IWD2EE.TP2~ #0 #7 // gone\n~iwd2ee/iwd2ee.tp2~ #0 #3") == std::vector<int> { 1000, 3 });
    CHECK(PartsInWeiduLog("~IWD2EE\\IWD2EE.TP2~ #0 #1000 // IWD2EE Core\r\n~IWD2EE\\IWD2EE.TP2~ #0 #96 // x\r\n") == std::vector<int> { 1000, 96 });
    CHECK(PartsInWeiduLog("").empty());
}

TEST_CASE("IWD2EE is installed on a copy of its own")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    const std::unique_ptr<Launcher> launcher = world.Open();
    CHECK(launcher->State(Game::Iwd2ee) == CopyState::Ready);
    CHECK(launcher->State(Game::Vanilla) == CopyState::None);
    CHECK(launcher->Parts() == RecommendedParts());
    CHECK(launcher->Played() == Game::Iwd2ee);
    CHECK(PartsInWeiduLog(Read(world.Copy() / "WeiDU.log")) == RecommendedParts());
    CHECK(HasIwd2ee(world.Copy()));
    CHECK(Read(world.Copy() / "iwd2.exe") == Read(world.game / "iwd2.exe") + "patched");
    CHECK(Ini(world.Copy(), "Alias", "HD0:") == "..\\iwd2ee\\");
    CHECK(stdfs::exists(world.Copy() / "mpsave"));
    // Saves of the game without IWD2EE stay where they are.
    CHECK_FALSE(stdfs::exists(world.Copy() / "mpsave" / "000000004-Mine"));
#ifndef _WIN32
    CHECK(Read(world.Copy() / "Shaders" / "one.glsl") == "shader\r\n");
#endif
    CHECK_FALSE(stdfs::exists(world.Staging()));
    CHECK_FALSE(stdfs::exists(world.root / "games" / "iwd2ee.new.files"));
    CHECK(world.server.Asked().size() == 2);

    Job job;
    REQUIRE(launcher->Play(job, Game::Iwd2ee).Good());
    CHECK(launcher->Last().game == Game::Iwd2ee);
    CHECK(FromGamePath(Trim(Read(FromUtf8(launcher->Last().log)).substr(6))) == world.Copy());
    CHECK(Read(launcher->PlayedVersion()->folder / "iwd2ee" / "iwd2r" / "iwd2r_Boot.lua") == "boot");
    std::string report;
    REQUIRE(launcher->SaveReport(report).Good());
    CHECK(Read(FromUtf8(report)).find("Game copy: IWD2EE, parts 1000 0 1") != std::string::npos);
    // A second time there is nothing to do.
    const auto all = Snapshot(world.Copy() / "override");
    REQUIRE(launcher->Install(world.Request(), job).Good());
    CHECK(Snapshot(world.Copy() / "override") == all);
}

TEST_CASE("both games, with the same settings")
{
    World world;
    InstallRequest request = world.Request();
    request.game = Game::Vanilla;
    REQUIRE(world.Install(request).Good());
    request = world.Request();
    request.settings.volumes[0] = 33;
    REQUIRE(world.Install(request).Good());
    const std::unique_ptr<Launcher> launcher = world.Open();
    CHECK(launcher->Ready(Game::Vanilla));
    CHECK(launcher->Ready(Game::Iwd2ee));
    CHECK_FALSE(HasIwd2ee(launcher->GameFolder()));
    Settings settings = launcher->CurrentSettings();
    settings.volumes[0] = 44;
    REQUIRE(launcher->SaveSettings(settings).Good());
    CHECK(Ini(launcher->GameFolder(), "Program Options", "Volume Music") == "44");
    CHECK(Ini(world.Copy(), "Program Options", "Volume Music") == "44");
    CHECK(Ini(launcher->GameFolder(), "Alias", "HD0:") == "..\\vanilla\\");
    CHECK(Ini(world.Copy(), "Alias", "HD0:") == "..\\iwd2ee\\");
    // IWD2EE first, until the player has played.
    CHECK(launcher->Played() == Game::Iwd2ee);
    Job job;
    REQUIRE(launcher->Play(job, Game::Vanilla).Good());
    CHECK(launcher->Played() == Game::Vanilla);
    REQUIRE(launcher->Play(job, Game::Iwd2ee).Good());
    CHECK(launcher->Played() == Game::Iwd2ee);
}

TEST_CASE("an iwd2r without IWD2EE says so")
{
    World world;
    const std::string with = Read(world.program);
    REQUIRE(world.Install(world.Request()).Good());
    SECTION("built without it")
    {
        Write(world.program, with.substr(0, with.size() - 5));
    }
    SECTION("its files are missing")
    {
        // Another version's folder, without them.
        stdfs::remove(world.program.parent_path() / "iwd2ee" / "iwd2r" / "iwd2r_Boot.lua");
        stdfs::remove(world.root / "versions" / OwnVersion().Text() / "iwd2ee" / "iwd2r" / "iwd2r_Boot.lua");
    }
    const std::unique_ptr<Launcher> launcher = world.Open();
    CHECK_FALSE(launcher->CanPlayIwd2ee());
    Job job;
    CHECK(launcher->Play(job, Game::Iwd2ee).code == Code::NoIwd2ee);
    CHECK(launcher->Last().started.empty());
    InstallRequest again = world.Request();
    again.again = true;
    CHECK(launcher->Install(again, job).code == Code::NoIwd2ee);
    CHECK(launcher->Ready(Game::Iwd2ee));
}

TEST_CASE("an installer that fails leaves no game, and a retry starts clean")
{
    World world;
    std::string sign;
    SECTION("one part fails")
    {
        SetVariable("FAKE_WEIDU", "fail");
        // Not what it skipped because of it.
        sign = "part 92. It said: ERROR: something";
    }
    SECTION("one part is left out without a word")
    {
        SetVariable("FAKE_WEIDU", "short");
        sign = "part 92";
    }
    SECTION("it only ends with an error")
    {
        SetVariable("FAKE_WEIDU", "code");
        sign = "(5)";
    }
    const Result result = world.Install(world.Request());
    CHECK(result.code == Code::InstallFailed);
    INFO(result.message);
    CHECK(result.message.find(sign) != std::string::npos);
    CHECK_FALSE(stdfs::exists(world.Copy()));
    CHECK(world.Open()->State(Game::Iwd2ee) == CopyState::Unfinished);
    Job job;
    CHECK(world.Open()->Play(job, Game::Iwd2ee).code == Code::NotInstalled);
    Write(world.Staging() / "override" / "rubbish.2da", "from before");

    SetVariable("FAKE_WEIDU", "");
    REQUIRE(world.Install(world.Request()).Good());
    CHECK_FALSE(stdfs::exists(world.Copy() / "override" / "rubbish.2da"));
    CHECK(Read(world.Copy() / "iwd2.exe") == Read(world.game / "iwd2.exe") + "patched");
    CHECK(world.server.Asked().size() == 2);
}

TEST_CASE("the installation can be stopped anywhere and goes on")
{
    World world;
    for (const char* at : { "Checking your game", "Downloading WeiDU", "Downloading the Enhanced Edition", "Copying the game", "Unpacking the Enhanced Edition", "Installing the Enhanced Edition", "Finishing" }) {
        INFO(at);
        CHECK(world.Install(world.Request(), at).code == Code::Stopped);
        CHECK_FALSE(stdfs::exists(world.Copy()));
    }
    REQUIRE(world.Install(world.Request()).Good());
    CHECK(PartsInWeiduLog(Read(world.Copy() / "WeiDU.log")) == RecommendedParts());
}

TEST_CASE("a stop ends WeiDU and what it started")
{
    World world;
    SetVariable("FAKE_WEIDU", "hang");
    const auto start = std::chrono::steady_clock::now();
    CHECK(world.Install(world.Request(), "Installing the Enhanced Edition").code == Code::Stopped);
    CHECK(std::chrono::steady_clock::now() - start < std::chrono::seconds(15));
#ifndef _WIN32
    const int child = std::atoi(Read(world.Staging() / "child.txt").c_str());
    if (child > 0) {
        // The system may take a moment to clear it away.
        for (int i = 0; i < 50 && ::kill(child, 0) == 0; ++i)
            std::this_thread::sleep_for(std::chrono::milliseconds(20));
        CHECK(::kill(child, 0) != 0);
    }
#endif
}

TEST_CASE("the installer's bar goes evenly and knows the time")
{
    const std::vector<int> parts = RecommendedParts();
    const auto at = [&](int part) { return static_cast<size_t>(std::find(parts.begin(), parts.end(), part) - parts.begin()); };
    PartClock clock(parts);
    CHECK(clock.Done(0) == 0);
    CHECK(clock.Left(0) > 240);

    // As fast as the PC it was measured on: the core takes 46 seconds.
    clock.Begin(0, 100);
    CHECK(clock.Done(123) > 0.07);
    CHECK(clock.Done(123) < 0.10);
    const double left = clock.Left(123);
    CHECK(left > 230);
    CHECK(left < 280);

    // A part that takes far too long: on it goes, never back and never done.
    double before = 0;
    for (int second = 123; second < 1100; ++second) {
        const double now = clock.Done(second);
        CHECK(now >= before);
        before = now;
    }
    CHECK(before < 0.19);
    CHECK(clock.Left(1100) > 1000);

    // A PC half as fast says so after a few parts.
    PartClock slow(parts);
    slow.Begin(0, 0);
    slow.Begin(1, 92);
    slow.Begin(at(2), 128);
    slow.Begin(at(4), 218);
    CHECK(slow.Left(218) > 240);
    slow.Begin(parts.size() - 1, 536);
    CHECK(slow.Done(536) > 0.99);
    CHECK(slow.Left(536) < 2);
    slow.Begin(parts.size(), 540); // one too many is nothing
    CHECK(slow.Done(541) <= 1);

    // An unknown part counts too.
    PartClock odd({ 1000, 12345 });
    odd.Begin(1, 5);
    CHECK(odd.Done(6) < 1);
}

TEST_CASE("the player sees what the installer does")
{
    World world;
    const int language = GENERATE(0, 1, 2);
    std::string text = Read(world.game / "dialog.tlk");
    text[8] = static_cast<char>(language);
    Write(world.game / "dialog.tlk", text);
    world.before = Snapshot(world.game);
    SetVariable("FAKE_WEIDU", "slow");
    Job job;
    std::string seen;
    std::atomic<bool> ended { false };
    std::thread watcher([&] {
        while (!ended) {
            const Progress now = job.Now();
            if (now.doing == "Installing the Enhanced Edition" && now.file.rfind("Part 3 ", 0) == 0 && now.left > 0)
                seen = now.file;
            std::this_thread::sleep_for(std::chrono::milliseconds(20));
        }
    });
    const Result result = world.Open()->Install(world.Request(), job);
    ended = true;
    watcher.join();
    REQUIRE(result.Good());
    const std::string log = Read(world.Copy() / "WeiDU.log");
    if (language == 1) {
        CHECK(log.find(" #3 #1000 ") != std::string::npos);
        CHECK(seen == "Part 3 of 43: Partie num\xC3\xA9ro 1");
    } else {
        CHECK(log.find(" #0 #1000 ") != std::string::npos);
        CHECK(seen == "Part 3 of 43: Part 1");
    }
}

TEST_CASE("no network, and later without it")
{
    World world;
    world.sources.mod.url = "http://127.0.0.1:1/mod.zip";
    CHECK(world.Install(world.Request()).code == Code::NoNetwork);
    // The long copy hasn't begun.
    CHECK_FALSE(stdfs::exists(world.Staging()));
    // The player fetches the file himself.
    Write(world.root / "downloads" / world.sources.mod.file, world.mod);
    CHECK(world.Install(world.Request()).Good());
}

TEST_CASE("changed downloads are never run")
{
    World world;
    SECTION("WeiDU")
    {
        world.weidu[world.weidu.size() / 2] ^= 1;
        world.server.Serve("/weidu.zip", { world.weidu });
    }
    SECTION("the mod")
    {
        world.mod[100] ^= 1;
        world.server.Serve("/mod.zip", { world.mod });
    }
    CHECK(world.Install(world.Request()).code == Code::Refused);
    CHECK_FALSE(stdfs::exists(world.root / "downloads" / "weidu"));
    CHECK_FALSE(stdfs::exists(world.Staging()));
}

namespace {

std::string ContentOf(const std::string& zip)
{
    TempFolder temp;
    Write(temp.Path() / "a.zip", zip);
    Job job;
    std::string hash;
    REQUIRE(ModContent(temp.Path() / "a.zip", job, hash).Good());
    return hash;
}

// The files of the test's mod in another order, stored instead of
// packed, under another top folder.
std::vector<ZipFile> OtherPacking()
{
    return { { "Other/iwd2ee/ddrawfix/Shaders/one.glsl", "shader\r\n", false }, { "Other/iwd2ee/tra/English/a.tra", "@1 = ~x~\r\n", false }, { "Other/iwd2ee/iwd2ee.tp2", kPartList, false } };
}

}

TEST_CASE("the mod's files packed in another way are accepted")
{
    World world;
    world.sources.modContent = ContentOf(world.mod);
    std::vector<ZipFile> files = OtherPacking();
    SECTION("larger") { }
    SECTION("smaller")
    {
        for (ZipFile& file : files)
            file.pack = true;
    }
    const std::string other = MakeZip(files);
    REQUIRE(other != world.mod);
    REQUIRE(ContentOf(other) == world.sources.modContent);
    world.server.Serve("/mod.zip", { other });
    REQUIRE(world.Install(world.Request()).Good());
    CHECK(Read(world.root / "downloads" / FromUtf8(world.sources.mod.file)) == other);
    // It serves again without the network.
    world.server.Serve("/mod.zip", { "", 404 });
    Job job;
    CHECK(FetchIwd2ee(world.sources, world.root / "downloads", world.system, job).Good());
}

TEST_CASE("a repacked archive with any other file is refused before anything is run")
{
    World world;
    world.sources.modContent = ContentOf(world.mod);
    std::vector<ZipFile> files = OtherPacking();
    SECTION("changed")
    {
        files[0].data[0] = 'S';
    }
    SECTION("only its line ends changed")
    {
        files[1].data = "@1 = ~x~\n";
    }
    SECTION("one more")
    {
        files.push_back({ "Other/iwd2ee/new.exe", "x" });
    }
    SECTION("one missing")
    {
        files.erase(files.begin());
    }
    SECTION("renamed")
    {
        files[0].name = "Other/iwd2ee/ddrawfix/Shaders/two.glsl";
    }
    SECTION("one twice")
    {
        files.push_back({ "Second/iwd2ee/iwd2ee.tp2", kPartList });
    }
    world.server.Serve("/mod.zip", { MakeZip(files) });
    CHECK(world.Install(world.Request()).code == Code::Refused);
    CHECK_FALSE(stdfs::exists(world.root / "downloads" / FromUtf8(world.sources.mod.file)));
    CHECK_FALSE(stdfs::exists(world.root / "downloads" / "weidu"));
    CHECK_FALSE(stdfs::exists(world.Staging()));
    Job job;
    CHECK(FetchIwd2ee(world.sources, world.root / "downloads", world.system, job).code == Code::Refused);
}

TEST_CASE("a mod archive that leads outside is refused")
{
    World world;
    world.mod = MakeZip({ { "IWD2EE-1/iwd2ee/iwd2ee.tp2", kPartList }, { "IWD2EE-1/iwd2ee/../../../evil", "x" } });
    world.sources.mod.size = world.mod.size();
    world.sources.mod.sha256 = Sha256Of(world.mod);
    world.server.Serve("/mod.zip", { world.mod });
    CHECK(world.Install(world.Request()).code == Code::Refused);
    CHECK_FALSE(stdfs::exists(world.Copy()));
}

TEST_CASE("IWD2EE needs more room than the copy")
{
    World world;
    world.system.room = 600u * 1000u * 1000u;
    const Result result = world.Install(world.Request());
    CHECK(result.code == Code::NoSpace);
    CHECK_FALSE(stdfs::exists(world.Copy()));
}

TEST_CASE("a disk that fills up while the installer works is named")
{
    World world;
    struct Filling : FakeSystem {
        int asked = 0;
        uint64_t FreeSpace(const stdfs::path&) override { return ++asked <= 3 ? room : 1000; }
    } filling;
    SetVariable("FAKE_WEIDU", "fail");
    Launcher launcher(world.root, filling);
    REQUIRE(launcher.Open().Good());
    launcher.SetBundledProgram(world.program);
    launcher.SetSources(world.sources);
    Job job;
    CHECK(launcher.Install(world.Request(), job).code == Code::NoSpace);
}

TEST_CASE("installing again keeps saves, characters and settings")
{
    World world;
    InstallRequest request = world.Request();
    REQUIRE(world.Install(request).Good());
    Write(world.Copy() / "mpsave" / "000000005-Later" / "ICEWIND2.GAM", "later");
    Write(world.Copy() / "Characters" / "NEW.CHR", "new");
    stdfs::remove(world.Copy() / "Characters" / "ARIA.CHR");
    Write(world.Copy() / "override" / "part1000.2da", "damaged");
    request.parts = { 1000, 36, 53 };
    // Other parts are a decision of their own.
    CHECK_FALSE(world.Install(request).Good());
    request.again = true;
    SECTION("at once")
    {
    }
    SECTION("after a failure the old one is still there")
    {
        SetVariable("FAKE_WEIDU", "fail");
        CHECK(world.Install(request).code == Code::InstallFailed);
        CHECK(world.Open()->Ready(Game::Iwd2ee));
        CHECK(Read(world.Copy() / "mpsave" / "000000005-Later" / "ICEWIND2.GAM") == "later");
        SetVariable("FAKE_WEIDU", "");
    }
    REQUIRE(world.Install(request).Good());
    CHECK(Read(world.Copy() / "mpsave" / "000000005-Later" / "ICEWIND2.GAM") == "later");
    CHECK(Read(world.Copy() / "Characters" / "NEW.CHR") == "new");
    CHECK_FALSE(stdfs::exists(world.Copy() / "Characters" / "ARIA.CHR"));
    CHECK(Read(world.Copy() / "override" / "part1000.2da") == "part 1000");
    CHECK(PartsInWeiduLog(Read(world.Copy() / "WeiDU.log")) == std::vector<int> { 1000, 36, 53 });
    CHECK_FALSE(stdfs::exists(world.root / "games" / "iwd2ee.old"));
    CHECK(world.server.Asked().size() == 2);
}

TEST_CASE("a newer Enhanced Edition is noticed and replaces the old one")
{
    World world;
    InstallRequest request = world.Request();
    request.parts = { 1000, 36 };
    world.sources.revision = kFirstRevision;
    REQUIRE(world.Install(request).Good());
    CHECK_FALSE(world.Open()->Iwd2eeIsOld());
    // Copies made before they remembered it are of the first one.
    std::string state = Read(world.root / "state.json");
    const size_t at = state.find("\"revision\"");
    REQUIRE(at != std::string::npos);
    state.replace(at, 10, "\"unknown\"");
    Write(world.root / "state.json", state);
    CHECK_FALSE(world.Open()->Iwd2eeIsOld());

    world.sources.revision = "newer";
    CHECK(world.Open()->Iwd2eeIsOld());
    Write(world.Copy() / "mpsave" / "000000005-Later" / "ICEWIND2.GAM", "later");
    request.again = true;
    REQUIRE(world.Install(request).Good());
    CHECK_FALSE(world.Open()->Iwd2eeIsOld());
    CHECK(world.Open()->Parts() == request.parts);
    CHECK(Read(world.Copy() / "mpsave" / "000000005-Later" / "ICEWIND2.GAM") == "later");
}

TEST_CASE("an end in the middle of the last step is made up for")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    // As if the power went between the state and the names.
    std::string state = Read(world.root / "state.json");
    std::optional<Json> json = Json::Parse(state);
    REQUIRE(json);
    Json games = (*json)["games"];
    Json fresh = Json::Object();
    fresh.Set("vanilla", games["vanilla"]);
    Json staging = games["iwd2ee"];
    fresh.Set("iwd2ee.new", staging.Set("stage", "finished"));
    json->Set("games", fresh);
    SECTION("before the first one")
    {
        stdfs::rename(world.Copy(), world.Staging());
        stdfs::rename(world.root / "games" / "iwd2ee.files", world.root / "games" / "iwd2ee.new.files");
    }
    SECTION("with the old one moved away")
    {
        stdfs::rename(world.Copy(), world.Staging());
        Write(world.root / "games" / "iwd2ee.old" / "CHITIN.KEY", "old");
    }
    SECTION("after both")
    {
    }
    Write(world.root / "state.json", json->Write());
    const std::unique_ptr<Launcher> launcher = world.Open();
    CHECK(launcher->Ready(Game::Iwd2ee));
    CHECK(launcher->Parts() == RecommendedParts());
    CHECK_FALSE(stdfs::exists(world.Staging()));
    CHECK_FALSE(stdfs::exists(world.root / "games" / "iwd2ee.old"));
    Job job;
    CHECK(launcher->Play(job, Game::Iwd2ee).Good());
}

TEST_CASE("repair of an installed IWD2EE")
{
    World world;
    REQUIRE(world.Install(world.Request()).Good());
    const std::unique_ptr<Launcher> launcher = world.Open();
    Job job;
    RepairReport report;
    REQUIRE(launcher->Repair(job, report, Game::Iwd2ee).Good());
    CHECK(report.repaired.empty());
    CHECK(report.checked > 40);
    // Windows keeps the name of this folder as the game has it.
#ifdef _WIN32
    const std::string folder = "Override/";
#else
    const std::string folder = "override/";
#endif
    // What the installer left alone comes from the original.
    Write(world.Copy() / "Data" / "2DA.bif", "damaged");
    Write(world.Copy() / "override" / "20Emma.STO", "damaged");
    REQUIRE(launcher->Repair(job, report, Game::Iwd2ee).Good());
    CHECK(report.repaired == std::vector<std::string> { "Data/2DA.bif", folder + "20Emma.STO" });
    CHECK(Read(world.Copy() / "override" / "20Emma.STO") == "store");
    // The rest only from the installer.
    Write(world.Copy() / "override" / "part1000.2da", "damaged");
    const Result result = launcher->Repair(job, report, Game::Iwd2ee);
    CHECK(result.code == Code::Damaged);
    CHECK(result.message.find("Install the Enhanced Edition again") != std::string::npos);
    CHECK(report.lost == std::vector<std::string> { folder + "part1000.2da" });
}

TEST_CASE("an install that has IWD2EE is copied as it is")
{
    World world;
    Write(world.game / "Override" / "M__IEex.lua", "-- the mod's own");
    Write(world.game / "WeiDU.log", "~IWD2EE/IWD2EE.TP2~ #0 #1000 // Core\n");
    world.before = Snapshot(world.game);
    InstallRequest request = world.Request();
    request.withSaves = true;
    // Not for the original game.
    request.game = Game::Vanilla;
    CHECK(world.Install(request).code == Code::HasIwd2ee);
    request.game = Game::Iwd2ee;
    REQUIRE(world.Install(request).Good());
    CHECK(world.server.Asked().empty());
    CHECK(HasIwd2ee(world.Copy()));
    CHECK(Read(world.Copy() / "mpsave" / "000000004-Mine" / "ICEWIND2.GAM") == "save");
    CHECK_FALSE(stdfs::exists(world.Copy() / "iwd2.exe"));
    const std::unique_ptr<Launcher> launcher = world.Open();
    CHECK(launcher->Parts().empty());
    Job job;
    RepairReport report;
    CHECK(launcher->Play(job, Game::Iwd2ee).Good());
    Write(world.Copy() / "Override" / "M__IEex.lua", "damaged");
    REQUIRE(launcher->Repair(job, report, Game::Iwd2ee).Good());
    CHECK(report.repaired.size() == 1);
}

TEST_CASE("every part has a name, and every group its question, before anything is downloaded")
{
    std::map<int, std::string> questions;
    for (const Iwd2eePart& part : kIwd2eeParts) {
        INFO(part.number);
        CHECK_FALSE(std::string(part.name).empty());
        CHECK(std::string(part.question).empty() == (part.group == 0));
        CHECK(questions.emplace(part.group, part.question).first->second == part.question);
    }
}

TEST_CASE("a program's arguments arrive as they were given")
{
    World world;
    ProcessRequest request;
    request.program = FromUtf8(FAKE_WEIDU);
    request.folder = world.temp.Path();
    request.log = world.temp.Path() / "log.txt";
    request.arguments = { "a b", "say \"hi\"", "back\\", "with space\\", "" };
    SetVariable("FAKE_WEIDU", "arguments");
    CHECK(RunProcess(request).exitCode == 0);
    CHECK(Read(request.log).find("<a b><say \"hi\"><back\\><with space\\><>") != std::string::npos);
}

TEST_CASE("the unattended run of both games")
{
    World world;
    const auto run = [&](const std::string& answers) {
        const std::string common = "\"folder\": \"" + ToUtf8Generic(world.root) + "\", \"game\": \"" + ToUtf8Generic(world.game) + "\", \"program\": \"" + ToUtf8Generic(world.program) + "\", \"allow_mods\": true, \"test\": { \"iwd2ee\": { \"url\": \"" + world.sources.mod.url + "\", \"size\": "
            + std::to_string(world.sources.mod.size) + ", \"sha256\": \"" + world.sources.mod.sha256 + "\", \"folder\": \"IWD2EE-1/\" }, \"weidu\": { \"url\": \"" + world.sources.weidu.url + "\", \"size\": " + std::to_string(world.sources.weidu.size) + ", \"sha256\": \"" + world.sources.weidu.sha256
            + "\", \"program\": \"" + world.sources.weiduProgram + "\" } }";
        Write(world.temp.Path() / "answers.json", "{ " + answers + ", " + common + " }");
        const std::string command = std::string("\"") + LAUNCHER_PROGRAM + "\" --unattended \"" + *ToGamePath(world.temp.Path() / "answers.json") + "\" > \"" + *ToGamePath(world.temp.Path() / "out.txt") + "\"";
#ifdef _WIN32
        const int status = std::system(("\"" + command + "\"").c_str());
#else
        const int status = std::system(command.c_str());
#endif
        return std::make_pair(status == 0, Read(world.temp.Path() / "out.txt"));
    };
    auto result = run("\"do\": [\"install\", \"play\", \"repair\"], \"play\": \"both\", \"parts\": [0, 36, 52]");
    INFO(result.second);
    CHECK(result.first);
    CHECK(result.second.find("Installing the Enhanced Edition") != std::string::npos);
    CHECK(PartsInWeiduLog(Read(world.Copy() / "WeiDU.log")) == std::vector<int> { 1000, 0, 36, 52 });
    CHECK(stdfs::exists(world.root / "games" / "vanilla" / "CHITIN.KEY"));
    result = run("\"do\": [\"parts\"]");
    CHECK(result.second.find("part: 81 Increase it to 40 (Increase the level cap)") != std::string::npos);
    result = run("\"do\": [\"install\"], \"play\": \"bg2\"");
    CHECK(result.second.find("result: bad-answers") != std::string::npos);
    result = run("\"do\": [\"install\"], \"play\": \"iwd2ee\", \"again\": true, \"parts\": [6, 7]");
    CHECK(result.second.find("result: bad-answers") != std::string::npos);
}
