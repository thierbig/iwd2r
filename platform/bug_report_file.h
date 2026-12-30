// The bug report's file (platform/bug_report.h): what goes into it and how it
// is written. No window and no engine here.
#pragma once

#include <cstdint>
#include <ctime>
#include <filesystem>
#include <optional>
#include <string>
#include <vector>

namespace platform::bug_report {

// What says who the player is.
struct Private {
    std::vector<std::string> homes; // the home folder, as it can be written
    std::vector<std::string> accounts;
};

// text without them: a home folder becomes "~", whichever way its slashes go,
// and so does any account's folder in it (C:\Users\x, /home/x); an account's
// name standing alone becomes "<name>".
std::string Hide(const std::string& text, const Private& names);

// The two sections of icewind2.ini that go into the report, as they are. The
// others hold multiplayer names and typed cheats.
std::string Settings(const std::string& ini);

// text as UTF-8: a byte that is none is taken as Windows-1252, the game's own.
std::string ToUtf8(const std::string& text);

// "iwd2r-report-2026-12-30-153012", without what follows it.
std::string FileName(const std::tm& when);

// One save folder.
struct Save {
    std::filesystem::path folder;
    std::string name; // its name in mpsave, for the zip
    std::string when; // its time
};

// The newest save in mpsave; none when there is none.
std::optional<Save> NewestSave(const std::filesystem::path& saves);

struct Report {
    std::string text; // the player's
    // The lines of report.txt, "Name: value", in groups.
    std::vector<std::vector<std::string>> facts;
    std::string saveNote; // which save it is, or why there is none
    std::string printed; // what the game printed
    std::string settings; // Settings' result
    std::vector<unsigned char> picture; // a PNG
    std::optional<Save> save;
};

// report.txt.
std::string Text(const Report& report);

// The zip. What cannot be read is left out and named in report.txt.
std::string Zip(const Report& report, const Private& names);

struct Written {
    std::filesystem::path file; // empty when it failed
    std::string error; // for the player
};

// Writes bytes as <folder>/<name>.zip, through a file of another name, so
// there is never half a report. A name that is taken gets a number. replace:
// that file is written again.
Written Write(const std::filesystem::path& folder, const std::string& name, const std::string& bytes, const std::filesystem::path& replace = {});

// The HD pack's parts and their versions, "maps 3, movies 1", from the files
// the launcher keeps beside the folder (launcher/core/pack.h); empty for a
// folder that came another way.
std::string PackVersions(const std::filesystem::path& folder);

// A path as UTF-8, for the player's eyes.
std::string Shown(const std::filesystem::path& path);

}
