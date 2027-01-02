// Smooth motion (Program Options/Smooth Motion, off by default): the world is
// drawn as often as the screen shows a picture, the game goes on at its own
// ticks. docs/research/smooth-motion.md has the reasons,
// platform/smooth_motion.h the arithmetic.
//
// The engine's own drawing of the world runs once more between two ticks. What
// moves is drawn where it glides (Drawn, View); the game's own places are only
// read. The game's state stays as it is, and an extra frame never runs beside a
// logic update (Update). With the option off, or in the classic look, every
// function here answers at once and the original's path is the one that runs.
#ifndef IWD2R_RENDER_SMOOTH_MOTION_H_
#define IWD2R_RENDER_SMOOTH_MOTION_H_

#include "compat/win_types.h"
#include "mfc.h"

#include <cstdint>
#include <string>

class CGameObject;
class CInfinity;

namespace render::smooth_motion {

// The option (main.cpp): on, 1, off or 0. False for anything else.
bool ParseOption(const std::string& text, bool* on);
void SetOn(bool on);

// Whether this thread draws the world with the option on.
bool Drawing();

// Where an object is drawn in this frame. Outside the world's drawing on the
// main thread (a save's picture, the rules) these are the object's own members;
// in it they hold until the frame is over.
struct Spot {
    const CPoint& pos;
    const LONG& posZ;
};
Spot Drawn(const CGameObject& object);
// How far that is from where it is, for what is attached to it.
CPoint Lag(const CGameObject& object);

// One drawing of the world screen (CScreenWorld::TimerSynchronousUpdate): the
// tick's own frame, or an extra one.
class Frame {
public:
    Frame();
    ~Frame();
    Frame(const Frame&) = delete;
    Frame& operator=(const Frame&) = delete;

private:
    friend void Draw(double tau);
    explicit Frame(double tau);
    bool m_mine = false;
};

// The moment that is drawn, and that something in it goes on until then (both
// in ticks, platform/smooth_motion.h).
void Moment(int64_t* tick, double* tau);
void GoesOn(double until);

// Whether the frame being drawn is an extra one: what is counted per frame
// (scrolling, the shake, the zoom's ease) waits for the next own one.
bool Extra();

// The world's place of the view's corner, which CInfinity::Render draws from:
// x and y come in as the engine has them.
void View(const CInfinity& infinity, INT& x, INT& y);
// The same, with its part of a world pixel, for the zoomed picture.
void Corner(const CInfinity& infinity, double& x, double& y);
// How far the view is from there, for what the engine places on the screen.
CPoint Lag(const CInfinity& infinity);
// Whether CInfinity::Render has to set its tiles up again: the last frame was
// drawn from elsewhere than nCurrentX and nCurrentY say. The engine's rules
// read those, so they are the engine's again when a frame is over.
bool Moved(const CInfinity& infinity);

// Lives around one logic update on the AI thread.
class Update {
public:
    Update();
    ~Update();
    Update(const Update&) = delete;
    Update& operator=(const Update&) = delete;
};

// The message loop, while no frame is asked for: draws an extra one when it is
// time.
void Between();
// The replay mode's extra frames (IWD2R_SMOOTH_FRAMES of them, evenly spread,
// no clock): the end of CBaldurChitin::SynchronousUpdate.
void ReplayFrames();

}

#endif
