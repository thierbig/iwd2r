// What is active on a character, as lines for the player: each spell once,
// with the time it has left in plain words, and the states that have an icon
// at the portrait but no spell. src/PortraitStatus.h collects them.
#pragma once

#include <functional>
#include <string>
#include <vector>

namespace platform::active_effects {

// An effect that is running on the character.
struct Effect {
    int opcode = 0;
    int icon = -1; // what a portrait icon effect (142) shows
    std::string source; // the spell or item it came from; may be empty
    long left = -1; // in the game's ticks; -1 for one without an end
};

struct Row {
    std::string name;
    std::string left; // "3 rounds"; empty for one without an end
    bool icon = true; // it has one at the portrait

    bool operator==(const Row& o) const { return name == o.name && left == o.left && icon == o.icon; }
};

// The time in plain words: rounds below an hour, as the spells' descriptions
// count them, then hours and days of the game. Empty for one that lasts as good
// as for ever, as a changed shape does.
std::string TimeLeft(long ticks);

// The rows, the one that ends first on top. icons are the portrait's; nameOf
// gives the name of a source, empty when the player has none to see; stateOf
// that of an icon.
std::vector<Row> Rows(const std::vector<Effect>& effects, const std::vector<int>& icons, const std::function<std::string(const std::string&)>& nameOf, const std::function<std::string(int)>& stateOf);

}
