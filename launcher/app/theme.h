// The launcher's look: carved dark stone, bronze lines, parchment-coloured
// text, drawn from rectangles and gradients. No picture of the game is in it.
// All sizes are given for a screen at 100% and multiplied by Unit().
#pragma once

#include "imgui.h"

#include <string>

namespace launcher::theme {

extern const ImVec4 kText;
extern const ImVec4 kDim;
extern const ImVec4 kGold;
extern const ImVec4 kGood;
extern const ImVec4 kBad;

// Loads the faces and sets the colours. Once, after ImGui::CreateContext.
void Load();
// The size of everything: 1 at 100% display scaling. Before a frame.
void SetUnit(float unit);
float Unit();
inline float U(float size) { return size * Unit(); }

// The stone behind everything, with its frame.
void DrawBackground(const ImVec2& size);

enum class Kind { Stone,
    Green }; // the page's main action
// A carved button; size 0 fits the text. Works with the keyboard.
bool Button(const char* label, const ImVec2& size = ImVec2(0, 0), Kind kind = Kind::Stone, float textSize = 0);
// Text that opens something.
bool Link(const char* label);

// A sunken panel around the widgets until EndPanel. Height 0 fits them.
void BeginPanel(const char* id, float width = 0, float height = 0);
void EndPanel();

// A row that can be picked: a title, a line below it and a word at the right.
// Width 0 takes all there is.
bool Choice(const char* id, const std::string& title, const std::string& line, const std::string& word, const ImVec4& wordColor, bool chosen, bool enabled, float width = 0);

void Title(const char* text);
void Heading(const char* text);
void Say(const std::string& text, const ImVec4& color = kText); // wraps
void Small(const std::string& text, const ImVec4& color = kDim); // wraps

void Bar(float part, float height);

// Leaves room so that what follows sits at the right or the bottom.
void AlignRight(float width);
float ButtonWidth(const char* label);

}
