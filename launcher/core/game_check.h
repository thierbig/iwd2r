// Looks at a folder and says what it is: Icewind Dale II or not, complete or
// not, which version, clean or modded. Only reads.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"

#include <cstdint>
#include <string>
#include <vector>

namespace launcher {

// One archive CHITIN.KEY names, with its unpacked size.
struct KeyArchive {
    std::string name; // forward slashes, relative to the game or a CD folder
    uint32_t size = 0;
};

// The archives of a CHITIN.KEY; false when data is not a whole KEY file.
bool ParseKey(const std::string& data, std::vector<KeyArchive>& archives);

// The parts WeiDU.log lists as installed, one line per mod:
// "IWD2EE (49 parts)". Lines of removed parts are comments and do not count.
std::vector<std::string> ModsInWeiduLog(const std::string& log);

// "2.01" from the exe's version block ("2, 0, 1, 0"); empty when it has none.
std::string ExeVersion(const std::string& exe);

struct GameReport {
    Code code = Code::NotAGame; // Ok when it can be copied and played
    std::string folder; // the game's folder, which may lie above or below the one asked for
    std::string version; // "2.01", or empty when the exe does not tell
    uint32_t tlkLanguage = 0; // language ID in dialog.tlk
    bool modded = false;
    bool iwd2ee = false;
    bool otherLanguage = false; // archives that are whole but not the English ones
    std::string summary; // one sentence for the player
    std::vector<std::string> problems; // why it cannot be used
    std::vector<std::string> mods; // why it counts as modded
    std::vector<std::string> notes; // worth knowing, harmless
};

// folder may also be a file inside the game, a folder inside it (Data), or the
// folder that holds it. thorough also walks through the compressed archives,
// which finds one that was cut short; it takes a few seconds. When job is asked
// to stop, the report's code is Stopped.
GameReport CheckGame(const stdfs::path& folder, bool thorough = false, const Job* job = nullptr);

// Whether the folder has a CHITIN.KEY and is Icewind Dale II's by its other
// files. Fast: for the search.
bool LooksLikeGame(const stdfs::path& folder);

}
