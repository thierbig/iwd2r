// Finds the newest version of a mod on its GitHub page and fetches it. It
// asks as anyone would: without a key or an account, and says nothing about
// the player.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"
#include "launcher/core/system.h"

#include <cstdint>
#include <optional>
#include <string>

namespace launcher {

constexpr char kGitHub[] = "https://api.github.com";

struct GitHubPlace {
    std::string owner;
    std::string name;
    std::string release; // a release's own page was given; empty: the newest
    std::string Page() const { return "https://github.com/" + owner + "/" + name; }
};
// Understands "github.com/owner/name" with all that a browser may have around
// it. Nothing for other addresses.
std::optional<GitHubPlace> ReadGitHub(const std::string& address);

struct GitHubRelease {
    std::string name; // "v18"; of a page without releases "2026-03-04 1a2b3c4"
    std::string file; // the archive's name
    std::string url;
    uint64_t size = 0; // 0: not known
    std::string sha256; // may be empty
};
// The .iemod of the release, else its .zip for this system or for all, else
// the ZIP of its files as they lie there. api is kGitHub; the tests have
// their own.
Result FindOnGitHub(const GitHubPlace& place, const std::string& api, System& system, Job& job, GitHubRelease& release);
// Into folder, which is made. path is the file.
Result FetchFromGitHub(const GitHubPlace& place, const GitHubRelease& release, const stdfs::path& folder, System& system, Job& job, stdfs::path& path);

}
