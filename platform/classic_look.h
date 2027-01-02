// One key for the whole picture (Program Options/Classic Look Key, Insert):
// everything as the original drew it, and back to what was on. Only the picture
// changes; the options stay as they are. Smooth Motion and the system's pointer
// rest as well, so things move as often as the original moved them.
//
// The engine's frame holds the original's pixels under the HD art, so the
// presenter just leaves the art out (Shown). What goes into the frame itself
// (the scalable text's gaps, the chapter screens, the shade over a panel that
// is off, the map's and the creatures' averages at World Scale 1) asks Drawn
// when it is drawn; the engine draws its panels anew after the key, and Shown
// follows Drawn with the frame that has them.
#pragma once

#include "platform/hotkey.h"
#include "platform/text_overlay.h"

#include <SDL3/SDL.h>

#include <functional>
#include <string>

namespace platform::classic_look {

inline constexpr char kDefaultKey[] = "Insert";
// As bug_report::SetKey.
bool SetKey(const char* text);
bool IsKey(const SDL_KeyboardEvent& event);
// As a player reads it, "" when it is off.
std::string KeyName();

// What makes the engine draw its panels anew (CChitin::RedrawScreen); null for
// nothing.
void SetRedraw(std::function<void()> redraw);
void Redraw();

// The other look. Main thread, between two frames.
void Toggle();
// Back to the HD look at once, without a redraw: the start of a run.
void Reset();

// How a frame is drawn from now on. Any thread.
bool Drawn();
// How the frame on the screen was drawn. Any thread.
bool Shown();

// A frame drawn after the last Toggle is on its way to the screen.
void NewFrame();
// Main thread, on every pass of the message loop, before it presents: a game
// that draws nothing for a while (a loading screen) shows the new look anyway,
// and the note goes.
void Pump();

// Tells the player about the key for ten seconds, or until it is pressed: at
// the start of a new game, when there is an HD pack to compare with. It waits
// until free has said yes for a second (no dialog over the world); null for no
// waiting. Any thread; free is asked on the main thread.
void Hint();
void SetHintWhen(std::function<bool()> free);

// Names what another of the picture's keys switched, for two seconds. Main
// thread.
void Say(const std::string& text);

// "HD" or "Classic" for a second after the key, the hint, or what Say was
// given; null for none. The presenter's.
const text::Overlay* Note(int width, int height);
// Whether there is one, at the top of the picture. Any thread.
bool Noting();

}
