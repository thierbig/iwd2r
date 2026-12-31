// The bug report's file (platform/bug_report_file.h), its text field, its key
// and the zip writer. The panel over the running game has no test: it was
// checked by eye.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/bug_report.h"
#include "platform/bug_report_file.h"
#include "platform/bug_report_panel.h"
#include "platform/log_tail.h"
#include "platform/png.h"
#include "platform/zip_file.h"

#include <zlib.h>

#include <chrono>
#include <cstring>
#include <fstream>
#include <iterator>
#include <map>

namespace stdfs = std::filesystem;
using namespace platform::bug_report;

namespace {

unsigned Le(const std::string& data, size_t at, int bytes)
{
    unsigned value = 0;
    for (int i = bytes - 1; i >= 0; i--)
        value = value << 8 | static_cast<unsigned char>(data[at + static_cast<size_t>(i)]);
    return value;
}

// Reads a zip by its central directory, as unzip programs do, checking sizes
// and CRCs.
std::map<std::string, std::string> Unzip(const std::string& zip)
{
    std::map<std::string, std::string> files;
    REQUIRE(zip.size() >= 22);
    const size_t end = zip.size() - 22;
    REQUIRE(zip.compare(end, 4, "PK\5\6") == 0);
    size_t at = Le(zip, end + 16, 4);
    for (unsigned i = 0; i < Le(zip, end + 10, 2); i++) {
        REQUIRE(zip.compare(at, 4, "PK\1\2") == 0);
        const unsigned packed = Le(zip, at + 20, 4);
        const unsigned size = Le(zip, at + 24, 4);
        const unsigned nameLength = Le(zip, at + 28, 2);
        const size_t local = Le(zip, at + 42, 4);
        const std::string name = zip.substr(at + 46, nameLength);
        REQUIRE(zip.compare(local, 4, "PK\3\4") == 0);
        const std::string body = zip.substr(local + 30 + Le(zip, local + 26, 2) + Le(zip, local + 28, 2), packed);
        std::string data(size, '\0');
        if (Le(zip, at + 10, 2) == 0) {
            data = body;
        } else {
            z_stream stream = {};
            REQUIRE(inflateInit2(&stream, -MAX_WBITS) == Z_OK);
            std::string in = body;
            stream.next_in = reinterpret_cast<Bytef*>(in.data());
            stream.avail_in = static_cast<uInt>(in.size());
            stream.next_out = reinterpret_cast<Bytef*>(data.data());
            stream.avail_out = static_cast<uInt>(data.size());
            CHECK(inflate(&stream, Z_FINISH) == Z_STREAM_END);
            inflateEnd(&stream);
        }
        CHECK(crc32(0L, reinterpret_cast<const Bytef*>(data.data()), static_cast<uInt>(data.size())) == Le(zip, at + 16, 4));
        files[name] = data;
        at += 46 + nameLength + Le(zip, at + 30, 2) + Le(zip, at + 32, 2);
    }
    return files;
}

// A new folder for one test; left behind, the system clears its temp folder.
stdfs::path NewFolder(const char* name)
{
    const auto now = std::chrono::steady_clock::now().time_since_epoch().count();
    const stdfs::path folder = stdfs::temp_directory_path() / ("iwd2r-bug-report-" + std::string(name) + "-" + std::to_string(now));
    stdfs::create_directories(folder);
    return folder;
}

void Put(const stdfs::path& path, const std::string& text)
{
    stdfs::create_directories(path.parent_path());
    std::ofstream(path, std::ios::binary) << text;
}

std::string Get(const stdfs::path& path)
{
    std::ifstream file(path, std::ios::binary);
    return { std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>() };
}

Report Sample()
{
    Report report;
    report.text = "The door did not open for anna.";
    report.facts = { { "Version: iwd2r test" }, { "Screen: world" } };
    report.saveNote = "the newest there was";
    report.printed = "iwd2r: HD Pack: C:\\Users\\Anna\\packs\\hd\n";
    report.settings = "[Program Options]\nHD Pack=C:\\Users\\Anna\\packs\n";
    report.picture = { 0x89, 'P', 'N', 'G' };
    return report;
}

const Private kAnna { { "C:\\Users\\Anna" }, { "Anna" } };

}

