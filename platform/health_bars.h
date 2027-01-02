// Health Bars (Program Options/Health Bars, off by default; Ctrl+Shift+J): in
// a fight a small bar over every creature the party sees. This is the option
// and what a bar tells; src/render/world_marks finds the creatures, and
// platform/world_marks draws.
#pragma once

#include <string>

namespace platform::health_bars {

// on, 1, off or 0; false, and off, for anything else.
bool ParseOption(const std::string& text, bool* on);
// Any thread.
void SetOn(bool on);
bool Toggle(); // the new state
bool On();

// How much of a bar is filled, 0 to 1, for one of the party.
double Filled(int hitPoints, int most);

// Of anyone else the game tells only a word when the pointer is on them:
// uninjured, barely injured, injured, badly injured, near death. The bar has as
// many pieces and shows as much: 5 filled for the first, 1 for the last.
inline constexpr int kPieces = 5;
int PiecesFilled(int hitPoints, int most);

// How high a creature's bar hangs over its feet. A swing of the sword or a
// beat of the wings makes its picture taller for a moment; the bar follows the
// lowest it has been while it stood or walked.
class Height {
public:
    // One drawing: top is how far the picture reaches over the feet, calm
    // whether the creature stands or walks.
    double Next(double top, bool calm);

private:
    double m_lowest = 0;
    double m_shown = 0;
    bool m_calm = false; // m_lowest is from a calm picture
};

}
