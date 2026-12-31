#include "launcher/core/handover.h"
#include "launcher/core/launcher.h"
#include "launcher/core/save_format.h"
#include "launcher/core/sha256.h"
#include "launcher/tests/fake_game.h"
#include "launcher/tests/fake_key.h"
#include "launcher/tests/fake_server.h"
#include "launcher/tests/fake_zip.h"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include <algorithm>
#include <chrono>
#include <thread>

#ifndef _WIN32
#include <sys/wait.h>
#include <unistd.h>
#endif

using namespace launcher;
using namespace launcher_tests;

namespace {

// The version this was built as, whichever it is.
const std::string kOwn = OwnVersion().Text();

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

constexpr char kSystem[] = "test-x64";

// A release as tools/release_pack.py makes one.
struct FakeRelease {
    std::string version;
    std::string oldestLauncher = "0.0.1";
    int saveFormat = kSaveFormat;
    int format = 1;
    std::string system = kSystem;
    std::map<std::string, std::string> files;
    std::map<std::string, std::string> listed; // the same, unless a test lies

    explicit FakeRelease(const std::string& number)
        : version(number)
    {
        // The program must run and still be another file than the others.
        files[kProgramName] = Read(FromUtf8(FAKE_PROGRAM)) + "version " + number;
        files[kLauncherName] = "launcher " + number;
        files["iwd2ee/iwd2r/iwd2r_Boot.lua"] = "boot " + number;
        files["LICENSE.md"] = "terms";
        listed = files;
    }

    // Only the launcher lies at the top of the archive.
    static std::string InArchive(const std::string& name) { return name == kLauncherName ? name : "program/" + name; }

    std::string Name() const { return "iwd2r-" + version + "-test.zip"; }
    std::string Archive() const
    {
        std::vector<ZipFile> list;
        for (const auto& file : files)
            list.push_back({ InArchive(file.first), file.second });
        return MakeZip(list);
    }
    std::string List() const
    {
        const auto entry = [](const std::string& name, const std::string& data) {
            return Json::Object().Set("name", name).Set("size", static_cast<uint64_t>(data.size())).Set("sha256", Sha256Of(data));
        };
        Json names = Json::List();
        for (const auto& file : listed)
            names.Append(entry(InArchive(file.first), file.second));
        Json notes = Json::List();
        notes.Append("Something is better in " + version);
        Json json = Json::Object();
        json.Set("what", "iwd2r release").Set("format", format).Set("version", version).Set("launcher", oldestLauncher);
        json.Set("save_format", saveFormat).Set("notes", notes);
        json.Set("systems", Json::Object().Set(system, Json::Object().Set("archive", entry(Name(), Archive())).Set("files", names)));
        return json.Write();
    }
};

struct World {
    TempFolder temp;
    FakeServer server;
    FakeSystem system;
    Key key { 7 };
    stdfs::path root = temp.Path() / "iwd2r";
    std::unique_ptr<Launcher> launcher;
    ReleaseSource source;

    World()
    {
        SetEnd("");
        source.page = "example.org/iwd2r";
        source.url = server.Url("/releases");
        source.key = key.Public();
        source.system = kSystem;
        MakeGame(temp.Path() / "game");
        // As the player unpacked it.
        Write(temp.Path() / "bundle" / kProgramName, Read(FromUtf8(FAKE_PROGRAM)));
        MakeStartable(temp.Path() / "bundle" / kProgramName);
        Open();
        InstallRequest request;
        request.source = ToUtf8(temp.Path() / "game");
        request.allowMods = true;
        request.withSaves = true;
        Job job;
        REQUIRE(launcher->Install(request, job).Good());
        REQUIRE(Played() == OwnVersion().Text());
    }
    ~World() { SetEnd(""); }

    static void MakeStartable(const stdfs::path& path) { stdfs::permissions(path, stdfs::perms::owner_all); }

