// Unpacks a ZIP file into a folder. It takes plain files only: an entry that
// is a link, that leads out of the folder or that names a file twice makes
// the whole archive unusable, before anything of it is written.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"

#include <functional>
#include <string>

namespace launcher {

struct UnpackRequest {
    stdfs::path archive;
    stdfs::path folder;
    // The name below folder for an entry, or nothing to leave it out. Without
    // a function every file keeps its name.
    std::function<std::string(const std::string& name)> choose;
    // Changes a file's content before it is written.
    std::function<void(const std::string& name, std::string& data)> change;
};

// Hands every chosen file to visit, content and all, without writing any.
// The names are checked first, as for Unpack.
Result ReadZip(const UnpackRequest& request, const std::string& doing, Job& job, const std::function<Result(const std::string& name, std::string& data)>& visit);

// The job counts the unpacked bytes.
Result Unpack(const UnpackRequest& request, const std::string& doing, Job& job);

// Whether name is a relative path that stays in its folder on every system.
bool SafeEntryName(const std::string& name);

}
