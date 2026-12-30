// Work that runs on a second thread while the window shows how far it is and
// can ask it to stop.
#pragma once

#include <atomic>
#include <cstdint>
#include <functional>
#include <mutex>
#include <string>

namespace launcher {

struct Progress {
    std::string doing; // "Copying the game"
    std::string file; // the file it is at
    uint64_t done = 0;
    uint64_t total = 0; // 0 while it is not known
    bool bytes = true; // done and total count something else when false
    double left = -1; // seconds it still takes, where that is known; or below 0
};

class Job {
public:
    void Stop() { m_stop = true; }
    bool Stopping() const { return m_stop; }

    void Begin(const std::string& doing, uint64_t total, bool bytes = true);
    void At(const std::string& file);
    void Add(uint64_t bytes);
    void Reach(uint64_t done, double left = -1); // sets it, also back
    Progress Now() const;
    // Sleeps, but not past a stop.
    void Wait(int milliseconds) const;

    // Called from the working thread at every change; for the unattended runs.
    std::function<void(const Progress&)> onChange;

private:
    void Tell();

    std::atomic<bool> m_stop { false };
    mutable std::mutex m_mutex;
    Progress m_progress;
};

}
