// The system's clipboard for the engine's text fields (Ctrl+C, Ctrl+V, Ctrl+X,
// Ctrl+Insert, Shift+Insert and Shift+Delete are the original's own keys).
//
// The engine reads its keys on a thread of its own and SDL's clipboard belongs
// to the window's, so the window's thread fetches the text when Ctrl goes down
// and once more with the key that pastes, and hands over what was copied. In
// the replay mode there is no clipboard.
#pragma once

#include <SDL3/SDL.h>

#include <cstddef>
#include <string>

namespace platform::clipboard {

// UTF-8 as the game has it: Windows-1252, a line feed for each line's end, a
// blank for a tab, without what the game has no character for. No more than
// kLongest characters: a field with several lines wraps all of it at once, which
// takes ever longer.
constexpr size_t kLongest = 4000;
std::string ToGame(const std::string& utf8);
// The game's text as UTF-8, without the soft breaks (\r) of a field with
// several lines.
std::string FromGame(const std::string& text);
// What a field of one line takes of the game's text: only characters its keys
// can type, as such names become files. Accents go from their letters, a line's
// end is a blank. Only digits for a field of numbers; no longer than room.
std::string Typed(const std::string& text, size_t room, bool digits);

// The window's thread: each key press, before the engine can see it...
void KeyPressed(const SDL_KeyboardEvent& key);
// ...and each round of events.
void Serve();

}
