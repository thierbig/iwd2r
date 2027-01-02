#include "OpeningMusic.h"

#include "platform/replay.h"

#include <iostream>
#include <utility>

namespace iwd2r::opening_music {

namespace {

    // Updates; there are 30 a second.
    constexpr int kAfterTalk = 45;
    constexpr int kNoTalk = 20 * 30;

    // CInfGame's m_gameSave.m_mode.
    constexpr int kCutScene = 322;
    constexpr int kDialog = 386;
    constexpr int kDialogAnswer = 1282; // the player's turn

    std::atomic<bool> g_on { false };
    // AI thread, but for NewGame, which runs before it.
    Wait g_wait;
    bool g_away = false; // another screen was up
    bool g_stopsOld = false;

}

std::atomic<bool> g_waits { false };

bool Wait::Step(const void* area, bool talking, bool fighting)
{
    if (m_area == nullptr) {
        m_area = area;
    }
    if (fighting || m_area != area) {
        return false;
    }
    if (talking) {
        m_talked = true;
        m_quiet = 0;
        return true;
    }
    m_quiet++;
    return m_quiet < (m_talked ? kAfterTalk : kNoTalk);
}

void SetOn(bool on)
{
    g_on = on;
}

void NewGame()
{
    g_wait = Wait();
    g_away = true;
    g_stopsOld = false;
    g_waits = g_on && !platform::replay::Active();
}

bool Step(const void* area, bool inWorld, int mode, bool fighting)
{
    if (!inWorld) {
        g_away = true;
        return true;
    }
    if (std::exchange(g_away, false)) {
        g_stopsOld = true;
        std::cerr << "music: it is quiet for the new game's first talk" << std::endl;
    }
    const bool waits = g_wait.Step(area, mode == kCutScene || mode == kDialog || mode == kDialogAnswer, fighting);
    if (!waits) {
        std::cerr << "music: the new game's first song starts" << std::endl;
    }
    g_waits = waits;
    return waits;
}

bool StopsOld()
{
    return std::exchange(g_stopsOld, false);
}

}
