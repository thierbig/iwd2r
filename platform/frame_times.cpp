#include "platform/frame_times.h"

#include <algorithm>
#include <array>
#include <atomic>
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
    const char* const kNames[kParts] = { "world", "map", "note", "read", "coarse", "visible", "fine", "layer", "put", "present", "compose", "picture", "light", "show", "frame", "logic" };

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
    // World and Present together: of all the frames, and the slowest one's parts.
    uint64_t g_drawn = 0;
    uint64_t g_slowest = 0;
    std::array<Spent, kParts> g_slow {};
    uint64_t g_processWas = 0;
    uint64_t g_wallWas = 0;
    // The AI thread's, until the next frame takes them.
    std::atomic<uint64_t> g_logicWall { 0 };
    std::atomic<uint64_t> g_logicCpu { 0 };
    std::atomic<uint64_t> g_ticks { 0 };
    // Since the last line.
    std::atomic<uint64_t> g_logicAll { 0 };
    std::atomic<uint64_t> g_logicMost { 0 };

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
        if (frames.empty())
            return 0;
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
    if (m_part == Part::Logic) {
        const uint64_t took = Wall() - m_wall;
        g_logicCpu += Cpu() - m_cpu;
        g_logicWall += took;
        g_logicAll += took;
        g_logicMost = std::max(g_logicMost.load(), took);
        g_ticks++;
        return;
    }
    Spent& s = g_frame[static_cast<size_t>(m_part)];
    s.cpu += Cpu() - m_cpu;
    s.wall += Wall() - m_wall;
}

void EndFrame()
{
    if (!g_on)
        return;
    if (g_frame[static_cast<size_t>(Part::World)].wall != 0) {
        g_frame[static_cast<size_t>(Part::Logic)] = { g_logicWall.exchange(0), g_logicCpu.exchange(0) };
        // By what it took in all: the picture itself is over after this, so the
        // whole frame's time is the last one's.
        const uint64_t took = g_frame[static_cast<size_t>(Part::World)].wall + g_frame[static_cast<size_t>(Part::Present)].wall;
        g_drawn += took;
        if (took > g_slowest) {
            g_slowest = took;
            g_slow = g_frame;
        }
        for (size_t i = 0; i < kParts; i++) {
            // Smooth Motion's extra frames have no update.
            if (i < static_cast<size_t>(Part::Frame) || g_frame[i].wall != 0)
                g_frames[i].push_back(g_frame[i]);
        }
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
    const uint64_t wall = Wall();
    const uint64_t ticks = g_ticks.exchange(0);
    const double seconds = static_cast<double>(wall - g_wallWas) / 1e9;
    std::fprintf(stderr, " process %.2f pictures %.1f/s ticks %.1f/s, logic on average %.2f and at most %.2f\n", static_cast<double>(process - g_processWas) / 1e6 / Rate() / g_every,
        g_every / seconds, static_cast<double>(ticks) / seconds, static_cast<double>(g_logicAll.exchange(0)) / 1e6 / static_cast<double>(std::max<uint64_t>(ticks, 1)),
        static_cast<double>(g_logicMost.exchange(0)) / 1e6);
    std::fprintf(stderr, "slowest frame, world and present %.2f (on average %.2f):", static_cast<double>(g_slowest) / 1e6, static_cast<double>(g_drawn) / 1e6 / g_every);
    for (size_t i = 0; i < kParts; i++)
        std::fprintf(stderr, " %s %.2f/%.2f", kNames[i], static_cast<double>(g_slow[i].wall) / 1e6, static_cast<double>(g_slow[i].cpu) / 1e6 / Rate());
    std::fprintf(stderr, "\n");
    g_slowest = 0;
    g_drawn = 0;
    g_processWas = process;
    g_wallWas = wall;
}

}
