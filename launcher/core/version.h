// The game program's versions: versions/<number>/iwd2r. Two or more can be
// there; state.json says which one is played.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/result.h"

#include <array>
#include <optional>
#include <string>
#include <vector>

namespace launcher {

struct Version {
    std::array<int, 3> numbers {};

    static std::optional<Version> Parse(const std::string& text);
    std::string Text() const;
    bool operator==(const Version& other) const { return numbers == other.numbers; }
    bool operator<(const Version& other) const { return numbers < other.numbers; }
};

struct InstalledVersion {
    Version version;
    stdfs::path folder;
    stdfs::path program;
};

// "iwd2r.exe" on Windows, "iwd2r" elsewhere.
extern const char* const kProgramName;
// "Icewind Dale II Resurrected", with ".exe" on Windows: what the player starts.
extern const char* const kLauncherName;

// What a player unpacks shows only the launcher; the rest lies in a folder
// beside it. A version's own folder has everything in one place.
extern const char* const kProgramFolder; // "program"
// "program/iwd2r.exe" is "iwd2r.exe" there; other names stay as they are.
std::string NameInVersion(const std::string& name);

// The whole versions below folder, oldest first. A folder without the
// program, or with another name than a number, does not count.
std::vector<InstalledVersion> ListVersions(const stdfs::path& versions);

// Puts a copy of program into versions/<version>/, proven by its hash, and
// with it the iwd2ee folder beside it, if there is one; does nothing when the
// same program is there already.
Result AddVersion(const stdfs::path& versions, const Version& version, const stdfs::path& program);

// Whether the program can play IWD2EE: it was built with that option, and
// its own Lua files lie beside it (docs/iwd2ee.md).
bool PlaysIwd2ee(const stdfs::path& program);

}
