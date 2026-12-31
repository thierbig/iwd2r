// A silent film for a picture's place: MPEG-1 decoded by pl_mpeg on a thread
// of its own, shown on the wall clock. The chapter screens of the HD pack
// (platform/backdrop.h); the films with sound are platform/movie.h.
#pragma once

#include "platform/movie.h"

#include <chrono>
#include <memory>
#include <string>

namespace platform {

class Reel {
public:
    using Clock = std::chrono::steady_clock;

    // Null when it isn't a film. The first picture stands until Start.
    static std::unique_ptr<Reel> Open(const std::string& file);
    ~Reel();

    // The film's beginning is now. Later calls do nothing: another showing
    // needs another Reel.
    void Start(Clock::time_point now);
    // The picture due at that time, the last one from the end on; null before
    // the first is decoded.
    std::shared_ptr<const movie::Picture> At(Clock::time_point now);
    // Whether that picture changed since the last call.
    bool TakeDue(Clock::time_point now);

private:
    struct State;
    explicit Reel(std::unique_ptr<State> state);
    std::unique_ptr<State> m_state;
};

}
