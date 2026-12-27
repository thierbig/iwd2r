// Installs IWD2EE, by the IWD2EE team, on a clean copy of the game: the mod
// from its own page, WeiDU (its installer program) from WeiDU's, both of a
// known size and hash. Nothing of either comes with iwd2r.
#pragma once

#include "launcher/core/download.h"
#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/lock.h"
#include "launcher/core/result.h"
#include "launcher/core/system.h"

#include <string>
#include <vector>

namespace launcher {

struct Iwd2eeSources {
    Download mod;
    // GitHub packs this archive itself and may do it differently one day. The
    // files in it are pinned as well: ModContent of the known archive. Empty
    // for "only the exact archive".
    std::string modContent;
    Download weidu;
    std::string weiduProgram; // the program's name in its archive
};

// IWD2EE's final release and the WeiDU for this system.
Iwd2eeSources PinnedSources();

// One part (WeiDU says component) of IWD2EE, by its number there.
struct Iwd2eePart {
    int number = 0;
    int group = 0; // only one part of a group can be installed; 0 for none
    int needs = 0; // another part's number, or 0
    bool recommended = false;
};

// All of them, in the order they are installed. The core comes first, and
// every other part needs it.
extern const std::vector<Iwd2eePart> kIwd2eeParts;
constexpr int kIwd2eeCore = 1000;

std::vector<int> RecommendedParts();

// Sorts a choice, adds the core and drops doubles. Says what is wrong with
// it: a number that doesn't exist, two parts of a group, a part without the
// one it needs. Empty when all is well.
std::string PutInOrder(std::vector<int>& parts);

// What a part is called, read from the download.
struct PartName {
    int number = 0;
    std::string name;
    std::string group; // the question a group answers
};

// The hash of the mod's files in an archive: SHA-256 over one line per file,
// "name size sha256\n", sorted by name; the names without the archive's own
// top folder. Packing doesn't change it. Only reads.
Result ModContent(const stdfs::path& archive, Job& job, std::string& hash);

// Fetches IWD2EE and WeiDU into downloads, unless they are there.
Result FetchIwd2ee(const Iwd2eeSources& sources, const stdfs::path& downloads, System& system, Job& job);
// Needs both downloads. Work goes into the folder parts below downloads.
Result ReadPartNames(const Iwd2eeSources& sources, const stdfs::path& downloads, Job& job, std::vector<PartName>& names);

struct Iwd2eeInstall {
    Iwd2eeSources sources;
    stdfs::path downloads;
    stdfs::path game; // a clean copy, with iwd2.exe; it is changed
    std::vector<int> parts; // in order
    stdfs::path log; // everything WeiDU prints
    const FileLock* lock = nullptr; // WeiDU keeps it as long as it runs
};

// Runs the installer and compares WeiDU's own list with what was asked. A
// game where this failed is good for nothing.
Result InstallIwd2ee(const Iwd2eeInstall& install, Job& job);

// The numbers of IWD2EE's parts in a WeiDU.log, in order.
std::vector<int> PartsInWeiduLog(const std::string& log);

// Whether the engine takes this game for one with IWD2EE.
bool HasIwd2ee(const stdfs::path& game);

}
