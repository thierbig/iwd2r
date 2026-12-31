// Starts a program and waits for it.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/lock.h"

#include <functional>
#include <string>
#include <utility>
#include <vector>

namespace launcher {

struct ProcessRequest {
    stdfs::path program;
    std::vector<std::string> arguments; // UTF-8
    stdfs::path folder; // its working folder
    stdfs::path log; // gets everything it prints
    std::vector<std::pair<std::string, std::string>> variables; // on top of our own; values as the game reads them
    const FileLock* lock = nullptr; // the child keeps it as long as it runs
    // A helper rather than the game: the program and everything it started
    // end when this job is asked to stop, or when the launcher ends.
    const Job* job = nullptr;
    std::function<void()> watch; // with a job: called a few times a second
    // With a job: gives the program a keyboard. Called as often as watch, with
    // the seconds since the program last did anything, or 0 while a program it
    // started runs. What it returns is typed. Without it the program finds the
    // end of its input at once.
    std::function<std::string(double idle)> type;
};

struct ProcessEnd {
    bool started = false;
    bool stopped = false; // by the job
    std::string error; // why it did not start
    int exitCode = 0; // on Linux 128 + the signal when one ended it
    bool crashed = false;
    std::string how; // "signal 11", "error 0xC0000005"
};

// Starts a program that goes on in our place: on Windows beside us, so we have
// to end; elsewhere this process becomes it. Returns only what went wrong
// there, or nothing on Windows once it runs.
std::string BecomeProgram(const stdfs::path& program, const std::vector<std::string>& arguments);

// Returns when the program has ended.
ProcessEnd RunProcess(const ProcessRequest& request);

}
