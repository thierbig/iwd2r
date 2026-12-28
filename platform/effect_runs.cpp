#include "platform/effect_runs.h"

#include <array>
#include <cstdio>
#include <mutex>
#include <set>
#include <utility>

namespace platform::effect_runs {

namespace {

    // The last opcodes that asked, on this thread. At the limit they all come from
    // the creature whose list is running.
    constexpr size_t kRemembered = 16;
    thread_local std::array<unsigned, kRemembered> t_asked;
    thread_local size_t t_count = 0;

}

void Asked(unsigned opcode)
{
    t_asked[t_count++ % kRemembered] = opcode;
}

std::string StoppedLine(long id, const std::string& name)
{
    std::set<unsigned> opcodes;
    for (size_t i = 0; i < kRemembered && i < t_count; i++) {
        opcodes.insert(t_asked[i]);
    }
    std::string line = "iwd2r: the effects of " + (name.empty() ? "a creature" : name)
        + " (" + std::to_string(id) + ") keep adding each other, stopped after "
        + std::to_string(kMaxRuns) + " runs; opcodes";
    for (unsigned opcode : opcodes) {
        line += " " + std::to_string(opcode);
    }
    return line;
}

bool ReportStopped(long id, const std::string& name)
{
    static std::mutex mutex;
    static std::set<std::pair<long, std::string>> reported;
    std::lock_guard<std::mutex> lock(mutex);
    if (!reported.insert({ id, name }).second) {
        return false;
    }
    std::fprintf(stderr, "%s\n", StoppedLine(id, name).c_str());
    return true;
}

}