TEST_CASE("the bug report hides the home folder and the account's name", "[bug_report]")
{
    const Private names { { "/home/anna", "C:\\Users\\Anna", "C:\\Users\\ANNA~1.LON" }, { "anna", "root" } };
    CHECK(Hide("at /home/anna/games/iwd2.", names) == "at ~/games/iwd2.");
    CHECK(Hide("C:\\Users\\Anna\\game and c:/users/anna/game", names) == "~\\game and ~/game");
    CHECK(Hide("HD0:=C:\\\\Users\\\\Anna\\\\game", names) == "HD0:=~\\\\game");
    CHECK(Hide("C:\\Users\\ANNA~1.LON\\AppData", names) == "~\\AppData");
    CHECK(Hide("made by Anna, not Hannah or annabel", names) == "made by <name>, not Hannah or annabel");
    // Another account's folder, with a space in its name.
    CHECK(Hide("D:\\Users\\Bob Smith\\x", names) == "D:\\Users\\<name>\\x");
    CHECK(Hide("/mnt/c/Users/bob/x and /home/bob", names) == "/mnt/c/Users/<name>/x and /home/<name>");
    // The name's own folder is not taken for the start of a longer one.
    CHECK(Hide("/home/annabel/x", names) == "/home/<name>/x");
    CHECK(Hide("root of the problem", names) == "root of the problem");
    CHECK(Hide("", names).empty());
    CHECK(Hide("nothing here", Private()) == "nothing here");
}

TEST_CASE("the bug report takes two sections of the INI", "[bug_report]")
{
    const std::string ini = "[Alias]\r\nHD0:=C:\\x\r\n\r\n[Program Options]\r\nFull Screen=1\r\n\r\n"
                            "[Multiplayer]\r\nPlayer Name=Anna\r\n[game options]\r\nCheats=1\r\n[Cheats]\r\nTyped=ctrlaltdelete:midas()\r\n";
    CHECK(Settings(ini) == "[Program Options]\nFull Screen=1\n\n[game options]\nCheats=1\n");
    CHECK(Settings("").empty());
    CHECK(Settings("Player Name=Anna\n[Program Options").compare("[Program Options\n") == 0);
}

TEST_CASE("the bug report's texts are UTF-8", "[bug_report]")
{
    CHECK(ToUtf8("caf\xE9 \x93ok\x94") == "caf\xC3\xA9 \xE2\x80\x9Cok\xE2\x80\x9D");
    CHECK(ToUtf8("caf\xC3\xA9") == "caf\xC3\xA9");
    CHECK(ToUtf8("\xE2\x80") == ToUtf8("\xE2") + ToUtf8("\x80"));
    CHECK(ToUtf8("\xC3") == "\xC3\x83");
}

TEST_CASE("the bug report's file name is its time", "[bug_report]")
{
    std::tm when = {};
    when.tm_year = 126;
    when.tm_mon = 11;
    when.tm_mday = 30;
    when.tm_hour = 9;
    when.tm_min = 5;
    when.tm_sec = 7;
    CHECK(FileName(when) == "iwd2r-report-2026-12-30-090507");
}

TEST_CASE("the bug report's zip holds the text, picture, settings and save", "[bug_report]")
{
    const stdfs::path folder = NewFolder("zip");
    const std::string game(5000, 'g');
    Put(folder / "mpsave" / "000000003-Anna's" / "ICEWIND2.GAM", game);
    Put(folder / "mpsave" / "000000003-Anna's" / "ICEWIND2.SAV", "packed areas");
    Report report = Sample();
    report.save = NewestSave(folder / "mpsave");
    REQUIRE(report.save);
    const auto files = Unzip(Zip(report, kAnna));
    REQUIRE(files.size() == 5);
    CHECK(files.at("mpsave/000000003-_name_'s/ICEWIND2.GAM") == game);
    CHECK(files.at("mpsave/000000003-_name_'s/ICEWIND2.SAV") == "packed areas");
    CHECK(files.at("picture.png") == "\x89PNG");
    CHECK(files.at("settings.ini") == "[Program Options]\nHD Pack=~\\packs\n");
    const std::string& text = files.at("report.txt");
    CHECK(text.find("The door did not open for <name>.") != std::string::npos);
    CHECK(text.find("HD Pack: ~\\packs\\hd") != std::string::npos);
    CHECK(text.find("Screen: world") != std::string::npos);
    CHECK(text.find("Anna") == std::string::npos);

    // A part that is missing does not stop the rest.
    report.save->folder = folder / "gone";
    report.picture.clear();
    const auto fewer = Unzip(Zip(report, kAnna));
    REQUIRE(fewer.size() == 2);
    CHECK(fewer.at("report.txt").find("its files could not be read") != std::string::npos);
}

