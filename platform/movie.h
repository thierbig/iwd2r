// The movies: the HD pack's (Program Options/HD Pack=<folder>, an iwd2r option:
// <folder>/movies/<NAME>.mpg plays where the original plays <NAME>.mve), or
// without a pack the original's own files (Program Options/Original Movies).
//
// The engine looks its movie library up by name (LoadLibraryA("binkw32"),
// CBaldurProjector's constructor). win32_stubs.cpp answers with the entry
// points here, so the engine's own movie code runs unchanged. The pack's files
// are MPEG-1 with MP2 sound, decoded by pl_mpeg; the original's are Bink,
// decoded by platform/bink_video.h and bink_audio.h. Either runs on a thread
// of its own.
//
// The engine takes frames at its timer's pace and at the size of its screen.
// The presenter shows the same movie from the file's own picture, at the
// window's resolution and on the movie's own clock (Current, TakeDue).
#pragma once

#include "compat/win_types.h"
#include "platform/text_overlay.h"

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace platform::movie {

struct Picture {
    int width = 0;
    int height = 0;
    std::vector<uint32_t> pixels; // XRGB8888
};

// The pack's folder; empty (the default) for no pack. False, and no pack,
// when it has no movies/*.mpg. Also lets go of a movie on hold.
bool SetFolder(const std::string& folder);
// Without a pack: 0 plays no movie (the default), 1 the game's own but for the
// three logos of the start (BISLOGO, WOTC, NVIDIA), 2 those as well.
void SetOriginals(int which);
// Whether there is a movie library for the engine to find.
bool Available();
// The entry point a Bink import name stands for ("_BinkOpen@8"), or null.
void (*Entry(const char* name))();

// The picture to show in place of the frame; null while no movie is open or
// before its first picture.
std::shared_ptr<const Picture> Current();
// Main thread: whether that picture changed since the last call.
bool TakeDue();

// The window lost the focus: the engine is about to close its movie and opens
// it again when the focus is back. That movie then goes on where it was.
void Hold();
// Lets a movie on hold go on, when the engine has not closed it.
void GoOn();
// The window has the focus again. Until then, and for the moment it takes the
// engine to open the movie again, Current is the picture it was held at: the
// engine's own frame has it only at the size of its screen.
void FocusBack();

// The engine's subtitle band, just drawn on the back buffer. The movie is
// copied over it (a 16:9 picture covers the whole screen), so CopyToBuffer
// keeps the band's text and the presenter draws it over the picture.
void SetBand(int x, int y, int width, int height);
// The subtitle clock: with a movie its picture's number, else counted.
int SubtitleFrame(int counted);
// The band's text over an output of outW x outH; null when there is none.
const text::Overlay* Subtitles(int outW, int outH, bool letterbox);

}
