// The HD pack's voices (Program Options/HD Pack=<folder>, an iwd2r option):
// <folder>/voices/<SOUND>.wav, WAV or Ogg Vorbis, for lines of conversations the
// original leaves silent. <folder>/voices/voices.txt says who says which line,
// a line each: the dialogue file, the line's text in dialog.tlk as a hash
// (FNV-1a, 64 bits, in hex), SOUND. A text and not its number, because mods
// number the lines anew; with the dialogue file, because the game keeps a text
// several people say only once.
#pragma once

#include <cstddef>
#include <cstdint>
#include <string>

namespace platform::voices {

// The pack's folder; empty (the default) for none. False, and none, when it has
// no voices/voices.txt with a line in it.
bool SetFolder(const std::string& folder);
bool Available();
// Where the sounds are, with a slash at the end; empty for none.
std::string SoundFolder();
uint64_t Hash(const void* text, size_t size);
// The sound of a dialogue file's line, by its text as it is in dialog.tlk (before the names
// are put in); empty for none.
std::string SoundOf(const std::string& dialog, const std::string& text);
// A line's text as it is in a dialog.tlk; empty when there is none.
std::string TextIn(const std::string& tlk, uint32_t line);

}