TEST_CASE("the bug report finds the newest save", "[bug_report]")
{
    const stdfs::path saves = NewFolder("saves");
    CHECK_FALSE(NewestSave(saves));
    CHECK_FALSE(NewestSave(saves / "missing"));
    // Neither the game's workplace nor a folder without a game counts.
    Put(saves / "default" / "ICEWIND2.GAM", "x");
    Put(saves / "000000005-Empty" / "PORTRT0.BMP", "x");
    CHECK_FALSE(NewestSave(saves));
    Put(saves / "000000001-Auto-Save" / "ICEWIND2.GAM", "x");
    Put(saves / "000000002-Quick-Save" / "icewind2.gam", "x");
    const auto now = stdfs::file_time_type::clock::now();
    stdfs::last_write_time(saves / "000000001-Auto-Save" / "ICEWIND2.GAM", now - std::chrono::hours(2));
    stdfs::last_write_time(saves / "000000002-Quick-Save" / "icewind2.gam", now - std::chrono::hours(1));
    REQUIRE(NewestSave(saves));
    CHECK(NewestSave(saves)->name == "000000002-Quick-Save");
}

TEST_CASE("the bug report is written whole or not at all", "[bug_report]")
{
    const stdfs::path folder = NewFolder("write");
    const Written first = Write(folder / "reports", "report", "one");
    REQUIRE(first.file == folder / "reports" / "report.zip");
    CHECK(Write(folder / "reports", "report", "two").file == folder / "reports" / "report-2.zip");
    CHECK(Write(folder / "reports", "report", "three", first.file).file == first.file);
    CHECK(Get(first.file) == "three");
    CHECK(std::distance(stdfs::directory_iterator(folder / "reports"), stdfs::directory_iterator()) == 2);

    // A folder that cannot be made: a file is in its place.
    Put(folder / "blocked", "x");
    const Written blocked = Write(folder / "blocked", "report", "x");
    CHECK(blocked.file.empty());
    CHECK_FALSE(blocked.error.empty());
#ifndef _WIN32
    if (stdfs::exists("/dev/full")) {
        // Every write to /dev/full says the disk is full.
        stdfs::create_directories(folder / "full");
        stdfs::create_symlink("/dev/full", folder / "full" / "report.part");
        const Written full = Write(folder / "full", "report", "x");
        CHECK(full.file.empty());
        CHECK(full.error == "The disk is full. Make some room and try again.");
    }
    stdfs::create_directories(folder / "readonly");
    stdfs::permissions(folder / "readonly", stdfs::perms::owner_read | stdfs::perms::owner_exec);
    if (!std::ofstream(folder / "readonly" / "probe")) { // root may write anyway
        const Written refused = Write(folder / "readonly", "report", "x");
        CHECK(refused.file.empty());
        CHECK(refused.error.find("may not write") != std::string::npos);
    }
    stdfs::permissions(folder / "readonly", stdfs::perms::owner_all);
#endif
}

TEST_CASE("the bug report names the packs' versions", "[bug_report]")
{
    const stdfs::path packs = NewFolder("packs");
    Put(packs / "maps.json", "{ \"number\": 4,\n\"part\": {\"id\":\"maps\",\"version\":\"1.2\",\"folder\":\"hd/areas\"},\n\"files\":[] }");
    Put(packs / "creatures.json", "{ \"number\": 1,\n\"part\": {\"id\":\"creatures\",\"version\":3,\"folder\":\"creatures\"},\n\"files\":[] }");
    CHECK(PackVersions(packs / "hd") == "maps 1.2");
    CHECK(PackVersions(packs / "creatures") == "creatures 3");
    CHECK(PackVersions(packs / "own" / "folder").empty());
    CHECK(PackVersions("").empty());
}

