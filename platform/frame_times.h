// Where a frame's time goes: with IWD2R_FRAME_TIMES set, the time of each part
// of drawing and presenting the world, a line of middle values (medians) over
// the frames that drew the world on stderr every that many of them, how many
// pictures and game ticks a second there were, and the slowest of them by part
// (a middle value does not show a hitch). Main thread only but for
// Logic; without the variable a scope is one test of a bool.
#pragma once

#include <cstdint>

namespace platform::frame_times {

enum class Part {
    World, // the area drawn, everything below up to Put in it
    Map, // the HD map laid over the engine's tiles
    Note, // the engine's cells noted for the pack
    Read, // the surface read before and after each creature
    Coarse,
    Visible,
    Fine,
    Layer, // finer pixels mixed with the ground, and written back
    Put, // the small copy of the zoomed world for the frame
    Present, // everything below in it
    Compose, // the interface, the text and what lies over the world
    Picture, // the finer world put together for the presenter
    Light, // the light map made and handed over
    Show, // the rest of the presenter's own work
    Frame, // all the main thread does for a tick's picture, World and Present in it
    Logic, // the game's update, on the AI thread; it does not wait for a slow frame
    Count,
};

extern bool g_on;

class Scope {
public:
    explicit Scope(Part part)
    {
        if (g_on)
            Begin(part);
    }
    ~Scope()
    {
        if (m_open)
            End();
    }
    Scope(const Scope&) = delete;
    Scope& operator=(const Scope&) = delete;

private:
    void Begin(Part part);
    void End();

    bool m_open = false;
    Part m_part = Part::World;
    uint64_t m_wall = 0;
    uint64_t m_cpu = 0;
};

// The frame is on the screen.
void EndFrame();

}
