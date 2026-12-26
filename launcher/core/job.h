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
    uint64_t done = 0; // bytes
    uint64_t total = 0; // 0 while it is not known
};

class Job {
public:
    void Stop() { m_stop = true; }
    bool Stopping() const { return m_stop; }

    void Begin(const std::string& doing, uint64_t total);
    void At(const std::string& file);
    void Add(uint64_t bytes);
    Progress Now() const;

    // Called from the working thread at every change; for the unattended runs.
    std::function<void(const Progress&)> onChange;

private:
    void Tell();

    std::atomic<bool> m_stop { false };
    mutable std::mutex m_mutex;
    Progress m_progress;
};

}