    void Open()
    {
        launcher.reset();
        launcher = std::make_unique<Launcher>(root, system);
        REQUIRE(launcher->Open().Good());
        launcher->SetBundledProgram(temp.Path() / "bundle" / kProgramName);
        launcher->SetReleases(source);
    }

    // GitHub's way: "latest" leads to the version, that one to a store.
    void Publish(const FakeRelease& release, const std::string& text)
    {
        const std::string store = "/store/" + release.version + "/";
        server.Serve(std::string("/releases/latest/download/") + kReleaseList, { "", 302, true, true, -1, 1000, 0, store + "list" });
        server.Serve(store + "list", { text });
        server.Serve("/releases/download/v" + release.version + "/" + release.Name(), { "", 302, true, true, -1, 1000, 0, store + "zip" });
        server.Serve(store + "zip", { release.Archive() });
    }
    void Publish(const FakeRelease& release) { Publish(release, key.Sign(release.List())); }

    Result Look(Release& release)
    {
        Job job;
        return launcher->LookForUpdate(job, release);
    }
    Result Look()
    {
        Release release;
        return Look(release);
    }
    Result Update()
    {
        Job job;
        return Update(job);
    }
    Result Update(Job& job)
    {
        Release release;
        if (const Result result = Look(release); !result.Good())
            return result;
        return launcher->Update(release, job);
    }
    Result Play()
    {
        Job job;
        return launcher->Play(job);
    }
    std::string Played() const
    {
        const std::optional<InstalledVersion> version = launcher->PlayedVersion();
        return version ? version->version.Text() : "";
    }
    std::string Other() const
    {
        const std::optional<InstalledVersion> version = launcher->OtherVersion();
        return version ? version->version.Text() : "";
    }
    std::vector<std::string> Folders() const { return ListNames(root / "versions"); }
};

}

TEST_CASE("an update is offered, installed beside the old version and played")
{
    World world;
    world.Publish(FakeRelease("1.0.0"));
    const auto games = Snapshot(world.launcher->GameFolder());
    Release release;
    REQUIRE(world.Look(release).Good());
    CHECK(release.version.Text() == "1.0.0");
    CHECK(release.notes == std::vector<std::string> { "Something is better in 1.0.0" });
    // Looking changes nothing.
    CHECK(world.Folders() == std::vector<std::string> { kOwn });
    CHECK(world.Played() == kOwn);

    Job job;
    REQUIRE(world.launcher->Update(release, job).Good());
    CHECK(world.Played() == "1.0.0");
    CHECK(world.Other() == kOwn);
    CHECK(world.Folders() == std::vector<std::string> { kOwn, "1.0.0" });
    CHECK(ListNames(world.root / "downloads").empty());
    CHECK(Read(world.root / "versions" / "1.0.0" / "iwd2ee" / "iwd2r" / "iwd2r_Boot.lua") == "boot 1.0.0");
    // Saves, characters and settings are outside of it.
    CHECK(Snapshot(world.launcher->GameFolder()) == games);
    REQUIRE(world.Play().Good());
    CHECK(world.Look().code == Code::NoUpdate);
    // The program that came with the launcher doesn't push itself in again.
    world.Open();
    REQUIRE(world.Play().Good());
    CHECK(world.Played() == "1.0.0");
}

TEST_CASE("before the first installation only a version newer than the launcher is offered")
{
    World world;
    Launcher fresh(world.temp.Path() / "nothing yet", world.system);
    REQUIRE(fresh.Open().Good());
    fresh.SetReleases(world.source);
    Job job;
    Release release;
    for (const std::string& version : { std::string("0.0.9"), kOwn }) {
        INFO(version);
        world.Publish(FakeRelease(version));
        CHECK(fresh.LookForUpdate(job, release).code == Code::NoUpdate);
    }
    world.Publish(FakeRelease("1.0.0"));
    CHECK(fresh.LookForUpdate(job, release).Good());
}

