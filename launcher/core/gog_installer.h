// GOG's installer for Windows, for a computer that can't run it: unpacks it
// with innoextract (tools/innoextract.sh builds it into the Mac download).
// What comes out is a game folder like any other that the player owns.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"

namespace launcher {

// innoextract beside the game program; empty when it isn't there.
stdfs::path InstallerTool(const stdfs::path& program);

// By its name and first bytes: "setup_icewind_dale_2_....exe".
bool IsGogInstaller(const stdfs::path& file);

struct UnpackInstaller {
    stdfs::path tool;
    stdfs::path installer; // its ".bin" files lie beside it
    stdfs::path folder; // gets the game; replaced only by a whole one
    stdfs::path log;
};

Result Unpack(const UnpackInstaller& request, Job& job);

}
