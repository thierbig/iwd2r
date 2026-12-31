// Installs IWD2EE, by the IWD2EE team, on a clean copy of the game: the mod
// from its own page, WeiDU (its installer program) from WeiDU's, both of a
// known size and hash. Of both, only the names of the parts come with iwd2r.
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
    std::string release; // the version as its players know it
    std::string revision; // which one exactly; a copy remembers it
    // GitHub packs this archive itself and may do it differently one day. The
    // files in it are pinned as well: ModContent of the known archive. Empty
    // for "only the exact archive".
    std::string modContent;
    Download weidu;
    std::string weiduProgram; // the program's name in its archive
};

// The revision of every copy made before copies remembered it. Stays as it is.
constexpr char kFirstRevision[] = "60de546";

// IWD2EE's final release and the WeiDU for this system.
Iwd2eeSources PinnedSources();

// One part (WeiDU says component) of IWD2EE, by its number there.
struct Iwd2eePart {
    int number = 0;
    int group = 0; // only one part of a group can be installed; 0 for none
    int needs = 0; // another part's number, or 0
    bool recommended = false;
    // In the mod's own words. The release is pinned, so they are known before
    // anything is downloaded.
    const char* name = "";
    const char* question = ""; // what the parts of a group answer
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

// The hash of the mod's files in an archive: SHA-256 over one line per file,
// "name size sha256\n", sorted by name; the names without the archive's own
// top folder. Packing doesn't change it. Only reads.
Result ModContent(const stdfs::path& archive, Job& job, std::string& hash);

// Fetches IWD2EE and WeiDU into downloads, unless they are there.
Result FetchIwd2ee(const Iwd2eeSources& sources, const stdfs::path& downloads, System& system, Job& job);

// How far the installer is. Its parts take from nothing to a minute, so the
// parts alone say little: this knows how long each one took on a PC of 2024
// and learns from the finished ones how fast this one is. now is any clock's,
// in seconds.
class PartClock {
public:
    explicit PartClock(const std::vector<int>& parts);
    void Begin(size_t part, double now); // the part's place in the list
    double Done(double now); // 0 to 1, never back
    double Left(double now) const; // seconds

private:
    double Pace(double now) const;
    double Share(double now) const; // of the running part, below 1

    std::vector<double> m_seconds;
    double m_whole = 0;
    size_t m_part = 0;
    double m_before = 0; // what the finished parts should have taken
    double m_took = 0; // and what they took
    double m_since = -1; // when the running one began
    double m_high = 0;
};

struct Iwd2eeInstall {
    Iwd2eeSources sources;
    stdfs::path downloads;
    stdfs::path game; // a clean copy, with iwd2.exe; it is changed
    std::vector<int> parts; // in order
    int language = 0; // WeiDU language index in iwd2ee.tp2
    stdfs::path log; // everything WeiDU prints
    const FileLock* lock = nullptr; // WeiDU keeps it as long as it runs
};

// Runs the installer and compares WeiDU's own list with what was asked. A
// game where this failed is good for nothing.
Result InstallIwd2ee(const Iwd2eeInstall& install, Job& job);

// A WeiDU.log without the lines of DDrawFix, however its file is named there.
std::string WithoutDdrawFix(const std::string& log);

// The numbers of IWD2EE's parts in a WeiDU.log, in order.
std::vector<int> PartsInWeiduLog(const std::string& log);

// Whether the engine takes this game for one with IWD2EE.
bool HasIwd2ee(const stdfs::path& game);

}
