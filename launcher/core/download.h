// Fetches a file whose size and SHA-256 are known beforehand. It goes on
// where an earlier try stopped, and only a file that is exactly the expected
// one ever gets its name.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"
#include "launcher/core/system.h"

#include <cstdint>
#include <functional>
#include <string>

namespace launcher {

struct Download {
    std::string name; // "IWD2EE", for the player
    std::string page; // "github.com/RedChimera/IWD2EE", for the player
    std::string url;
    std::string file; // its name in the downloads folder
    uint64_t size = 0;
    std::string sha256;
    // For an archive the server packs anew each time: says whether a file
    // with another size or hash holds the expected content all the same. It
    // only reads the file. None for "only the exact file".
    std::function<bool(const stdfs::path& file, Job& job)> sameContent = {};
};

// Nothing is downloaded when folder has the file already, also when the
// player put it there himself.
Result Fetch(const Download& download, const stdfs::path& folder, System& system, Job& job);

}