TEST_CASE("looking for an update says nothing about the player")
{
    World world;
    world.Publish(FakeRelease("1.0.0"));
    REQUIRE(world.Look().Good());
    const std::string head = world.server.LastHead();
    std::string left;
    for (size_t pos = 0; pos < head.size();) {
        const size_t end = std::min(head.find('\n', pos), head.size());
        const std::string line = Trim(head.substr(pos, end - pos));
        pos = end + 1;
        // The least any program must say.
        if (!line.empty() && !StartsWithNoCase(line, "GET /store/1.0.0/list ") && !StartsWithNoCase(line, "Host: 127.0.0.1") && !EqualsNoCase(line, "User-Agent: game-launcher") && !EqualsNoCase(line, "Accept: */*") && !StartsWithNoCase(line, "Connection:"))
            left += line + "\n";
    }
    CHECK(left.empty());
}

TEST_CASE("without a key nothing is asked")
{
    World world;
    world.source.key.clear();
    world.Open();
    world.Publish(FakeRelease("1.0.0"));
    const Result result = world.Look();
    CHECK(result.code == Code::NoUpdate);
    CHECK(result.message == "Updates come with the first release.");
    CHECK(world.server.Asked().empty());
    CHECK(world.Play().Good());
}

TEST_CASE("only a list signed with our key is read")
{
    World world;
    const FakeRelease release("1.0.0");
    const std::string list = release.List();
    std::string text = world.key.Sign(list);
    SECTION("no signature") { text = list; }
    SECTION("empty") { text.clear(); }
    SECTION("someone else's key") { text = Key(8).Sign(list); }
    SECTION("one letter changed")
    {
        text[text.find("better")] = 'B';
    }
    SECTION("something behind it") { text += " "; }
    SECTION("a signature of another list")
    {
        const std::string other = world.key.Sign(FakeRelease("0.9.0").List());
        text = other.substr(0, other.find('\n') + 1) + list;
    }
    SECTION("cut short") { text.resize(60); }
    world.Publish(release, text);
    CHECK(world.Look().code == Code::Refused);
    // Nor when someone hands it over directly.
    Release forged;
    forged.version = *Version::Parse("1.0.0");
    forged.text = text;
    Job job;
    CHECK(world.launcher->Update(forged, job).code == Code::Refused);
    CHECK(world.Folders() == std::vector<std::string> { kOwn });
    CHECK(world.Play().Good());
}

TEST_CASE("a list signed with OpenSSL, as the release tool does it, is read")
{
    // The key was thrown away.
    ReleaseSource source;
    source.system = kSystem;
    source.key = "4b0bc5c6ee70fe7490bf25a8124167dc3086e282b653d2adde7e5addf74714bb";
    const std::string text = "iwd2r-signature-1 "
                             "c3b3ccb353c540b5ebab4666b844a0e57de5db6351af9f6017bacc9e995d576303ee03c7e8ca8014e5b7138435bb6edc348079693e678c8e1e62a7a54957790c\n"
                             R"({ "what": "iwd2r release", "format": 1, "version": "9.9.9", "launcher": "0.0.1", "save_format": 3, "notes": [],
  "systems": { "test-x64": { "archive": { "name": "a.zip", "size": 1, "sha256": "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881" },
    "files": [ { "name": "iwd2r", "size": 1, "sha256": "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881" }, { "name": "iwd2r.exe", "size": 1, "sha256": "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881" }, { "name": "Icewind Dale II Resurrected", "size": 1, "sha256": "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881" }, { "name": "Icewind Dale II Resurrected.exe", "size": 1, "sha256": "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881" } ] } } }
)";
    Release release;
    REQUIRE(ReadRelease(text, source, release).Good());
    CHECK(release.version.Text() == "9.9.9");
    CHECK(release.saveFormat == 3);
    CHECK(release.files.size() == 4);
    source.key[0] = 'f';
    CHECK(ReadRelease(text, source, release).code == Code::Refused);
}

TEST_CASE("a signed list that makes no sense is refused")
{
    World world;
    FakeRelease release("1.0.0");
    SECTION("a file that leads outside") { release.listed["../evil"] = "x"; }
    SECTION("no game program") { release.listed.erase(kProgramName); }
    SECTION("two names that are one on Windows") { release.listed["license.MD"] = "x"; }
    world.Publish(release);
    CHECK(world.Look().code == Code::Refused);
}

