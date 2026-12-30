#include "launcher/core/job.h"

#include <chrono>
#include <thread>

namespace launcher {

void Job::Begin(const std::string& doing, uint64_t total, bool bytes)
{
    {
        const std::lock_guard<std::mutex> guard(m_mutex);
        m_progress = Progress();
        m_progress.doing = doing;
        m_progress.total = total;
        m_progress.bytes = bytes;
    }
    Tell();
}

void Job::At(const std::string& file)
{
    bool tell = false;
    {
        const std::lock_guard<std::mutex> guard(m_mutex);
        // Bytes keep coming and tell by themselves; a part takes minutes.
        tell = !m_progress.bytes && m_progress.file != file;
        m_progress.file = file;
    }
    if (tell)
        Tell();
}

void Job::Add(uint64_t bytes)
{
    {
        const std::lock_guard<std::mutex> guard(m_mutex);
        m_progress.done += bytes;
    }
    Tell();
}

void Job::Reach(uint64_t done, double left)
{
    {
        const std::lock_guard<std::mutex> guard(m_mutex);
        m_progress.done = done;
        m_progress.left = left;
    }
    Tell();
}

Progress Job::Now() const
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    return m_progress;
}

void Job::Wait(int milliseconds) const
{
    const auto end = std::chrono::steady_clock::now() + std::chrono::milliseconds(milliseconds);
    while (!Stopping() && std::chrono::steady_clock::now() < end)
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
}

void Job::Tell()
{
    if (onChange)
        onChange(Now());
}

}
