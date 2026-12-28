// One piece of work at a time on a second thread. The window asks Poll once a
// frame; what the work changed is read only after it has ended.
#pragma once

#include "launcher/core/job.h"
#include "launcher/core/result.h"

#include <atomic>
#include <deque>
#include <functional>
#include <memory>
#include <string>
#include <thread>
#include <utility>

namespace launcher {

// How fast a job goes and how long it still takes, from its last seconds.
class Pace {
public:
    // Now and then while the job runs. seconds is any clock's.
    void Note(const Progress& progress, double seconds)
    {
        if (progress.doing != m_doing || (!m_marks.empty() && progress.done < m_marks.back().second)) {
            m_doing = progress.doing;
            m_marks.clear();
        }
        if (!m_marks.empty() && seconds - m_marks.back().first < 0.5)
            return;
        m_marks.emplace_back(seconds, progress.done);
        while (seconds - m_marks.front().first > 10)
            m_marks.pop_front();
    }
    // Bytes in a second; 0 while it isn't known.
    double Speed() const
    {
        const double time = m_marks.empty() ? 0 : m_marks.back().first - m_marks.front().first;
        return time < 2 ? 0 : static_cast<double>(m_marks.back().second - m_marks.front().second) / time;
    }

private:
    std::string m_doing;
    std::deque<std::pair<double, uint64_t>> m_marks;
};

class Worker {
public:
    ~Worker() { Finish(); }

    using Work = std::function<Result(Job&)>;
    // done runs on the window's thread, in Poll.
    using Done = std::function<void(const Result&)>;

    void Start(Work work, Done done)
    {
        Finish();
        m_job = std::make_unique<Job>();
        m_done = std::move(done);
        m_ended = false;
        m_running = true;
        m_thread = std::thread([this, task = std::move(work)] {
            try {
                m_result = task(*m_job);
            } catch (const std::exception& e) {
                // Out of memory, or a name the system can't convert.
                m_result = { Code::ReadFailed, std::string("Something went wrong: ") + e.what() };
            }
            m_ended = true;
        });
    }

    bool Running() const { return m_running; }
    Progress Now() const { return m_running ? m_job->Now() : Progress(); }
    bool Stopping() const { return m_running && m_job->Stopping(); }
    void Stop()
    {
        if (m_running)
            m_job->Stop();
    }

    void Poll()
    {
        if (!m_running || !m_ended)
            return;
        m_thread.join();
        m_running = false;
        // done may start the next piece of work.
        const Done done = std::move(m_done);
        if (done)
            done(m_result);
    }

    // Stops the work and waits for it; done isn't called.
    void Finish()
    {
        if (!m_running)
            return;
        m_job->Stop();
        m_thread.join();
        m_running = false;
    }

private:
    std::unique_ptr<Job> m_job;
    std::thread m_thread;
    std::atomic<bool> m_ended { false };
    bool m_running = false;
    Result m_result;
    Done m_done;
};

}
