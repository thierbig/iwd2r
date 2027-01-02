// Achievements (an iwd2r option, off by default; platform/player_options.h):
// when one is earned, and the note that says so. The engine's side, which only
// looks, is src/render/achievements.h; the list and the file's form are in
// platform/achievement_list.h.
//
// The file belongs to the player and is shared by all saves. The launcher names
// it in IWD2R_ACHIEVEMENTS; without that it is achievements.txt in the folder
// with the game's data. Nothing in it is ever sent anywhere.
#pragma once

#include "platform/achievement_list.h"

#include <functional>
#include <string>
#include <vector>

namespace platform::achievements {

struct Hero {
    std::string name;
    std::string script; // the script name, which the count of its deaths hangs on
    long kills = 0;
    int onlyClass = 0; // 0 for none or more than one
    bool deadCat = false;
};

// The game as it is now.
struct World {
    std::function<long(const std::string& name)> variable; // a global one; 0 when it isn't there
    int visited = 0; // places
    uint32_t clock = 0; // in the game's ticks
    bool heartOfFury = false;
    std::vector<Hero> party;
};
constexpr uint32_t kTicksADay = 108000;

// What the game shows at any time, also one saved before the switch was on.
std::vector<Id> Standing(const World& world);
// What counts only at the moment a chapter begins. Two of them need that the
// beginning of Chapter One was seen as well (Mark).
std::vector<Id> AtChapter(const World& world, int chapter, const Record& record);

// The note for later that this party began a chapter here.
Watched Mark(const World& world, int chapter);
void AddMark(Record& record, const Watched& mark); // in place of this party's older one
bool WasWatched(const Record& record, const World& world, int chapter);
// A cheated game was not watched. Whether there was something to forget.
bool Forget(Record& record, const World& world);

// The file. Any thread.
std::string File();
void SetFile(const std::string& path);
Record Load();
// False, when it can't be written; the old one is still there then.
bool Save(const Record& record);

// The note in the game for one or several.
struct Note {
    std::string over; // above the title; empty for several
    std::string title;
    std::vector<std::string> lines;
};
Note NoteFor(const std::vector<Id>& ids);

}
