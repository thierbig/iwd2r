// A small made-up game folder with the shape of Icewind Dale II's, and a
// computer that answers what a test wants. No game data.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/system.h"

#include <cstdint>
#include <map>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace launcher_tests {

namespace stdfs = std::filesystem;

// A new folder below the system's temporary one, with a space and an accent
// in its name; removed at the end.
class TempFolder {
public:
    TempFolder();
    ~TempFolder();
    TempFolder(const TempFolder&) = delete;
    TempFolder& operator=(const TempFolder&) = delete;
    const stdfs::path& Path() const { return m_path; }

private:
    stdfs::path m_path;
};

void Write(const stdfs::path& path, const std::string& data);
std::string Read(const stdfs::path& path);
void WriteKey(const stdfs::path& folder, const std::vector<std::pair<std::string, uint32_t>>& archives);

// Writes a complete, clean 2.01 with two archives in Data, one in CD2/Data,
// a save, a character, and things that must not be copied (exe, manual,
// cache).
void MakeGame(const stdfs::path& folder);

// The name and hash of every file below folder, with its last change.
std::map<std::string, std::string> Snapshot(const stdfs::path& folder);

class FakeSystem : public launcher::System {
public:
    std::vector<stdfs::path> NamedGames() override { return named; }
    std::vector<stdfs::path> GameShelves() override { return shelves; }
    uint64_t FreeSpace(const stdfs::path&) override { return room; }
    launcher::Http& Web() override { return *web; }

    std::vector<stdfs::path> named;
    std::vector<stdfs::path> shelves;
    uint64_t room = 100ull * 1000 * 1000 * 1000;
    std::unique_ptr<launcher::Http> web = launcher::RealHttp();
};

}
