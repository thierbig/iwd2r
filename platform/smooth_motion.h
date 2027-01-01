// Smooth motion (Program Options/Smooth Motion): frames between two logic
// ticks. This is the arithmetic, which knows no engine: when a tick began, where
// a thing that moved is drawn, and when there is time for one more frame.
// render/smooth_motion.h connects it to the engine;
// docs/research/smooth-motion.md says why it works this way.
//
// Times called tau are in ticks: 12.25 is a quarter of a tick after tick 12
// began. What is drawn trails the logic: a thing the logic moved at tick 12
// glides from there on and arrives when it would be moved again.
#pragma once

#include <cstdint>
#include <mutex>
#include <unordered_map>

namespace platform::smooth_motion {

struct Place {
    double x = 0;
    double y = 0;
    double z = 0;
    bool operator==(const Place& o) const { return x == o.x && y == o.y && z == o.z; }
};

// One moving thing.
class Track {
public:
    // A place without a way to it.
    void Snap(const Place& at);
    // The logic moved it at tick; it is drawn there `span` ticks later. drawn
    // is the tau of its last drawing: it never goes back behind that.
    void Move(int64_t tick, double drawn, const Place& to, int span);
    Place At(double tau) const;
    const Place& Goal() const { return m_to; }
    // Until when it moves (0: it stands).
    double End() const { return m_end; }

private:
    Place m_from;
    Place m_to;
    double m_start = 0;
    double m_end = 0;
};

// The things of the area in view. The drawing thread's alone.
class Tracks {
public:
    enum class Kind {
        Creature, // the logic moves one every other tick
        Other, // every tick or every other, as it did last
        View, // the camera: every tick
    };

    // Where id is drawn in the frame at tau, which was begun at tick, with
    // the logic having it at `at`. scope is what it is in (its area); in
    // another one, after an absence or a leap it is where the logic says.
    Place At(int64_t id, const void* scope, Kind kind, int64_t tick, double tau, const Place& at);
    // Until when id moves.
    double End(int64_t id) const;
    void Clear() { m_things.clear(); }
    size_t Size() const { return m_things.size(); }

    // Not drawn for longer than this many ticks: absent.
    static constexpr int64_t kAbsent = 8;
    // A longer way in one step is a leap, in world pixels.
    static constexpr double kCreatureLeap = 48;
    static constexpr double kLeap = 128;
    static constexpr double kViewLeap = 200;

private:
    struct Thing {
        Track track;
        const void* scope = nullptr;
        int64_t seen = 0;
        double drawn = 0;
        int64_t moved = 0;
    };
    std::unordered_map<int64_t, Thing> m_things;
    int64_t m_purged = 0;
};

// When the ticks begin, in ms of any clock. The begins are noisy by some ms
// (the timer, the scheduler); the motion follows their average.
class TickClock {
public:
    void Begin(double now, double period);
    int64_t Tick() const { return m_tick; }
    double Start() const { return m_start; }
    double Period() const { return m_period; }
    // Never more than the next tick: what is late waits for it.
    double Tau(double now) const;

private:
    int64_t m_tick = 0;
    double m_start = 0;
    double m_period = 1000.0 / 30;
};

// When the next frame between two ticks is due.
class Pacer {
public:
    // A frame of the tick itself began. refresh: ms between two pictures of
    // the screen.
    void Own(double now, const TickClock& clock, double refresh);
    // It took this long: what an extra one is thought to cost while there are
    // none.
    void OwnDone(double took);
    // Whether an extra frame should begin now. It has to be done before the
    // next tick; on a slow machine it never is, and there is none.
    bool Due(double now, const TickClock& clock) const;
    // An extra frame ran.
    void Extra(double began, double ended);
    double Cost() const { return m_cost; }
    int Planned() const { return m_planned; }

private:
    double m_next = 0;
    double m_step = 0;
    double m_cost = 4;
    int m_planned = 0; // extra frames in this tick
    int m_done = 0;
    bool m_alone = true; // the tick before had none
};

// Program Options/Smooth Motion, and the Ctrl+Shift+S hotkey (Toggle returns
// the new state). On says whether it runs: not in the classic look, which
// moves as the original does (platform/classic_look.h). Any thread.
void SetOn(bool on);
bool Toggle();
bool Chosen(); // the option itself
bool On();

// What keeps an extra frame and a logic update apart: the frame starts only
// if none is under way (try), an update waits for the frame's end.
std::mutex& Gate();

}
