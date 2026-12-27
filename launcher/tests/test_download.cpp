#include "launcher/core/download.h"
#include "launcher/core/sha256.h"
#include "launcher/tests/fake_game.h"
#include "launcher/tests/fake_server.h"

#include <catch2/catch_test_macros.hpp>

#include <chrono>

using namespace launcher;
using namespace launcher_tests;

namespace {

struct Web {
    TempFolder temp;
    FakeSystem system;
    FakeServer server;
    stdfs::path folder = temp.Path() / "downloads";
    std::string data;
    Download download;

    Web()
    {
        for (int i = 0; data.size() < 400000; ++i)
            data += std::to_string(i * 7919) + " ";
        download.name = "the mod";
        download.page = "example.org/mod";
        download.url = server.Url("/mod.zip");
        download.file = "mod.zip";
        download.size = data.size();
        download.sha256 = Sha256Of(data);
    }

    Result Get(int64_t stopAfter = -1)
    {
        Job job;
        job.onChange = [&](const Progress& progress) {
            if (stopAfter >= 0 && progress.total > 0 && progress.done >= static_cast<uint64_t>(stopAfter))
                job.Stop();
        };
        return Fetch(download, folder, system, job);
    }

    bool There() const { return Read(folder / "mod.zip") == data; }
};

}

TEST_CASE("a file is downloaded once")
{
    Web web;
    web.server.Serve("/mod.zip", { web.data });
    REQUIRE(web.Get().Good());
    CHECK(web.There());
    CHECK_FALSE(stdfs::exists(web.folder / "mod.zip.part"));
    // The question says nothing about the player.
    const std::string head = web.server.LastHead();
    CHECK(head.find("User-Agent: game-launcher\r\n") != std::string::npos);
    CHECK(head.find("iwd2r") == std::string::npos);
    CHECK(head.find("Cookie") == std::string::npos);
    REQUIRE(web.Get().Good());
    CHECK(web.server.Asked().size() == 1);
}

TEST_CASE("a redirection and a missing length are fine")
{
    Web web;
    Served there;
    there.redirect = "/other.zip";
    Served file { web.data };
    file.sayLength = false;
    web.server.Serve("/mod.zip", there);
    web.server.Serve("/other.zip", file);
    REQUIRE(web.Get().Good());
    CHECK(web.There());
}

TEST_CASE("a file that lies there already is used, a damaged one isn't")
{
    Web web;
    web.server.Serve("/mod.zip", { web.data });
    Write(web.folder / "mod.zip", web.data);
    REQUIRE(web.Get().Good());
    CHECK(web.server.Asked().empty());
    Write(web.folder / "mod.zip", std::string(web.data.size(), 'x'));
    REQUIRE(web.Get().Good());
    CHECK(web.There());
    CHECK(web.server.Asked().size() == 1);
}

TEST_CASE("a broken connection goes on where it was")
{
    Web web;
    Served served { web.data };
    served.cutAfter = 150000;
    served.cuts = 2;
    web.server.Serve("/mod.zip", served);
    REQUIRE(web.Get().Good());
    CHECK(web.There());
    const std::vector<std::string> asked = web.server.Asked();
    REQUIRE(asked.size() == 3);
    CHECK(asked[1] == "/mod.zip from 150000");
    CHECK(asked[2] == "/mod.zip from 300000");
}

TEST_CASE("a server that can't continue sends the whole file again")
{
    Web web;
    Served served { web.data };
    served.ranges = false;
    served.cutAfter = 150000;
    served.cuts = 1;
    web.server.Serve("/mod.zip", served);
    REQUIRE(web.Get().Good());
    CHECK(web.There());
}

TEST_CASE("a stop keeps what is there for the next time")
{
    Web web;
    Served served { web.data };
    served.slowMs = 5;
    web.server.Serve("/mod.zip", served);
    CHECK(web.Get(100000).code == Code::Stopped);
    CHECK_FALSE(stdfs::exists(web.folder / "mod.zip"));
    const uint64_t have = stdfs::file_size(web.folder / "mod.zip.part");
    CHECK(have >= 100000);
    CHECK(have < web.data.size());
    REQUIRE(web.Get().Good());
    CHECK(web.There());
    CHECK(web.server.Asked().back() == "/mod.zip from " + std::to_string(have));
}

TEST_CASE("another file than the expected one is never used")
{
    Web web;
    std::string other = web.data;
    SECTION("one byte differs")
    {
        other[200000] = '!';
    }
    SECTION("it is longer")
    {
        other += "more";
    }
    web.server.Serve("/mod.zip", { other });
    const Result result = web.Get();
    CHECK(result.code == Code::Refused);
    CHECK_FALSE(stdfs::exists(web.folder / "mod.zip"));
    CHECK_FALSE(stdfs::exists(web.folder / "mod.zip.part"));
    CHECK(web.server.Asked().size() == 1);
}

TEST_CASE("half a file of another kind doesn't spoil the download")
{
    Web web;
    web.server.Serve("/mod.zip", { web.data });
    SECTION("wrong start")
    {
        Write(web.folder / "mod.zip.part", std::string(1000, '?'));
    }
    SECTION("too long")
    {
        Write(web.folder / "mod.zip.part", web.data + "more");
    }
    SECTION("whole, but never checked")
    {
        Write(web.folder / "mod.zip.part", web.data);
    }
    REQUIRE(web.Get().Good());
    CHECK(web.There());
}

TEST_CASE("no network and a refusing server say so")
{
    Web web;
    SECTION("the server has no such file")
    {
        const Result result = web.Get();
        CHECK(result.code == Code::NoNetwork);
        CHECK(result.message.find("404") != std::string::npos);
    }
    SECTION("nobody answers")
    {
        web.download.url = "http://127.0.0.1:1/mod.zip";
        CHECK(web.Get().code == Code::NoNetwork);
    }
    CHECK_FALSE(stdfs::exists(web.folder / "mod.zip"));
}

TEST_CASE("a stop works while the server is silent")
{
    Web web;
    Served served { web.data };
    served.slowMs = 3000;
    web.server.Serve("/mod.zip", served);
    const auto start = std::chrono::steady_clock::now();
    CHECK(web.Get(1).code == Code::Stopped);
    CHECK(std::chrono::steady_clock::now() - start < std::chrono::seconds(5));
}

TEST_CASE("a download needs its room")
{
    Web web;
    web.server.Serve("/mod.zip", { web.data });
    web.system.room = 1000;
    CHECK(web.Get().code == Code::NoSpace);
    CHECK(web.server.Asked().empty());
}
