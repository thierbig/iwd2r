// What the launcher asks the computer: where games may be, how much room a
// disk has, how large the screen is. An interface, so that tests can answer
// instead.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/http.h"

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace launcher {

class System {
public:
    virtual ~System() = default;
    // Folders the system names as a game's own (GOG's registry entries,
    // Heroic's list). They may be of other games.
    virtual std::vector<stdfs::path> NamedGames() = 0;
    // Folders whose direct children may be games ("C:\GOG Games").
    virtual std::vector<stdfs::path> GameShelves() = 0;
    // Bytes a normal user can still write into folder (which need not exist
    // yet).
    virtual uint64_t FreeSpace(const stdfs::path& folder) = 0;
    virtual Http& Web() = 0;
};

std::unique_ptr<System> RealSystem();

// The usual places on Linux and macOS below a home folder: GOG, Heroic,
// Lutris, Bottles, Wine and Steam's Proton prefixes.
std::vector<stdfs::path> HomeShelves(const stdfs::path& home);
// The usual places inside a Windows drive, or a Wine prefix's drive_c.
std::vector<stdfs::path> DriveShelves(const stdfs::path& drive);
// The install folders in Heroic's gog_store/installed.json.
std::vector<stdfs::path> HeroicGames(const stdfs::path& home);

// Every Icewind Dale II the system knows of, each once, in the order found.
std::vector<stdfs::path> FindGames(System& system);

// Where the launcher keeps its folder unless the player chose another:
// %LOCALAPPDATA%\iwd2r, ~/.local/share/iwd2r-launcher,
// ~/Library/Application Support/iwd2r.
stdfs::path DefaultRoot();
stdfs::path HomeFolder();
// The launcher's own program file.
stdfs::path OwnProgram();
// "Windows 10.0.26100", "Linux 6.6.87": for the crash report.
std::string SystemName();

}
