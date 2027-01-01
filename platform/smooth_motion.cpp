#define NOMINMAX
#include "platform/smooth_motion.h"

#include "platform/classic_look.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <iterator>

namespace platform::smooth_motion {

void Track::Snap(const Place& at)
{
    m_from = m_to = at;
    m_start = m_end = 0;
}

void Track::Move(int64_t tick, double drawn, const Place& to, int span)
{
    const double start = std::max(static_cast<double>(tick), drawn);
    m_from = At(start);
    m_to = to;
    m_start = start;
    m_end = static_cast<double>(tick + span);
    if (m_end <= m_start)
        Snap(to);
}

Place Track::At(double tau) const
{
    if (tau >= m_end)
        return m_to;
    if (tau <= m_start)
        return m_from;
    const double part = (tau - m_start) / (m_end - m_start);
    return { m_from.x + (m_to.x - m_from.x) * part, m_from.y + (m_to.y - m_from.y) * part, m_from.z + (m_to.z - m_from.z) * part };
}

Place Tracks::At(int64_t id, const void* scope, Kind kind, int64_t tick, double tau, const Place& at)
{
    if (tick - m_purged > 300 || tick < m_purged) {
        m_purged = tick;
        for (auto it = m_things.begin(); it != m_things.end();)
            it = tick - it->second.seen > kAbsent || tick < it->second.seen ? m_things.erase(it) : std::next(it);
    }
    const auto [it, fresh] = m_things.try_emplace(id);
    Thing& t = it->second;
    if (fresh || t.scope != scope || tick - t.seen > kAbsent || tick < t.seen) {
        t.track.Snap(at);
        t.scope = scope;
        t.moved = tick;
    } else if (!(at == t.track.Goal())) {
        const Place& was = t.track.Goal();
        const double leap = kind == Kind::View ? kViewLeap : kind == Kind::Creature ? kCreatureLeap
                                                                                    : kLeap;
        const int span = kind == Kind::Creature ? 2 : kind == Kind::View ? 1
                                                                         : static_cast<int>(std::clamp<int64_t>(tick - t.moved, 1, 2));
        if (std::hypot(at.x - was.x, at.y - was.y) > leap || std::abs(at.z - was.z) > leap)
            t.track.Snap(at);
        else
            t.track.Move(tick, t.drawn, at, span);
        t.moved = tick;
    }
    t.seen = tick;
    t.drawn = tau;
    return t.track.At(tau);
}

double Tracks::End(int64_t id) const
{
    const auto it = m_things.find(id);
    return it != m_things.end() ? it->second.track.End() : 0;
}

void TickClock::Begin(double now, double period)
{
    const double due = m_start + period;
    const bool late = m_tick == 0 || period != m_period || std::abs(now - due) > period / 2;
    m_start = late ? now : due + (now - due) / 8;
    m_period = period;
    m_tick++;
}

double TickClock::Tau(double now) const
{
    return static_cast<double>(m_tick) + std::clamp((now - m_start) / m_period, 0.0, 1.0);
}

void Pacer::Own(double now, const TickClock& clock, double refresh)
{
    m_alone = m_done == 0;
    m_planned = 0;
    m_done = 0;
    const double period = clock.Period();
    // What is left after this frame, for the starts of the extra ones.
    const double left = clock.Start() + period - now - (m_cost * 1.15 + 1);
    // As many frames as the screen shows in a tick, or as many as fit.
    for (int frames = std::max(1, static_cast<int>(std::ceil(period / std::max(refresh, 1.0) - 0.1))); frames > 1; frames--) {
        const double even = period / frames;
        const double step = std::min(even, left / (frames - 1));
        if (step >= m_cost && step >= even * 0.6) {
            m_planned = frames - 1;
            m_step = step;
            m_next = now + step;
            return;
        }
    }
}

void Pacer::OwnDone(double took)
{
    if (m_planned == 0 || m_alone)
        m_cost += (took - m_cost) / 8;
}

bool Pacer::Due(double now, const TickClock& clock) const
{
    return m_done < m_planned && now >= m_next && now + m_cost * 1.1 + 0.5 <= clock.Start() + clock.Period();
}

void Pacer::Extra(double began, double ended)
{
    const double took = ended - began;
    // A slow frame counts at once, a fast one little by little.
    m_cost = took > m_cost ? took : m_cost + (took - m_cost) / 8;
    m_done++;
    m_next = std::max(m_next + m_step, ended);
}

namespace {
    std::atomic<bool> g_on { false };
}

void SetOn(bool on) { g_on = on; }

bool Toggle()
{
    g_on = !g_on;
    return g_on;
}

bool Chosen() { return g_on; }

bool On() { return g_on && !classic_look::Drawn(); }

std::mutex& Gate()
{
    static std::mutex gate;
    return gate;
}

}
