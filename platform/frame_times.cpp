#include "platform/frame_times.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <vector>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif

namespace platform::frame_times {

namespace {

    const size_t kParts = static_cast<size_t>(Part::Count);
    const char* const kNames[kParts] = { "world", "map", "note", "read", "coarse", "visible", "fine", "layer", "put", "present", "compose", "picture", "show" };

    int Every()
    {
        const char* const v = std::getenv("IWD2R_FRAME_TIMES");
        return v == nullptr ? 0 : std::max(std::atoi(v), 1);
    }

    const int g_every = Every();

    struct Spent {
        uint64_t wall = 0;
        uint64_t cpu = 0;
    };
    std::array<Spent, kParts> g_frame {};
    std::array<std::vector<Spent>, kParts> g_frames;
    uint64_t g_processWas = 0;

    // Nanoseconds.
    uint64_t Wall() { return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()); }

#ifdef _WIN32
    // This thread's cycles: its times have the resolution of the scheduler.
    uint64_t Cpu()
    {
        ULONG64 cycles = 0;
        ::QueryThreadCycleTime(::GetCurrentThread(), &cycles);
        return cycles;
    }
    uint64_t Process()
    {
        ULONG64 cycles = 0;
        ::QueryProcessCycleTime(::GetCurrentProcess(), &cycles);
        return cycles;
    }
    // Cycles a nanosecond, from the frequency the cycle counter has.
    double Rate()
    {
        static const double rate = [] {
            const uint64_t wall = Wall();
            const uint64_t cycles = __rdtsc();
            while (Wall() - wall < 20000000) {
            }
            return static_cast<double>(__rdtsc() - cycles) / static_cast<double>(Wall() - wall);
        }();
        return rate;
    }
#else
    uint64_t Clock(clockid_t id)
    {
        timespec t {};
        clock_gettime(id, &t);
        return static_cast<uint64_t>(t.tv_sec) * 1000000000u + static_cast<uint64_t>(t.tv_nsec);
    }
    uint64_t Cpu() { return Clock(CLOCK_THREAD_CPUTIME_ID); }
    uint64_t Process() { return Clock(CLOCK_PROCESS_CPUTIME_ID); }
    double Rate() { return 1; }
#endif

    double Middle(std::vector<Spent>& frames, uint64_t Spent::*what)
    {
        const auto half = frames.begin() + static_cast<ptrdiff_t>(frames.size() / 2);
        std::nth_element(frames.begin(), half, frames.end(), [what](const Spent& a, const Spent& b) { return a.*what < b.*what; });
        return static_cast<double>((*half).*what) / 1e6;
    }

}

bool g_on = g_every > 0;

void Scope::Begin(Part part)
{
    m_open = true;
    m_part = part;
    m_wall = Wall();
    m_cpu = Cpu();
}

void Scope::End()
{
    Spent& s = g_frame[static_cast<size_t>(m_part)];
    s.cpu += Cpu() - m_cpu;
    s.wall += Wall() - m_wall;
}

void EndFrame()
{
    if (!g_on)
        return;
    if (g_frame[static_cast<size_t>(Part::World)].wall != 0) {
        for (size_t i = 0; i < kParts; i++)
            g_frames[i].push_back(g_frame[i]);
    }
    g_frame = {};
    if (g_frames[0].size() < static_cast<size_t>(g_every))
        return;
    const uint64_t process = Process();
    std::fprintf(stderr, "frame times, wall/own processor ms:");
    for (size_t i = 0; i < kParts; i++) {
        std::fprintf(stderr, " %s %.2f/%.2f", kNames[i], Middle(g_frames[i], &Spent::wall), Middle(g_frames[i], &Spent::cpu) / Rate());
        g_frames[i].clear();
    }
    std::fprintf(stderr, " process %.2f\n", static_cast<double>(process - g_processWas) / 1e6 / Rate() / g_every);
    g_processWas = process;
}

}
