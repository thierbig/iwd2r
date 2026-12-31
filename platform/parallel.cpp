#include "platform/parallel.h"
#include "platform/affinity.h"

#include <algorithm>
#include <condition_variable>
#include <mutex>
#include <system_error>
#include <thread>

namespace platform::parallel {

namespace {

    constexpr int kMost = 6;

    struct State {
        std::mutex one; // held by the For that has the helpers
        std::mutex mutex;
        std::condition_variable start;
        std::condition_variable end;
        const std::function<void(int)>* work = nullptr;
        int count = 0;
        int next = 0;
        int open = 0; // begun or not, not done yet
        int helpers = 0;
        bool started = false;
    };

    // Never destroyed: the helpers wait on it when the process ends.
    State& S()
    {
        static State& state = *new State;
        return state;
    }

    thread_local bool t_inside = false;

    // Takes pieces until none is left. lock holds s.mutex.
    void Take(State& s, std::unique_lock<std::mutex>& lock)
    {
        while (s.work != nullptr && s.next < s.count) {
            const int i = s.next++;
            const std::function<void(int)>& work = *s.work;
            lock.unlock();
            work(i);
            lock.lock();
            if (--s.open == 0)
                s.end.notify_all();
        }
    }

    void Help()
    {
        RunAnywhere();
        t_inside = true;
        State& s = S();
        std::unique_lock<std::mutex> lock(s.mutex);
        for (;;) {
            s.start.wait(lock, [&s] { return s.work != nullptr && s.next < s.count; });
            Take(s, lock);
        }
    }

}

int Width()
{
    static const int width = [] {
        const LooseThreads loose; // Linux counts the calling thread's CPUs
        return std::clamp(static_cast<int>(std::thread::hardware_concurrency()) - 1, 1, kMost);
    }();
    return width;
}

void For(int count, const std::function<void(int)>& work)
{
    State& s = S();
    std::unique_lock<std::mutex> one(s.one, std::defer_lock);
    if (count <= 1 || Width() == 1 || t_inside || !one.try_lock()) {
        for (int i = 0; i < count; i++)
            work(i);
        return;
    }
    t_inside = true;
    {
        std::unique_lock<std::mutex> lock(s.mutex);
        if (!s.started) {
            s.started = true;
            try {
                while (s.helpers < Width() - 1) {
                    std::thread(Help).detach();
                    s.helpers++;
                }
            } catch (const std::system_error&) {
                // With fewer, or alone.
            }
        }
        s.work = &work;
        s.count = count;
        s.next = 0;
        s.open = count;
        s.start.notify_all();
        Take(s, lock);
        s.end.wait(lock, [&s] { return s.open == 0; });
        s.work = nullptr;
    }
    t_inside = false;
}

}
