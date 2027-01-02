// Our own start screen (Program Options/Main Menu, main_menu_option.h): a
// painting, our emblem and the stone panel with the buttons of the original's
// START.MOS.
//
// It works as the chapter screens do (platform/backdrop.h). The engine's
// screen gets the whole picture at its own size (Coarse, drawn instead of the
// panels' mosaics by src/render/main_menu). When the frame is presented, every
// pixel that still holds that colour, or half of it under a window, is shown
// from the picture made for the output's own resolution. The stone panel is
// left out of that one: it is the engine's and the HD pack's, as its buttons.
#pragma once

#include "compat/win_types.h"
#include "platform/text_overlay.h"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace platform::main_menu {

// Where everything is, in pixels of a window of 1920x1080: the one place to
// change it. The buttons go with the panel.
namespace layout {
    constexpr double kWidth = 1920;
    constexpr double kHeight = 1080;
    constexpr double kPanelLeft = 1272;
    constexpr double kPanelTop = 330;
    constexpr double kEmblemLeft = 1250;
    constexpr double kEmblemTop = 34;
    constexpr double kEmblemWidth = 400;
    // The lines about the makers: from the window's left and lower edge.
    constexpr double kCreditLeft = 112;
    constexpr double kCreditBottom = 40;
    // The dark behind them, for a bright painting: how soft and how strong.
    constexpr double kCreditSoft = 42;
    constexpr double kCreditStrength = 0.68;
    // The painting gets darker to the right: where that begins, a point between
    // with its strength, and the strength at the edge.
    constexpr double kShadeFrom = 730;
    constexpr double kShadeMiddle = 1267;
    constexpr double kShadeMiddleStrength = 0.62;
    constexpr double kShadeStrength = 0.8;
    // Of a window of another shape: how much of what the painting has too
    // much is cut at its left, and how much larger than the window's height
    // it gets before its sides fade to dark.
    constexpr double kCutLeft = 0.27;
    constexpr double kLargest = 1.35;
}

// The stone panel in START.MOS, in the game's pixels.
constexpr RECT kPanel = { 545, 106, 743, 480 };
// How much farther right and down it and its buttons are in ours.
POINT PanelShift();

// Before the start screen opens; on at first.
void SetOn(bool on);
bool On();
// The folder with our pictures, beside the program.
void SetFolder(const std::string& folder);

// The stone panel, XRGB8888: the game's, and the HD pack's at
// ui_layer::kFine times the size (empty without one).
struct Panel {
    std::vector<uint32_t> game;
    std::vector<uint32_t> fine;
};
// Cut out of a START.MOS. False when it is none.
bool CutPanel(const std::vector<unsigned char>& mosaic, Panel* panel);

// Main thread only, all but Hide. Open reads the pictures; false (and it stays
// so for this run) when one is missing.
bool Open();
bool Shown();
// Any thread: the start screen is left.
void Hide();

// How the engine's frame holds the screen.
struct Place {
    int width = 0; // the frame
    int height = 0;
    int left = 0; // of the 800x600 screen in it
    int top = 0;
    int size = 1; // frame pixels for one of the 800x600
    double viewWidth = 0; // what the window shows, in pixels of the 800x600 screen
    double viewHeight = 0;
    bool operator==(const Place& o) const
    {
        return width == o.width && height == o.height && left == o.left && top == o.top && size == o.size && viewWidth == o.viewWidth && viewHeight == o.viewHeight;
    }
};
using Light = std::array<uint8_t, 256>; // the brightness setting, for each channel

// The picture as the engine's frame shows it, XRGB8888.
const std::vector<uint32_t>& Coarse(const Place& place, const Light& light);

// The overlay for a frame: the picture where it shows, text (may be null) over
// it. Only the rows that changed since the last one are made again.
const text::Overlay& Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn);

}
