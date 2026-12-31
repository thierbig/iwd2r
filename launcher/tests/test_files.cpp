#include "launcher/core/files.h"
#include "launcher/core/ini.h"
#include "launcher/core/json.h"
#include "launcher/core/lock.h"
#include "launcher/core/sha256.h"
#include "launcher/core/version.h"
#include "launcher/tests/fake_game.h"

#include <catch2/catch_test_macros.hpp>

#ifdef _WIN32
#include <chrono>
#include <cstdio>
#include <share.h>
#include <thread>
#endif

using namespace launcher;
using namespace launcher_tests;

TEST_CASE("sha-256 matches the standard's examples")
{
    CHECK(Sha256Of("") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
    CHECK(Sha256Of("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    CHECK(Sha256Of(std::string(1000000, 'a')) == "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0");
    // In uneven pieces.
    Sha256 pieces;
    const std::string text(1000000, 'a');
    for (size_t at = 0, step = 1; at < text.size(); at += step, step = step % 200 + 1)
        pieces.Add(text.data() + at, std::min(step, text.size() - at));
    CHECK(pieces.Finish() == Sha256Of(text));
}

TEST_CASE("json keeps what it reads")
{
    std::string why;
    const auto json = Json::Parse(R"({ "a": [1, -2.5, true, null], "b": { "path": "C:\\Games\\\u00c9mile" }, "unknown": "kept" })", &why);
    REQUIRE(json);
    CHECK((*json)["a"].Items().size() == 4);
    CHECK((*json)["a"].Items()[1].AsNumber() == -2.5);
    CHECK((*json)["b"]["path"].AsText() == "C:\\Games\\\xC3\x89mile");
    CHECK((*json)["missing"]["deeper"].AsText("none") == "none");
    const auto again = Json::Parse(json->Write());
    REQUIRE(again);
    CHECK(again->Write() == json->Write());
    CHECK((*again)["unknown"].AsText() == "kept");

    for (const char* bad : { "", "{", "{\"a\" 1}", "[1,]", "{\"a\":1} x", "\"C:\\Games\"", "nul", "1e", "\"\\u12\"" })
        CHECK_FALSE(Json::Parse(bad, &why));
    CHECK_FALSE(Json::Parse(std::string(100000, '[')));
}

TEST_CASE("an ini keeps everything it isn't told to change")
{
    IniFile ini;
    const std::string text = "; top\r\n[One]\r\nKey = old\r\nOther=1\r\n\r\n[Two]\r\nKey=2\r\n";
    ini.Parse(text);
    CHECK(ini.Text() == text);
    CHECK(ini.Get("one", "key") == std::string("old"));
    ini.Set("ONE", "KEY", "new");
    ini.Set("One", "Added", "3");
    ini.Set("Three", "Key", "4");
    ini.Remove("Two", "Key");
    CHECK(ini.Text() == "; top\r\n[One]\r\nKey =new\r\nOther=1\r\nAdded=3\r\n\r\n[Two]\r\n\r\n[Three]\r\nKey=4\r\n");
    CHECK_FALSE(ini.Get("Two", "Key"));
}

TEST_CASE("a file is replaced in one step")
{
    const TempFolder temp;
    const stdfs::path path = temp.Path() / "state.json";
    REQUIRE(WriteFileSafely(path, "one"));
    // What a crash in the middle leaves: a half-written new file.
    Write(temp.Path() / "state.json.new", "tw");
    CHECK(Read(path) == "one");
    REQUIRE(WriteFileSafely(path, "three"));
    CHECK(Read(path) == "three");
    CHECK_FALSE(stdfs::exists(temp.Path() / "state.json.new"));
}

TEST_CASE("a path is inside another only by whole names")
{
    const TempFolder temp;
    stdfs::create_directories(temp.Path() / "game" / "Data");
    CHECK(IsInside(temp.Path() / "game" / "Data", temp.Path() / "game"));
    CHECK(IsInside(temp.Path() / "game", temp.Path() / "game"));
    CHECK(IsInside(temp.Path() / "game" / "new" / "folder", temp.Path() / "game" / ""));
    CHECK_FALSE(IsInside(temp.Path() / "game 2", temp.Path() / "game"));
    CHECK_FALSE(IsInside(temp.Path(), temp.Path() / "game"));
}

TEST_CASE("a lock has one owner")
{
    const TempFolder temp;
    FileLock first;
    FileLock second;
    CHECK(first.Take(temp.Path() / "lock") == FileLock::Answer::Taken);
    CHECK(second.Take(temp.Path() / "lock") == FileLock::Answer::Held);
    first.Release();
    CHECK(second.Take(temp.Path() / "lock") == FileLock::Answer::Taken);
    CHECK(first.Take(temp.Path() / "missing" / "lock") == FileLock::Answer::Failed);
}

#ifdef _WIN32
TEST_CASE("a file somebody holds for a moment is put in place all the same")
{
    const TempFolder temp;
    const stdfs::path from = temp.Path() / "from";
    REQUIRE(WriteFileSafely(from, "new"));
    std::FILE* const held = _wfsopen(from.c_str(), L"rb", _SH_DENYRW);
    REQUIRE(held != nullptr);
    std::thread scanner([held] {
        std::this_thread::sleep_for(std::chrono::milliseconds(400));
        std::fclose(held);
    });
    const bool done = PutFileInPlace(from, temp.Path() / "to");
    scanner.join();
    CHECK(done);
    std::string text;
    CHECK(ReadWholeFile(temp.Path() / "to", text));
    CHECK(text == "new");
    CHECK_FALSE(PutFileInPlace(temp.Path() / "missing", temp.Path() / "to"));
}
#endif

TEST_CASE("versions sort by number")
{
    CHECK(Version::Parse("1.10.0").value() == Version { { 1, 10, 0 } });
    CHECK(*Version::Parse("1.9.3") < *Version::Parse("1.10.0"));
    for (const char* bad : { "", "1", "1.2", "1.2.3.4", "1.2.x", "v1.2.3", "1.2.3 " })
        CHECK_FALSE(Version::Parse(bad));

    const TempFolder temp;
    Write(temp.Path() / "program", "one");
    REQUIRE(AddVersion(temp.Path() / "versions", { { 1, 10, 0 } }, temp.Path() / "program").Good());
    REQUIRE(AddVersion(temp.Path() / "versions", { { 1, 9, 0 } }, temp.Path() / "program").Good());
    stdfs::create_directories(temp.Path() / "versions" / "2.0.0"); // no program in it
    std::vector<InstalledVersion> versions = ListVersions(temp.Path() / "versions");
    REQUIRE(versions.size() == 2);
    CHECK(versions[1].version.Text() == "1.10.0");
    // The same version built again takes the place of the old one.
    Write(temp.Path() / "program", "two");
    REQUIRE(AddVersion(temp.Path() / "versions", { { 1, 10, 0 } }, temp.Path() / "program").Good());
    CHECK(Read(versions[1].program) == "two");
    CHECK(AddVersion(temp.Path() / "versions", { { 1, 10, 0 } }, temp.Path() / "nothing").code == Code::NoProgram);
}
