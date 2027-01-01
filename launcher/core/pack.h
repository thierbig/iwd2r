// The HD pack: fetched in parts, kept in packs/, brought up to date with only
// what changed. docs/launcher-hd-pack.md says why it is done this way;
// pipeline/pack_release.py in thierbig/iwd2r-hd-pack writes what is read here.
//
//   packs/hd/areas/        one folder per part, as the game reads them
//   packs/creatures/
//   packs/maps.json        what is in such a folder: one file per part
//   packs/new/maps/        a part's new files until all of them are here
//   packs/new/maps.json    there when they are: the change can begin, and
//                          once it has begun it is always brought to its end
//   packs/changing/maps/   the part's folder while its files change
//   packs/gone/            a removed part until it is deleted
//
// The index, iwd2r-hd-pack.txt, is signed (signed.h):
//
//   { "what": "iwd2r hd pack", "format": 1, "number": 3, "launcher": "0.1.0",
//     "notes": [ "..." ], "parts": [ {
//       "id": "maps", "name": "Maps", "about": "...", "folder": "hd/areas",
//       "version": 3, "game": "0.1.0", "files": 18, "bytes": 1,
//       "download": 1, "list": { "name": "download/hd-3/maps-0a1b2c3d.json",
//                                "size": 1, "sha256": "..." } } ] }
//
// and each part's list, known by its hash:
//
//   { "bundles": [ [ "download/hd-3/maps-3-1.pack", 1 ] ],
//     "files": [ [ "AR1000.HDT", 1, "<sha256>", 0, 0 ] ] }
//
// a file's size, its hash, its bundle and its first byte in there.
#pragma once

#include "launcher/core/copy.h"
#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/release.h"
#include "launcher/core/result.h"
#include "launcher/core/system.h"
#include "launcher/core/version.h"

#include <cstdint>
#include <map>
#include <mutex>
#include <string>
#include <vector>

namespace launcher {

struct PackSource {
    std::string page; // for people
    std::string url; // of the releases, without a slash at the end; empty: no pack
    std::string key; // the public key; empty: no pack
    // How long to wait before try 2, 3 and so on after nothing came; that
    // many tries are made.
    std::vector<int> waits = { 1000, 2000, 4000, 8000 }; // milliseconds
};

// What is built in (launcher/CMakeLists.txt).
PackSource OurPack();

// The index's name on the release page.
extern const char* const kPackIndex;

struct PackPart {
    std::string id; // "maps"
    std::string name; // "Maps"
    std::string about; // one line for the player
    std::string folder; // below packs/: "hd/areas"
    int version = 0; // the number of the pack that changed it last
    Version game; // the oldest iwd2r that can show it
    uint64_t files = 0;
    uint64_t bytes = 0; // on the disk
    bool optional = false; // only for who marks it, not for who takes the pack
    uint64_t download = 0; // the same, but for files that are there twice
    ReleaseFile list; // its name is the way below PackSource::url
};

struct PackIndex {
    int number = 0;
    std::vector<std::string> notes;
    std::vector<PackPart> parts;

    const PackPart* Find(const std::string& id) const;
};

struct PackFile {
    std::string name;
    uint64_t size = 0;
    std::string sha256;
    size_t bundle = 0;
    uint64_t at = 0;
};

struct PackList {
    std::vector<std::pair<std::string, uint64_t>> bundles; // name and size
    std::vector<PackFile> files;
};

// A part that is in place.
struct InstalledPart {
    PackPart part;
    int number = 0; // of the pack it came from
    std::vector<PackFile> files; // without their places in the bundles
};

// Refused when anything is wrong with it, OldLauncher when this launcher is
// too old for it.
Result ReadPackIndex(const std::string& text, const PackSource& source, PackIndex& index);
Result ReadPackList(const std::string& text, const PackPart& part, PackList& list);

// One thread may fetch while another one puts parts in place or removes them.
class HdPack {
public:
    explicit HdPack(System& system)
        : m_system(system)
    {
    }

    // Reads what is in packs/ and clears away what a removal left.
    void Open(const stdfs::path& folder);
    std::vector<InstalledPart> Installed() const;
    // Whether a part lies in this folder ("hd/areas") or below it ("hd").
    bool Has(const std::string& folder) const;
    stdfs::path Folder() const { return m_folder; }

    // Asks for the newest index. Refused when it is older than what is here.
    Result Look(const PackSource& source, Job& job, PackIndex& index) const;
    // How much each part needs to be complete and as in the index; 0 when it
    // is. Asks for the lists of the parts that are here and outdated.
    Result Costs(const PackSource& source, const PackIndex& index, Job& job, std::map<std::string, uint64_t>& bytes) const;

    // Fetches what these parts lack. Nothing the game reads changes: a part
    // that is complete waits for Place.
    Result Fetch(const PackSource& source, const PackIndex& index, const std::vector<std::string>& ids, Job& job) const;
    // The parts that wait for Place, and those a stopped Fetch was asked for.
    std::vector<std::string> Waiting() const;
    std::vector<std::string> Unfinished() const;
    uint64_t UnfinishedBytes() const;
    void DropUnfinished() const;

    // The rest needs the locks of both games.
    // Puts every waiting part in place, also one a power cut stopped at.
    Result Place(Job& job);
    Result Remove(const std::vector<std::string>& ids, Job& job);
    // Reads every file. A damaged one is taken away, so that the game shows
    // its own art instead; Fetch brings it again.
    Result Check(Job& job, RepairReport& report);

private:
    struct Plan;

    stdfs::path PartFolder(const PackPart& part) const { return (m_folder / FromUtf8(part.folder)).make_preferred(); }
    stdfs::path PartFile(const std::string& id) const { return m_folder / (id + ".json"); }
    stdfs::path NewFolder(const std::string& id) const { return m_folder / "new" / id; }
    stdfs::path NewFile(const std::string& id) const { return m_folder / "new" / (id + ".json"); }
    stdfs::path ChangingFolder(const std::string& id) const { return m_folder / "changing" / id; }

    int Number() const; // the newest pack that was ever in place
    std::optional<InstalledPart> Current(const std::string& id) const;
    Result GetList(const PackSource& source, const PackPart& part, Job& job, PackList& list) const;
    // Compares a list with the disk.
    Plan MakePlan(const PackPart& part, const PackList& list) const;
    Result Staged(Plan& plan, Job& job) const;
    Result Download(const PackSource& source, Plan& plan, uint64_t& done, Job& job) const;
    Result Complete(const PackIndex& index, Plan& plan, Job& job) const;
    Result PlaceOne(const std::string& id, Job& job);

    stdfs::path m_folder;
    System& m_system;
    mutable std::mutex m_mutex; // of m_installed
    std::vector<InstalledPart> m_installed;
};

}
