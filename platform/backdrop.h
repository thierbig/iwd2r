// A picture behind a full-UI screen at the window's own resolution: the HD
// pack's 16:9 chapter screens (Program Options/HD Pack=<folder>, an iwd2r
// option), <folder>/chapters/<MOSAIC>.png.
//
// The engine's screen gets the picture at its own size (Coarse, drawn over
// the panels' mosaics by src/render/chapter_art). When the frame is
// presented, every frame pixel that still holds that colour is shown from the
// picture itself; what was drawn over it (text, buttons, the pointer) is shown
// as the frame has it. The picture also fills the window around the screen's
// region when the UI has a scale of its own.
//
// With a film beside the picture, chapters/<MOSAIC>.mpg, the film is shown in
// its place, from the moment the narrator's voice starts. The engine's screen
// keeps the still picture, so nothing above changes for it.
#pragma once

#include "compat/win_types.h"
#include "platform/text_overlay.h"

#include <cstdint>
#include <string>
#include <vector>

namespace platform::backdrop {

// The pack's folder; empty (the default) for none. False, and none, when it
// has no chapters/*.png.
bool SetFolder(const std::string& folder);
bool Available();

// Main thread only, all of these. Show puts chapters/<name>.png (any case) up
// and keeps it until Hide; false when the pack has no such picture.
bool Show(const std::string& name);
void Hide();
bool Shown();

// Any thread: the narrator begins (again). The film begins with it.
void VoiceStarts();
// Main thread: whether the film has a new picture since the last call.
bool TakeDue();
// Main thread: whether the film sets the pace now. The screen then gets one
// picture for each of the film's and none for the engine's own frames, which
// show with the next. Two streams of 30 a second at changing distances make a
// screen with a variable refresh rate (G-Sync, FreeSync) flicker.
bool Paces();

// Main thread: whether the picture was covered very differently in two frames
// one after the other, since the last call. The engine draws a change into
// each of its two buffers once; when one of them missed it, they take turns on
// the screen, which flickers until both are drawn again. The chapter screen
// does that when this says so.
bool TakeUneven();

// The picture as the engine's screen of width x height shows it, XRGB8888.
const std::vector<uint32_t>& Coarse(int width, int height);

// The colour at a point of a picture (width x height, XRGB8888), between its
// pixels; fx and fy must lie on it.
uint32_t Sample(const std::vector<uint32_t>& art, int width, int height, double fx, double fy);

// The overlay for a frame: the picture where it shows, text (may be null)
// over it.
const text::Overlay& Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn);

}
