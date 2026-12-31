#define NOMINMAX
#include "platform/reel.h"
#include "platform/affinity.h"

#include "third_party/pl_mpeg/pl_mpeg.h"

#include <condition_variable>
#include <deque>
#include <mutex>
#include <optional>
#include <thread>

namespace platform {

namespace {

    // Pictures decoded ahead: 8 MB each at 1080p.
    const size_t kAhead = 5;

}

struct Reel::State {
    struct Queued {
        double time = 0.0;
        std::shared_ptr<const movie::Picture> picture;
    };

    plm_t* plm = nullptr; // the worker's, once it runs
    std::mutex mutex;
    std::condition_variable wake;
    std::deque<Queued> queue;
    std::shared_ptr<const movie::Picture> shown;
    std::optional<Clock::time_point> start;
    bool changed = false;
    bool stop = false;
    std::thread worker;

    // Under the mutex.
    void Advance(Clock::time_point now)
    {
        const double at = start ? std::chrono::duration<double>(now - *start).count() : 0.0;
        bool taken = false;
        while (!queue.empty() && (!shown || (start && queue.front().time <= at))) {
            shown = std::move(queue.front().picture);
            queue.pop_front();
            taken = true;
        }
        if (taken) {
            changed = true;
            wake.notify_all();
        }
    }

    void Work()
    {
        for (;;) {
            {
                std::unique_lock<std::mutex> lock(mutex);
                wake.wait(lock, [this] { return stop || queue.size() < kAhead; });
                if (stop)
                    return;
            }
            plm_frame_t* const frame = plm_decode_video(plm);
            if (!frame)
                return;
            auto picture = std::make_shared<movie::Picture>();
            picture->width = plm_get_width(plm);
            picture->height = plm_get_height(plm);
            picture->pixels.resize(static_cast<size_t>(picture->width) * static_cast<size_t>(picture->height));
            plm_frame_to_bgra(frame, reinterpret_cast<uint8_t*>(picture->pixels.data()), picture->width * 4);
            std::lock_guard<std::mutex> lock(mutex);
            queue.push_back({ frame->time, std::move(picture) });
        }
    }
};

Reel::Reel(std::unique_ptr<State> state)
    : m_state(std::move(state))
{
    m_state->worker = std::thread([s = m_state.get()] {
        RunAnywhere();
        s->Work();
    });
}

Reel::~Reel()
{
    {
        std::lock_guard<std::mutex> lock(m_state->mutex);
        m_state->stop = true;
    }
    m_state->wake.notify_all();
    m_state->worker.join();
    plm_destroy(m_state->plm);
}

std::unique_ptr<Reel> Reel::Open(const std::string& file)
{
    plm_t* const plm = plm_create_with_filename(file.c_str());
    if (!plm)
        return nullptr;
    if (!plm_has_headers(plm) || plm_get_width(plm) <= 0 || plm_get_height(plm) <= 0) {
        plm_destroy(plm);
        return nullptr;
    }
    plm_set_loop(plm, FALSE);
    plm_set_audio_enabled(plm, FALSE);
    auto state = std::make_unique<State>();
    state->plm = plm;
    return std::unique_ptr<Reel>(new Reel(std::move(state)));
}

void Reel::Start(Clock::time_point now)
{
    std::lock_guard<std::mutex> lock(m_state->mutex);
    if (!m_state->start)
        m_state->start = now;
}

std::shared_ptr<const movie::Picture> Reel::At(Clock::time_point now)
{
    std::lock_guard<std::mutex> lock(m_state->mutex);
    m_state->Advance(now);
    return m_state->shown;
}

bool Reel::TakeDue(Clock::time_point now)
{
    std::lock_guard<std::mutex> lock(m_state->mutex);
    m_state->Advance(now);
    const bool due = m_state->changed;
    m_state->changed = false;
    return due;
}

}
