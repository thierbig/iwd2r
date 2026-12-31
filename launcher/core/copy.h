// Copies the player's game into the launcher's folder: only the files the
// engine reads, each proven by its SHA-256, able to go on after any
// interruption. The list of what was copied is also what Repair checks.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"
#include "launcher/core/system.h"

#include <cstdint>
#include <map>
#include <string>
#include <vector>

namespace launcher {

// One file of the copy.
struct CopiedFile {
    std::string name; // UTF-8, forward slashes, relative to the game folder
    uint64_t size = 0;
    int64_t time = 0; // the original's last change, in the system's own unit
    bool changes = false; // the game writes it (INIs, characters, saves)
    std::string hash; // of the original when it was copied
};

// What was copied and from where. While a copy runs each finished file adds
// one line; a half-written last line is ignored when reading.
struct CopyList {
    std::string source;
    std::map<std::string, CopiedFile> files;

    bool Load(const stdfs::path& path);
    bool Save(const stdfs::path& path) const;
    static std::string Line(const CopiedFile& file);
};

// SHA-256 of a file; false when it cannot be read.
bool HashFile(const stdfs::path& path, std::string& hash, Job* job = nullptr);

// Saves and what else the player has in a game's folder reach the disk. Call
// it before a copy takes the old one's place: a power cut right after would
// leave the saves empty.
void FlushPlayersFiles(const stdfs::path& game);

// Copies from to to through "<to>.part", reads the copy back, compares the
// hashes and only then gives it its name. Fills in size, time and hash.
Result CopyOneFile(const stdfs::path& from, const stdfs::path& to, Job* job, CopiedFile& copied);

// The files a copy of source needs, sizes and times filled in, hashes empty.
// withExe adds iwd2.exe, which IWD2EE's installer patches. Cut short when job
// is asked to stop.
std::vector<CopiedFile> PlanCopy(const stdfs::path& source, bool withSaves, const Job* job = nullptr, bool withExe = false);

// Whether the engine writes the file with this name.
bool GameWritesFile(const std::string& name);

struct CopyRequest {
    stdfs::path source;
    stdfs::path target;
    stdfs::path list; // the CopyList's file
    bool withSaves = false;
    // The target is a finished copy: files the game writes stay as they are.
    bool finished = false;
    bool withExe = false;
    uint64_t extraRoom = 0; // for what comes on top of the copy
};

// Makes or completes the copy. Room to spare is asked for first.
Result CopyGame(const CopyRequest& request, System& system, Job& job);

struct RepairReport {
    size_t checked = 0;
    std::vector<std::string> repaired;
    std::vector<std::string> lost; // damaged and not to be had again
};

// Compares every file of the copy with the list and fetches damaged and
// missing ones from the original again.
Result RepairGame(const stdfs::path& target, const stdfs::path& list, Job& job, RepairReport& report);

// Lists every file of a finished game folder with its hash, for Repair, which
// takes from source what is still the same there. IWD2EE's own folder, with
// its installer's backups, is no part of it.
Result ListGame(const stdfs::path& game, const std::string& source, const stdfs::path& list, Job& job);

// Kept free for saves, the cache and a last bit of air.
constexpr uint64_t kSpareRoom = 300u * 1000u * 1000u;

}