TEST_CASE("an archive that isn't what was signed is never used")
{
    World world;
    FakeRelease release("1.0.0");
    std::string archive = release.Archive();
    const std::string signedList = world.key.Sign(release.List());
    SECTION("one byte changed in the archive")
    {
        world.Publish(release);
        archive[archive.size() / 2] ^= 1;
        world.server.Serve("/store/1.0.0/zip", { archive });
    }
    SECTION("cut short")
    {
        world.Publish(release);
        archive.resize(archive.size() / 2);
        world.server.Serve("/store/1.0.0/zip", { archive });
    }
    SECTION("a file in it differs from the list")
    {
        release.listed["LICENSE.md"] = "Terms";
        world.Publish(release);
    }
    SECTION("a file is missing in it")
    {
        release.files.erase("LICENSE.md");
        world.Publish(release);
    }
    SECTION("a file too many")
    {
        release.files["extra.dll"] = "x";
        world.Publish(release);
    }
    const Result result = world.Update();
    CHECK_FALSE(result.Good());
    CHECK(world.Played() == kOwn);
    CHECK(world.Folders() == std::vector<std::string> { kOwn });
    CHECK(world.Play().Good());
}

TEST_CASE("an older version is never offered, also when it is signed")
{
    World world;
    world.Publish(FakeRelease("1.1.0"));
    REQUIRE(world.Update().Good());
    for (const std::string& number : { std::string("1.0.9"), kOwn, std::string("1.1.0") }) {
        const FakeRelease release(number);
        world.Publish(release);
        CHECK(world.Look().code == Code::NoUpdate);
        Release read;
        REQUIRE(ReadRelease(world.key.Sign(release.List()), world.source, read).Good());
        Job job;
        CHECK(world.launcher->Update(read, job).code == Code::NoUpdate);
    }
    // Also not while an older one is played.
    Job job;
    REQUIRE(world.launcher->SwitchVersion(job).Good());
    CHECK(world.Played() == kOwn);
    world.Publish(FakeRelease("1.0.9"));
    CHECK(world.Look().code == Code::NoUpdate);
    CHECK(world.Played() == kOwn);
}

TEST_CASE("play works without a network, and the failed look says so")
{
    World world;
    SECTION("nobody answers") { world.source.url = "http://127.0.0.1:9/releases"; }
    SECTION("the server is in trouble") { world.server.Serve(std::string("/releases/latest/download/") + kReleaseList, { "", 503 }); }
    SECTION("the connection breaks off")
    {
        const FakeRelease release("1.0.0");
        world.Publish(release);
        world.server.Serve("/store/1.0.0/list", { world.key.Sign(release.List()), 200, true, true, 100 });
    }
    world.launcher->SetReleases(world.source);
    CHECK(world.Look().code == Code::NoNetwork);
    CHECK(world.Play().Good());
}

TEST_CASE("before the first release the look finds nothing and that is no trouble")
{
    World world;
    world.server.Serve(std::string("/releases/latest/download/") + kReleaseList, { "", 404 });
    CHECK(world.Look().code == Code::NoUpdate);
    CHECK(world.Play().Good());
}

TEST_CASE("play doesn't wait for the look")
{
    World world;
    const FakeRelease release("1.0.0");
    world.Publish(release);
    // Slow enough to be busy all the time.
    world.server.Serve("/store/1.0.0/list", { world.key.Sign(release.List()) + std::string(3000000, ' '), 200, true, true, -1, 1000, 100 });
    Job look;
    std::thread thread([&] {
        Release found;
        CHECK(world.launcher->LookForUpdate(look, found).code == Code::Stopped);
    });
    std::this_thread::sleep_for(std::chrono::milliseconds(200));
    CHECK(world.Play().Good());
    look.Stop();
    thread.join();
}