TEST_CASE("the bug report's key is read from the INI", "[bug_report]")
{
    CHECK(SetKey("ctrl + alt+F9"));
    CHECK(SetKey("F10"));
    CHECK(SetKey("Ctrl++"));
    CHECK(SetKey("off"));
    CHECK_FALSE(SetKey("B"));
    CHECK_FALSE(SetKey("Shift+B"));
    CHECK_FALSE(SetKey("Hyper+B"));
    CHECK_FALSE(SetKey("Ctrl+Nothing"));
    CHECK(SetKey("Ctrl+Shift+B"));
}

TEST_CASE("the bug report's text field moves by whole letters", "[bug_report]")
{
    TextBox box;
    box.Insert("caf\xC3\xA9\x01");
    CHECK(box.Text() == "caf\xC3\xA9");
    box.Left();
    CHECK(box.Caret() == 3);
    box.Insert("-");
    box.Right();
    box.Backspace();
    CHECK(box.Text() == "caf-");
    box.MoveTo(0);
    box.Backspace();
    box.Delete();
    CHECK(box.Text() == "af-");
    box.Clear();
    std::string many;
    for (size_t i = 0; i < TextBox::kMost; i++)
        many += "\xC3\xA9";
    box.Insert("a");
    box.Insert(many);
    CHECK(box.Text().size() == TextBox::kMost - 1);
    box.Right();
    CHECK(box.Caret() == box.Text().size());
}

TEST_CASE("the bug report's panel fits every window", "[bug_report]")
{
    Panel panel;
    TextBox box;
    box.Insert("One line.\nAnother, much longer, that has to be broken somewhere because it does not fit into the field at any size.");
    View view;
    view.title = "Report a bug";
    view.field = true;
    view.question = "What happened?";
    view.lines = { std::string(300, 'w'), "Nothing is sent." };
    view.buttons = { "Save report", "Cancel" };
    for (const auto& [width, height] : { std::pair(640, 480), std::pair(1280, 720), std::pair(3840, 2160), std::pair(720, 1280) }) {
        const platform::text::Overlay& overlay = panel.Compose(view, box, width, height);
        CHECK(overlay.width == width);
        CHECK(overlay.pixels.size() == static_cast<size_t>(width) * static_cast<size_t>(height));
        // Both buttons can be reached.
        bool found[2] = { false, false };
        for (int y = 0; y < height; y += 4) {
            for (int x = 0; x < width; x += 4) {
                const int at = panel.At(static_cast<float>(x), static_cast<float>(y));
                if (at >= 0)
                    found[at] = true;
            }
        }
        CHECK((found[0] && found[1]));
    }
    box.MoveTo(0);
    CHECK(panel.LineEnd(box) == 9);
    CHECK(panel.CaretByLines(1, box) == 10);
    CHECK(panel.CaretByLines(-1, box) == 0);
    CHECK(panel.CaretByLines(99, box) == box.Text().size());
}

TEST_CASE("what the game printed is cut in its middle", "[bug_report]")
{
    using platform::log_tail::Ends;
    CHECK(Ends("short", 10, 10) == "short");
    CHECK(Ends("aaaabbbbcccc", 4, 4) == "aaaa\n[... 4 characters left out ...]\ncccc");
}

TEST_CASE("a small PNG shows the same picture", "[bug_report]")
{
    std::vector<uint32_t> pixels(64 * 48);
    for (size_t i = 0; i < pixels.size(); i++)
        pixels[i] = static_cast<uint32_t>((i % 64) * 4 << 16 | (i / 64) * 5 << 8 | (i * 7919 & 63));
    const auto png = platform::EncodePng(pixels.data(), 64, 48, 64 * 4, true);
    REQUIRE_FALSE(png.empty());
    CHECK(png.size() < platform::EncodePng(pixels.data(), 64, 48, 64 * 4).size());
    std::vector<uint32_t> read;
    int width = 0;
    int height = 0;
    REQUIRE(platform::ReadPng(png, &read, &width, &height));
    CHECK(width == 64);
    CHECK(height == 48);
    for (size_t i = 0; i < pixels.size(); i++) {
        if ((read[i] & 0xFFFFFF) != pixels[i])
            FAIL("pixel " << i);
    }
}
