#include "launcher/core/unzip.h"
#include "launcher/tests/fake_game.h"
#include "launcher/tests/fake_zip.h"

#include <catch2/catch_test_macros.hpp>

using namespace launcher;
using namespace launcher_tests;

namespace {

struct Unzipped {
    TempFolder temp;
    stdfs::path target = temp.Path() / "out";
    Job job;

    Result Try(const std::string& zip)
    {
        Write(temp.Path() / "a.zip", zip);
        UnpackRequest request;
        request.archive = temp.Path() / "a.zip";
        request.folder = target;
        return Unpack(request, "Unpacking", job);
    }
};

}

TEST_CASE("a zip is unpacked, packed or not")
{
    Unzipped world;
    const std::string large(300000, 'x');
    REQUIRE(world.Try(MakeZip({ { "top/", "" }, { "top/a.txt", large }, { "top/b/c.bin", "plain", false }, { "empty", "" }, { "none", "", false } }, "a comment")).Good());
    CHECK(Read(world.target / "top" / "a.txt") == large);
    CHECK(Read(world.target / "top" / "b" / "c.bin") == "plain");
    CHECK(stdfs::file_size(world.target / "empty") == 0);
    CHECK(stdfs::file_size(world.target / "none") == 0);
    CHECK(world.job.Now().done == large.size() + 5);
}

TEST_CASE("a zip can't write outside its folder")
{
    for (const char* name : { "../evil", "a/../../evil", "/evil", "\\evil", "a\\..\\evil", "C:evil", "C:/evil", "a//b", "./a", "a/.", "..", "", "a\nb", "nul", "a/COM1.txt", "a./b", "b " }) {
        INFO(name);
        Unzipped world;
        const Result result = world.Try(MakeZip({ { "good", "good" }, { name, "bad" } }));
        CHECK(result.code == Code::Refused);
        // Not even the good ones.
        CHECK_FALSE(stdfs::exists(world.target));
        CHECK_FALSE(stdfs::exists(world.temp.Path() / "evil"));
    }
    CHECK(SafeEntryName("a/b.c/..d/e f"));
}

TEST_CASE("a zip with links, doubles or damage is refused")
{
    const std::vector<std::vector<ZipFile>> bad = {
        { { "link", "/etc/passwd", true, 0120777 } },
        { { "pipe", "", false, 0010644 } },
        { { "A.txt", "1" }, { "a.TXT", "2" } },
        { { "locked", "1", true, 0, 1 } },
        { { "sum", "12345", true, 0, 0, 77 } },
        { { "longer", "12345", true, 0, 0, -1, 4 } },
        { { "shorter", "12345", true, 0, 0, -1, 6 } },
        { { "stored", "12345", false, 0, 0, -1, 6 } },
        { { "bomb", "12345", true, 0, 0, -1, 0x7FFFFFFF } },
    };
    for (const std::vector<ZipFile>& files : bad) {
        INFO(files[0].name);
        Unzipped world;
        CHECK(world.Try(MakeZip(files)).code == Code::Refused);
        CHECK_FALSE(stdfs::exists(world.target / FromUtf8(files[0].name)));
    }
    // With a kind of file that is fine.
    Unzipped world;
    CHECK(world.Try(MakeZip({ { "file", "1", true, 0100755 }, { "folder/", "", false, 0040755 } })).Good());
}

TEST_CASE("a zip cut short anywhere is refused")
{
    const std::string zip = MakeZip({ { "a", std::string(500, 'a') }, { "b", "b" } });
    for (size_t size = 0; size < zip.size(); size += 7) {
        INFO(size);
        Unzipped world;
        CHECK(world.Try(zip.substr(0, size)).code == Code::Refused);
    }
}

TEST_CASE("a zip with any one byte changed does no harm")
{
    const std::string zip = MakeZip({ { "a/b", std::string(200, 'a') }, { "c", "c", false } });
    for (size_t at = 0; at < zip.size(); ++at) {
        INFO(at);
        Unzipped world;
        std::string changed = zip;
        changed[at] = static_cast<char>(changed[at] ^ 0x55);
        world.Try(changed);
        for (const auto& entry : stdfs::directory_iterator(world.temp.Path()))
            CHECK((entry.path().filename() == "a.zip" || entry.path().filename() == "out"));
    }
}