TEST_CASE("the end of the power between any two steps leaves a version that plays")
{
    struct PowerCut { };
    World world;
    const FakeRelease release("1.0.0");
    world.Publish(release);
    // One that was damaged on the disk takes the longest way.
    const bool damaged = GENERATE(false, true);
    if (damaged) {
        REQUIRE(world.Update().Good());
        Write(world.root / "versions" / "1.0.0" / "LICENSE.md", "?");
    }
    int cuts = 0;
    bool done = false;
    std::vector<std::string> seen;
    for (int at = 1; !done; ++at) {
        INFO("cut at step " << at);
        Job job;
        int step = 0;
        std::string last;
        // Every try takes the same steps: a new download, whose pieces, as
        // many as the network makes, count as one.
        std::error_code gone;
        stdfs::remove_all(world.root / "downloads", gone);
        job.onChange = [&](const Progress& progress) {
            last = progress.doing + " " + progress.file;
            if (progress.doing.find("Downloading") == 0 && progress.done > 0 && progress.done < progress.total)
                return;
            if (++step == at)
                throw PowerCut();
        };
        // A thrown end runs no clean-up of the launcher's own.
        try {
            const Result result = world.Update(job);
            done = true;
            CHECK(result.message.empty());
        } catch (const PowerCut&) {
            ++cuts;
            seen.push_back(last);
        }
        world.Open(); // the next start
        const std::string played = world.Played();
        if (damaged && !done && played == "1.0.0" && world.Look().Good()) {
            // Still the damaged one: it isn't started, the older one is a
            // click away.
            CHECK(world.Play().code == Code::Damaged);
            continue;
        }
        CHECK((played == kOwn || played == "1.0.0"));
        CHECK(world.Play().Good());
        if (done)
            break;
        // The last steps come after the switch; begin again for the next cut.
        if (world.Look().code == Code::NoUpdate) {
            CHECK((played == "1.0.0" || world.Other() == "1.0.0"));
            if (played != "1.0.0") {
                Job change;
                REQUIRE(world.launcher->SwitchVersion(change).Good());
                CHECK(world.Play().Good());
            }
            std::error_code ec;
            stdfs::remove_all(world.root / "versions" / "1.0.0", ec);
            world.Open();
            REQUIRE(world.Played() == kOwn);
        }
    }
    CHECK(cuts > 8);
    const auto cutAt = [&](const std::string& text) { return std::any_of(seen.begin(), seen.end(), [&](const std::string& one) { return one.find(text) != std::string::npos; }); };
    CHECK(cutAt("Downloading version 1.0.0"));
    CHECK(cutAt("Unpacking version 1.0.0"));
    CHECK(cutAt("Checking version 1.0.0"));
    CHECK(cutAt("Switching to version 1.0.0 away"));
    CHECK(cutAt("Switching to version 1.0.0 in place"));
    CHECK(cutAt("Switching to version 1.0.0 switched"));
    CHECK(world.Played() == "1.0.0");
    CHECK(world.Folders() == std::vector<std::string> { kOwn, "1.0.0" });
}

TEST_CASE("an update can be stopped and goes on")
{
    World world;
    world.Publish(FakeRelease("1.0.0"));
    for (const char* where : { "Downloading", "Unpacking", "Checking version" }) {
        Job job;
        job.onChange = [&](const Progress& progress) {
            if (progress.doing.find(where) == 0 && progress.done > 0)
                job.Stop();
        };
        CHECK(world.Update(job).code == Code::Stopped);
        CHECK(world.Played() == kOwn);
        CHECK(world.Folders() == std::vector<std::string> { kOwn });
    }
    REQUIRE(world.Update().Good());
    CHECK(world.Played() == "1.0.0");
}

TEST_CASE("a full disk is named and harms nothing")
{
    World world;
    world.Publish(FakeRelease("1.0.0"));
    world.system.room = 1000;
    CHECK(world.Update().code == Code::NoSpace);
    CHECK(world.Folders() == std::vector<std::string> { kOwn });
    CHECK(world.Play().Good());
    world.system.room = 1000000000;
    CHECK(world.Update().Good());
}

