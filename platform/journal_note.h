// Journal Popup (Program Options/Journal Popup, off by default): what was
// added to the journal slides in at the top of the world for a few seconds,
// one note for all of it, and a click on it opens the journal there. The
// journal's side is src/journal/added_note.h.
#pragma once

#include <SDL3/SDL.h>

#include <string>

namespace platform::journal_note {

// What was added and how much of the note can be seen.
class Queue {
public:
    void Add(unsigned long entry, const std::string& text);
    void Clear() { *this = Queue(); }
    // seconds since the last call; may is false in conversations and scenes,
    // where a note waits. Whether there is one to show.
    bool Step(double seconds, bool may);
    int Count() const { return m_count; }
    unsigned long Entry() const { return m_entry; } // the newest
    const std::string& Text() const { return m_text; }
    double Slid() const; // 0 is over the picture's edge, 1 all in

private:
    int m_count = 0;
    unsigned long m_entry = 0;
    std::string m_text;
    double m_shown = 0; // seconds
};

// The text's first line, and no more of it than a note has room for.
std::string FirstLine(const std::string& text);

// A press on the note belongs to it, and so does letting go: true then. The
// main thread's.
bool HandleEvent(const SDL_Event& event, SDL_Window* window);
// A button is held that went down on the note. Any thread.
bool HasMouse();

enum class Press { None,
    Open,
    Close };
// The press since the last call. Any thread.
Press Taken();

}
