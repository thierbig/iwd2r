// "Report a bug" (Program Options/Bug Report Key, Ctrl+Shift+B): the game
// holds still, a panel asks what happened, and one zip holds the answer, a
// picture, a save, two sections of the INI and what the game printed
// (platform/bug_report_file.h). Nothing is sent anywhere.
//
// While the panel is open no frame starts (platform/frame_gate.h) and the AI
// thread leaves each update at once (HoldsGame), so the game is where it was
// when the panel closes, paused or not. The presenter shows the picture taken
// when the key was pressed and the panel over it (Still, Compose).
//
// The report is written twice: first with the newest save there is, then, if
// the game can be saved now, again with a new one. Saving a game that has gone
// wrong may end it; the first file is there by then.
#pragma once

#include "platform/movie.h"
#include "platform/text_overlay.h"

#include <SDL3/SDL.h>

#include <atomic>
#include <memory>
#include <string>

namespace platform::bug_report {

// What the engine knows.
struct Game {
    std::string screen; // "world", "inventory", ...
    std::string area; // "AR1000"
    std::string time; // "day 12, 14:05 (816000)"
    std::string chapter;
    std::string party;
    std::string zoom;
    bool paused = false;
    // Whether the game could be saved right now, and if not, why.
    bool canSave = false;
    std::string whyNot;
};

// The engine's side (src/BugReportSource.cpp). All on the AI thread, at the
// start of an update, where a quick save runs too.
class Engine {
public:
    virtual ~Engine();
    virtual Game Read() const = 0;
    // Saves the game into folder, relative to the game's and outside mpsave,
    // and leaves everything else as it was. False with why set.
    virtual bool Save(const std::string& folder, std::string* why) = 0;
};
void SetEngine(Engine* engine); // not owned; nullptr removes it

// The game folder's own folder for the reports, and in it the new save while
// it is being made.
inline constexpr char kFolder[] = "reports";
inline constexpr char kNewSave[] = "new-save";

// "Ctrl+Shift+B", "Alt+F9", "F10" or "off" (also empty). False, and no
// change, for anything else: a key that types needs Ctrl or Alt.
bool SetKey(const char* text);
// For the report: which edition runs, and the folders of the HD pack and the
// creature pack, empty without one.
struct About {
    std::string edition = "Icewind Dale II";
    std::string hdPack;
    std::string creaturePack;
};
void SetAbout(const About& about);

// Main thread, an SDL event: true when it is the panel's or opens it, and not
// the game's.
bool HandleEvent(const SDL_Event& event, SDL_Window* window);
// Main thread: whether the panel is open.
bool IsOpen();
// Main thread, on every pass of the message loop, before it presents.
void Pump(SDL_Window* window);

// Main thread: the picture to show in place of the frame, null while the
// panel is closed; and the panel over it.
std::shared_ptr<const movie::Picture> Still();
const text::Overlay* Compose(int width, int height);

// AI thread, at the start of an update: true when the update must not run.
extern std::atomic<bool> g_open;
bool HoldGame(); // reads the game, makes the save
inline bool HoldsGame() { return g_open.load(std::memory_order_acquire) && HoldGame(); }
// Whether this thread is making the report's save. The engine asks to close
// the game when a save fails; that question is not asked then.
bool Saving();

}