TEST_CASE("nothing changes while a game runs")
{
    World world;
    world.Publish(FakeRelease("1.0.0"));
    REQUIRE(world.Update().Good());
    world.Publish(FakeRelease("1.1.0"));
    const auto before = Snapshot(world.root / "versions");
    SetEnd("wait");
    std::thread game([&] {
        Job job;
        CHECK(world.launcher->Play(job).Good());
    });
    std::this_thread::sleep_for(std::chrono::milliseconds(500));
    // As a second launcher after the first one was ended by force.
    Release release;
    REQUIRE(world.Look(release).Good());
    Job job;
    CHECK(world.launcher->Update(release, job).code == Code::GameRunning);
    CHECK(world.launcher->SwitchVersion(job).code == Code::GameRunning);
    CHECK(Snapshot(world.root / "versions") == before);
    game.join();
    CHECK(world.launcher->Update(release, job).Good());
}

TEST_CASE("two versions are kept, and one goes back and forth")
{
    World world;
    Job job;
    CHECK(world.launcher->SwitchVersion(job).code == Code::NoProgram);
    world.Publish(FakeRelease("1.0.0"));
    REQUIRE(world.Update().Good());
    world.Publish(FakeRelease("1.1.0"));
    REQUIRE(world.Update().Good());
    CHECK(world.Folders() == std::vector<std::string> { "1.0.0", "1.1.0" });
    REQUIRE(world.launcher->SwitchVersion(job).Good());
    CHECK(world.Played() == "1.0.0");
    CHECK(world.Other() == "1.1.0");
    world.Open();
    REQUIRE(world.Play().Good());
    CHECK(world.Played() == "1.0.0");
    REQUIRE(world.launcher->SwitchVersion(job).Good());
    CHECK(world.Played() == "1.1.0");
    // From an older one that is played, that one is what stays.
    REQUIRE(world.launcher->SwitchVersion(job).Good());
    world.Publish(FakeRelease("1.2.0"));
    REQUIRE(world.Update().Good());
    CHECK(world.Folders() == std::vector<std::string> { "1.0.0", "1.2.0" });
    CHECK(world.Other() == "1.0.0");
}

TEST_CASE("going back warns when the save format changed")
{
    World world;
    Job job;
    world.Publish(FakeRelease("1.0.0"));
    REQUIRE(world.Update().Good());
    CHECK_FALSE(world.launcher->SavesMayNotLoad());
    FakeRelease release("1.1.0");
    release.saveFormat = kSaveFormat + 1;
    world.Publish(release);
    REQUIRE(world.Update().Good());
    CHECK(world.launcher->SavesMayNotLoad());
    REQUIRE(world.launcher->SwitchVersion(job).Good());
    // Forward there is nothing to fear.
    CHECK_FALSE(world.launcher->SavesMayNotLoad());
}

TEST_CASE("a damaged version isn't started and can be had again")
{
    World world;
    world.Publish(FakeRelease("1.0.0"));
    REQUIRE(world.Update().Good());
    const stdfs::path folder = world.root / "versions" / "1.0.0";
    SECTION("a file")
    {
        Write(folder / "iwd2ee" / "iwd2r" / "iwd2r_Boot.lua", "boot 1.0.1");
    }
    SECTION("the program")
    {
        Write(folder / kProgramName, Read(folder / kProgramName) + "!");
    }
    SECTION("its list")
    {
        Write(folder / kReleaseList, Read(folder / kReleaseList) + " ");
    }
    CHECK(world.Play().code == Code::Damaged);
    Job job;
    CHECK(world.launcher->CheckProgram(job).code == Code::Damaged);
    REQUIRE(world.Update().Good());
    CHECK(world.launcher->CheckProgram(job).Good());
    CHECK(world.Played() == "1.0.0");
    CHECK(world.Other() == kOwn);
    CHECK(world.Play().Good());
    CHECK(world.Folders() == std::vector<std::string> { kOwn, "1.0.0" });
}

