#include "launcher/core/job.h"

namespace launcher {

void Job::Begin(const std::string& doing, uint64_t total)
{
    {
        const std::lock_guard<std::mutex> guard(m_mutex);
        m_progress = Progress();
        m_progress.doing = doing;
        m_progress.total = total;
    }
    Tell();
}

void Job::At(const std::string& file)
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    m_progress.file = file;
}

void Job::Add(uint64_t bytes)
{
    {
        const std::lock_guard<std::mutex> guard(m_mutex);
        m_progress.done += bytes;
    }
    Tell();
}

Progress Job::Now() const
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    return m_progress;
}

void Job::Tell()
{
    if (onChange)
        onChange(Now());
}

}
