#include "frame_gate.h"

#include <chrono>
#include <condition_variable>
#include <mutex>
#include <thread>
#include <utility>

namespace platform::frame_gate {

namespace {

    thread_local std::function<void()> nextHoldProbe;

    struct State {
        std::mutex mutex;
        std::condition_variable over;
        int holds = 0;
        bool drawing = false;
        std::thread::id drawer;
    };

    State& S()
    {
        static State state;
        return state;
    }

}

bool Begin()
{
    State& s = S();
    std::lock_guard<std::mutex> lock(s.mutex);
    if (s.holds > 0)
        return false;
    s.drawing = true;
    s.drawer = std::this_thread::get_id();
    return true;
}

void End()
{
    State& s = S();
    {
        std::lock_guard<std::mutex> lock(s.mutex);
        s.drawing = false;
    }
    s.over.notify_all();
}

void OnNextHoldForTesting(std::function<void()> probe)
{
    nextHoldProbe = std::move(probe);
}

Hold::Hold()
{
    State& s = S();
    {
        std::lock_guard<std::mutex> lock(s.mutex);
        m_mine = s.drawing && s.drawer == std::this_thread::get_id();
        if (!m_mine)
            s.holds++;
    }
    if (!m_mine && nextHoldProbe)
        std::exchange(nextHoldProbe, {})();
}

Hold::~Hold()
{
    if (m_mine)
        return;
    State& s = S();
    std::lock_guard<std::mutex> lock(s.mutex);
    s.holds--;
}

bool Hold::WaitForFrame(unsigned ms) const
{
    if (m_mine)
        return true;
    State& s = S();
    std::unique_lock<std::mutex> lock(s.mutex);
    return s.over.wait_for(lock, std::chrono::milliseconds(ms), [&s] { return !s.drawing; });
}

}