TEST_CASE("a release this launcher can't install says where to get it")
{
    World world;
    FakeRelease release("9.0.0");
    SECTION("a newer launcher is needed") { release.oldestLauncher = "8.0.0"; }
    SECTION("the list has a later format") { release.format = 2; }
    world.Publish(release);
    Release found;
    const Result result = world.Look(found);
    CHECK(result.code == Code::OldLauncher);
    CHECK(result.message.find("example.org/iwd2r") != std::string::npos);
    Job job;
    CHECK(world.launcher->Update(found, job).code != Code::Ok);
    CHECK(world.Folders() == std::vector<std::string> { kOwn });
}

TEST_CASE("a release without this system is no update")
{
    World world;
    FakeRelease release("1.0.0");
    release.system = "amiga";
    world.Publish(release);
    CHECK(world.Look().code == Code::NoProgram);
}

TEST_CASE("the newest version's launcher takes over")
{
    World world;
    CHECK_FALSE(FindNewerLauncher(world.root, world.source));
    FakeRelease release("1.0.0");
#ifndef _WIN32
    release.files[kLauncherName] = "#!/bin/sh\necho \"$1 $2\" > \"$2/took-over\"\n";
    release.listed = release.files;
#endif
    world.Publish(release);
    REQUIRE(world.Update().Good());
    const std::optional<NewerLauncher> newer = FindNewerLauncher(world.root, world.source);
    REQUIRE(newer);
    CHECK(newer->version.Text() == "1.0.0");
    CHECK(newer->program == world.root / "versions" / "1.0.0" / kLauncherName);
    SECTION("also after going back to an older game")
    {
        Job job;
        REQUIRE(world.launcher->SwitchVersion(job).Good());
        CHECK(FindNewerLauncher(world.root, world.source));
    }
    SECTION("not when it was changed")
    {
        Write(newer->program, "something else");
        CHECK_FALSE(FindNewerLauncher(world.root, world.source));
    }
    SECTION("not when its list was changed, or is another version's")
    {
        Write(world.root / "versions" / "1.0.0" / kReleaseList, world.key.Sign(FakeRelease("1.1.0").List()));
        CHECK_FALSE(FindNewerLauncher(world.root, world.source));
    }
    SECTION("not without a key")
    {
        world.source.key.clear();
        CHECK_FALSE(FindNewerLauncher(world.root, world.source));
    }
#ifndef _WIN32
    SECTION("and is given up after two starts without a sign of life")
    {
        const auto takeOver = [&] {
            const pid_t child = ::fork();
            if (child == 0) {
                (void)HandOver(*newer, world.root);
                ::_exit(9);
            }
            int status = 0;
            ::waitpid(child, &status, 0);
            return WIFEXITED(status) ? WEXITSTATUS(status) : -1;
        };
        CHECK(takeOver() == 0);
        CHECK(Trim(Read(world.root / "took-over")) == "--folder " + ToUtf8(world.root));
        REQUIRE(FindNewerLauncher(world.root, world.source));
        CHECK(takeOver() == 0);
        CHECK_FALSE(FindNewerLauncher(world.root, world.source));
        // The next version gets its own chance.
        world.Publish(FakeRelease("1.1.0"));
        REQUIRE(world.Update().Good());
        CHECK(FindNewerLauncher(world.root, world.source));
    }
#endif
}

TEST_CASE("a launcher that works is remembered as such")
{
    TempFolder temp;
    Write(temp.Path() / "launcher-try.json", "{ \"version\": \"" + OwnVersion().Text() + "\", \"tries\": 1 }");
    LauncherWorks(temp.Path());
    CHECK_FALSE(IsFile(temp.Path() / "launcher-try.json"));
    Write(temp.Path() / "launcher-try.json", "{ \"version\": \"9.9.9\", \"tries\": 2 }");
    LauncherWorks(temp.Path());
    CHECK(IsFile(temp.Path() / "launcher-try.json"));
}
