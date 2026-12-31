#include "platform/affinity.h"

#ifdef _WIN32
// Only this file includes <windows.h>: the shim's own Win32 declarations
// (win32_api.h) would clash with it.
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#elif !defined(__APPLE__)
#include <sched.h>
#include <sys/syscall.h>
#include <unistd.h>
#endif

#include <mutex>
#include <set>

namespace platform {

namespace {

#ifdef _WIN32
    using Cpus = DWORD_PTR;

    uint64_t ThisThread() { return ::GetCurrentThreadId(); }

    bool Put(uint64_t id, const Cpus& cpus)
    {
        const HANDLE thread = ::OpenThread(THREAD_SET_INFORMATION | THREAD_QUERY_INFORMATION, FALSE, static_cast<DWORD>(id));
        if (thread == nullptr)
            return false;
        const bool done = ::SetThreadAffinityMask(thread, cpus) != 0;
        ::CloseHandle(thread);
        return done;
    }

    Cpus All()
    {
        DWORD_PTR own = 0;
        DWORD_PTR system = 0;
        return ::GetProcessAffinityMask(::GetCurrentProcess(), &own, &system) && own != 0 ? own : ~DWORD_PTR(0);
    }

    Cpus Of(uint64_t mask) { return static_cast<DWORD_PTR>(mask); }
#elif defined(__APPLE__)
    // macOS has no binding affinity API (Apple Silicon ignores even the
    // THREAD_AFFINITY_POLICY hint), so the mask is accepted and not applied.
    struct Cpus { };
    uint64_t ThisThread() { return 0; }
    bool Put(uint64_t, const Cpus&) { return true; }
    Cpus All() { return {}; }
    Cpus Of(uint64_t) { return {}; }
#else
    using Cpus = cpu_set_t;

    uint64_t ThisThread() { return static_cast<uint64_t>(::syscall(SYS_gettid)); }

    bool Put(uint64_t id, const Cpus& cpus) { return sched_setaffinity(static_cast<pid_t>(id), sizeof(cpus), &cpus) == 0; }

    Cpus All()
    {
        cpu_set_t set;
        CPU_ZERO(&set);
        sched_getaffinity(0, sizeof(set), &set);
        return set;
    }

    Cpus Of(uint64_t mask)
    {
        cpu_set_t set;
        CPU_ZERO(&set);
        for (int cpu = 0; cpu < 64 && cpu < CPU_SETSIZE; cpu++) {
            if (mask & (uint64_t(1) << cpu))
                CPU_SET(cpu, &set);
        }
        if (mask == 1) {
            // The engine wants one CPU, not the first one: the one the
            // scheduler has it on. Several games at once would otherwise share
            // CPU 0.
            const int cpu = sched_getcpu();
            if (cpu >= 0 && cpu < CPU_SETSIZE) {
                CPU_ZERO(&set);
                CPU_SET(cpu, &set);
            }
        }
        return set;
    }
#endif

    struct State {
        std::mutex mutex;
        std::set<uint64_t> threads; // the engine's
        bool pinned = false;
        Cpus engine {};
        Cpus all {}; // what the process had before
    };

    // Never destroyed: threads end after the static objects.
    State& S()
    {
        static State& state = *new State;
        return state;
    }

}

bool SetEngineAffinity(uint64_t mask)
{
    if (mask == 0)
        return false;
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    const Cpus all = s.pinned ? s.all : All();
    const Cpus engine = Of(mask);
    const uint64_t own = ThisThread();
    if (!Put(own, engine))
        return false;
    s.all = all;
    s.engine = engine;
    s.pinned = true;
    s.threads.insert(own);
    for (const uint64_t id : s.threads)
        Put(id, engine);
    return true;
}

EngineThread::EngineThread()
    : m_id(ThisThread())
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    s.threads.insert(m_id);
    if (s.pinned)
        Put(m_id, s.engine);
}

EngineThread::~EngineThread()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    s.threads.erase(m_id);
}

void RunAnywhere()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    if (s.pinned)
        Put(ThisThread(), s.all);
}

LooseThreads::LooseThreads()
    : m_wasPinned(false)
{
#ifndef _WIN32 // there a thread starts with the process's CPUs
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    m_wasPinned = s.pinned && s.threads.count(ThisThread()) != 0;
    if (m_wasPinned)
        Put(ThisThread(), s.all);
#endif
}

LooseThreads::~LooseThreads()
{
    if (!m_wasPinned)
        return;
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    Put(ThisThread(), s.engine);
}

}
