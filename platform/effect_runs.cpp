#include "platform/effect_runs.h"

#include <array>
#include <atomic>
#include <cstdio>
#include <map>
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

    std::atomic<bool> g_anyStopped { false };
    std::mutex g_mutex;
    // The game time each creature was last stopped at.
    std::map<long, unsigned long> g_stopped;
    std::set<std::pair<long, std::string>> g_reported;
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

int Limit(long id, unsigned long gameTime)
{
    if (!g_anyStopped) {
        return kMaxRuns;
    }
    std::lock_guard<std::mutex> lock(g_mutex);
    const auto it = g_stopped.find(id);
    return it != g_stopped.end() && it->second == gameTime ? kMaxRunsAgain : kMaxRuns;
}

bool Stopped(long id, unsigned long gameTime, const std::string& name)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    g_stopped[id] = gameTime;
    g_anyStopped = true;
    if (!g_reported.insert({ id, name }).second) {
        return false;
    }
    std::fprintf(stderr, "%s\n", StoppedLine(id, name).c_str());
    return true;
}

}
