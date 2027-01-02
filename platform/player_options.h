// Switches for the player that have no key of their own: on or off in
// [Program Options], off by default, in the launcher's settings and on a row of
// the options' panel (Ctrl+Shift+O). Any thread.
#pragma once

#include <functional>
#include <string>

namespace platform::player_options {

enum class Option {
    SpaceContinues, // src/CScreenWorld.cpp
    QuestJournal, // src/journal/quest_pages.h
    JournalPopup, // src/journal/added_note.h
    PortraitStatus, // src/PortraitStatus.h
    NumberDetails, // src/NumberCards.h
    CompareItems, // src/CompareItems.h
    Achievements, // src/render/achievements.h
    kCount,
};

struct Info {
    const char* key; // in [Program Options]
    const char* row; // on the options' panel
};

const Info& About(Option option);
bool On(Option option);
void Set(Option option, bool on);
bool Toggle(Option option); // the new state

// on, 1, off or 0; false, and off, for anything else.
bool ParseSwitch(const std::string& text, bool* on);

// At the start: read gives the INI's text for a key, warn gets a line for one
// that is neither on nor off.
void Load(const std::function<std::string(const char* key)>& read, const std::function<void(const std::string&)>& warn);

}
