// Which CPU the threads run on. The engine asks for one CPU for its whole
// process (CChitin::InitGraphics, 0x791210): its threads share data without
// locks. Only those threads need it, so they alone get it; ours, the sound's
// and the graphics driver's run anywhere.
//
// A file of its own because on Windows it includes <windows.h>, whose
// declarations clash with the shim's Win32 names; src/ never sees it.
#pragma once

#include <cstdint>

namespace platform {

// Restricts the calling thread and every engine thread, those that live and
// those to come, to the CPUs whose bits are set in mask (bit n is CPU n). On
// Linux a mask of 1, the engine's, is the CPU the thread is on. False when the
// mask selects no usable CPU.
bool SetEngineAffinity(uint64_t mask);

// Lives in a thread that runs engine code (_beginthread, the timers).
class EngineThread {
public:
    EngineThread();
    ~EngineThread();
    EngineThread(const EngineThread&) = delete;
    EngineThread& operator=(const EngineThread&) = delete;

private:
    uint64_t m_id;
};

// First thing in a thread of ours that runs no engine code: any CPU. On Linux
// a thread starts with the CPUs of the one that made it.
void RunAnywhere();

// While it lives, threads that a library starts from this one run anywhere.
class LooseThreads {
public:
    LooseThreads();
    ~LooseThreads();
    LooseThreads(const LooseThreads&) = delete;
    LooseThreads& operator=(const LooseThreads&) = delete;

private:
    bool m_wasPinned;
};

}
