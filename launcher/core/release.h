// Our own releases. Each one on the release page has a list of its files,
// signed with a key (Ed25519) whose public half is in the launcher; nothing
// that isn't on such a list, byte for byte, is ever used. The list, one for
// all systems, is what the launcher asks for to see whether there is a newer
// version. tools/release_pack.py writes it.
//
//   iwd2r-signature-1 <128 hexadecimal digits>\n
//   { "what": "iwd2r release", "format": 1, "version": "1.0.3",
//     "launcher": "1.0.0", "save_format": 1, "notes": [ "..." ],
//     "systems": { "linux-x64": {
//       "archive": { "name": "...zip", "size": 1, "sha256": "..." },
//       "files": [ { "name": "program/iwd2r", "size": 1, "sha256": "..." } ] } } }
//
// The names are the archive's. In a version's folder, and in Release::files,
// they are without "program/" (NameInVersion).
//
// The signature is over every byte after the first line.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"
#include "launcher/core/system.h"
#include "launcher/core/version.h"

#include <cstdint>
#include <string>
#include <vector>

namespace launcher {

struct ReleaseFile {
    std::string name; // UTF-8, forward slashes
    uint64_t size = 0;
    std::string sha256;
};

struct Release {
    Version version;
    Version launcher; // the oldest one that can install it
    int saveFormat = 0;
    std::vector<std::string> notes; // what changed, a line each
    ReleaseFile archive; // a ZIP file with exactly these files
    std::vector<ReleaseFile> files;
    std::string text; // the signed list as it came

    const ReleaseFile* Find(const std::string& name) const;
    uint64_t Bytes() const; // of all files
};

struct ReleaseSource {
    std::string page; // for people: "github.com/thierbig/iwd2r"
    std::string url; // of its releases, without a slash at the end
    std::string key; // the public key, 64 hexadecimal digits; empty: no updates
    std::string system; // "windows-x64"
};

// What is built in (launcher/CMakeLists.txt).
ReleaseSource OurReleases();

// The signed list's name on the release page, and in a version's folder.
extern const char* const kReleaseList;

// Verifies the signature and only then reads the list. Refused when anything
// is wrong with it, OldLauncher when this launcher is too old to install it;
// the rest is filled in then too, but for the files of a later format.
Result ReadRelease(const std::string& text, const ReleaseSource& source, Release& release);

// Asks for the newest release. The request says nothing but the address.
Result FetchRelease(const ReleaseSource& source, System& system, Job& job, Release& release);

// The address of one of its files.
std::string ReleaseUrl(const ReleaseSource& source, const Release& release, const std::string& file);

// Whether folder holds every file of the list as it should be. Damaged with
// the first wrong one, Stopped.
Result CheckRelease(const Release& release, const stdfs::path& folder, Job* job = nullptr);

}
