// Starts the game program and waits for it.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/lock.h"

#include <string>
#include <utility>
#include <vector>

namespace launcher {

struct ProcessRequest {
    stdfs::path program;
    stdfs::path folder; // its working folder
    stdfs::path log; // gets everything it prints
    std::vector<std::pair<std::string, std::string>> variables; // on top of our own; values as the game reads them
    const FileLock* lock = nullptr; // the child keeps it as long as it runs
};

struct ProcessEnd {
    bool started = false;
    std::string error; // why it did not start
    int exitCode = 0; // on Linux 128 + the signal when one ended it
    bool crashed = false;
    std::string how; // "signal 11", "error 0xC0000005"
};

// Returns when the program has ended.
ProcessEnd RunProcess(const ProcessRequest& request);

}
