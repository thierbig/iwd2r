// The launcher's look: carved dark stone, bronze lines, parchment-coloured
// text, drawn from rectangles and gradients.
// All sizes are given for a screen at 100% and multiplied by Unit().
#pragma once

#include "launcher/app/art.h"

#include "imgui.h"

#include <string>
#include <vector>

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

// A small square button with a drawing on it.
enum class Icon { Up,
    Down,
    Cross };
bool IconButton(const char* id, Icon icon, float size);
// The back of a row in a list. held: the player moves it.
void Plate(const ImVec2& a, const ImVec2& b, bool held);
// A line that opens and closes what stands below it.
bool Fold(const char* id, const std::string& title, const std::string& word, bool open);
// A text in one line that ends in dots where the room does.
std::string Cut(const std::string& text, float room);
// The same for a Title.
std::string CutTitle(const std::string& text, float room);

// A sunken panel around the widgets until EndPanel. Height 0 fits them.
void BeginPanel(const char* id, float width = 0, float height = 0);
void EndPanel();

// A row that can be picked: a title, a line below it and a word at the right.
// Width 0 takes all there is.
bool Choice(const char* id, const std::string& title, const std::string& line, const std::string& word, const ImVec4& wordColor, bool chosen, bool enabled, float width = 0);

// A choice with a picture on top, a badge on the picture and points below.
struct Card {
    const char* id = "";
    const char* art = "";
    std::string badge;
    std::string title;
    std::string line;
    std::vector<std::string> points;
    bool chosen = false;
    bool enabled = true; // false: it stays as it is
    bool there = true; // false: it can't be had, and is drawn dark
};
float CardHeight(const Card& card, float width);
// Whether it was picked or put away.
bool DrawCard(const Card& card, const ImVec2& size);
// A picture over the whole width; shown to height, cut at top and bottom.
void Banner(const char* art, float height);
// A picture that fills the whole window inside the carved frame, darker
// towards the bottom, where the words are.
void Painting(const char* art);
// A small framed word; at is the middle of its left edge on the screen.
void Badge(const char* text, const ImVec2& at);
// Carved letters in the middle of the line, with a shadow.
void Carved(const char* text, float size, const ImVec4& color);
// The same with the letters of the text.
void Middle(const char* text, const ImVec4& color);
// The same, dark at the left where buttons stand on it. What follows is drawn
// from the picture's left upper corner, which is returned.
ImVec2 Stage(const char* art, float height, float dark = 0.26f); // dark: the part of its width
// Two pictures of the same place over each other, the first one left of the
// line at "line" (0 to 1), each with its name. strength fades the whole.
// A key of the keyboard at this place, down or up. Its size.
ImVec2 Key(ImDrawList* draw, const ImVec2& at, const char* name, bool down, float strength = 1);
// A line in the middle that starts with a key.
void MiddleKey(const char* name, bool down, const char* text, const ImVec4& color);
void BeforeAfter(const char* before, const char* after, const char* nameBefore, const char* nameAfter, float line, float strength, float height);

// One thing that can be up to date, new, on its way or missing: a mark that
// draws itself, what it is and what can be done with it.
enum class Mark { Done,
    New,
    Busy,
    Missing,
    Trouble,
    Off };
struct Tile {
    const char* id = "";
    std::string title;
    Mark mark = Mark::Off;
    std::string line; // how it stands
    std::string more; // about it, wraps
    float part = -2; // a bar: 0 to 1, -1 while the length isn't known, -2 for none
    std::string button;
    bool green = false;
    std::string link;
    bool there = true; // false: it doesn't exist yet, and is drawn dark
};
// What it needs at this width. Tiles in a row get the highest one's.
float TileHeight(const Tile& tile, float width);
// Such a mark by itself, for a line of a list.
void DrawMarkAt(const ImVec2& center, float radius, Mark mark);
// A medal: a star on gold, an empty rim while it is open, or a question mark.
enum class Medal { Earned,
    Open,
    Hidden };
void DrawMedalAt(const ImVec2& center, float radius, Medal medal);
enum class Pressed { Nothing,
    Button,
    Link };
// since: the seconds the page has been there, for the mark.
Pressed DrawTile(const Tile& tile, const ImVec2& size, float since);

void Title(const char* text);
void Heading(const char* text);
void Say(const std::string& text, const ImVec4& color = kText); // wraps
void Small(const std::string& text, const ImVec4& color = kDim); // wraps
float SmallHeight(const std::string& text, float room);

void Bar(float part, float height);

// Leaves room so that what follows sits at the right or the bottom.
void AlignRight(float width);
float ButtonWidth(const char* label);

}
