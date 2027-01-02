// Program Options/Number Details: what a number of a party member is made of,
// for the cards the inventory and the character record show while Tab is held
// (src/NumberCards.h). The totals are the ones the game shows: GetAC, the
// maximum of the hit points, and the record's own text for the attack and the
// damage. What the named parts leave over is a part too, "Others", so they
// always add up.
#pragma once

#include <string>
#include <vector>

class CGameSprite;

namespace number_details {

struct Part {
    std::string name;
    std::string value; // as it is shown
    int low = 0; // what it adds; the same twice but for dice
    int high = 0;
};

struct Number {
    std::string title;
    std::string value;
    int low = 0;
    int high = 0;
    std::vector<Part> parts;
    // Under a line of their own: what the number leaves out.
    std::string alsoTitle;
    std::string alsoValue;
    std::vector<Part> also;
    std::string note;
    int others = 0; // the part no name was found for
};

Number ArmorClass(CGameSprite& sprite);
Number HitPoints(CGameSprite& sprite);
// Of the weapons in hand, the main hand's first. The record's text is written
// into the character screen's own control for it: not while that screen is up.
std::vector<Number> Attacks(CGameSprite& sprite);
std::vector<Number> Damages(CGameSprite& sprite);

// The dice at the start of a damage text, "1d8+2" or "+2d6", as the least and
// the most they roll.
bool ParseDice(const std::string& text, int* low, int* high);
// The first number of a text with a sign, "+12/+7" is 12.
bool ParseSigned(const std::string& text, int* value);

}
