// What the player can choose, and how it is written into the copy's
// icewind2.ini. docs/running.md explains each key.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/ini.h"
#include "launcher/core/json.h"
#include "platform/main_menu_option.h"

#include <array>
#include <iterator>
#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace launcher {

// When the game pauses by itself: a bit of "Auto Pause State", or 0 for the
// separate key "Pause On Trap".
struct PauseReason {
    const char* id; // in settings.json and the answers files
    const char* label;
    unsigned bit;
};
extern const std::array<PauseReason, 10> kPauseReasons;

// What the player can have on top, all off at first.
struct Extra {
    const char* id; // in settings.json and the answers files
    const char* key; // in [Program Options]
    const char* label;
    const char* hint;
};
inline constexpr Extra kExtras[] = {
    { "space_continues", "Space Continues", "Space goes on in conversations", "It presses Continue and End Dialogue, as Enter does. It still pauses outside conversations." },
    { "quest_journal", "Quest Journal", "Quests in the journal", "Pages for open quests, finished ones and the rest. The plain journal stays one click away." },
    { "journal_popup", "Journal Popup", "Show new journal entries", "A small note at the top of the world for a few seconds. A click on it opens the journal there." },
    { "portrait_status", "Portrait Status", "Spells and effects at the portraits", "Rest the mouse on a portrait to see what is active on the character and how long it lasts." },
    { "number_details", "Number Details", "Tab shows what a number is made of", "Hold it with the mouse over armor class, hit points or the weapons in hand, in the inventory." },
    { "compare_items", "Compare Items", "Compare an item with the one you wear", "Its description begins with what differs: better in green, worse in red. Only for identified items." },
    { "achievements", "Achievements", "Achievements", "24 things to do in your games. The game tells you when you have earned one, and this launcher shows them all." },
};

struct ScreenSize {
    int width = 0; // 0 when it is not known
    int height = 0;
};

struct Settings {
    // 0 x 0 is the desktop's own size.
    int width = 0;
    int height = 0;
    bool fullScreen = true;
    double uiSize = 0; // 1 to 4, also 1.25 and the like, or 0 for the largest whole one that fits
    // How near the world is drawn: 1 shows the most of it, 2 to 4 enlarge it,
    // 0 is 2 where the screen has room for it. Smooth creatures and the HD
    // maps need 2 or more.
    int worldSize = 0;
    // The HD pack the launcher fetched, as far as it is there.
    bool usePack = true;
    // Folders of the player's own instead of it; UTF-8, empty for none.
    std::string hdPack;
    std::string creaturePack;
    bool shortPauses = true; // in the areas' music; the original has minutes of silence
    bool muteBehind = false; // no sound while another window is in front
    platform::main_menu::Choice mainMenu = platform::main_menu::kDefault; // our own start screen, or the original's
    bool newChapters = true; // the pack's chapter films, or the original's pictures
    bool smoothCreatures = true;
    bool smoothMotion = true; // more pictures than the game's 30 a second
    bool vsync = true; // no picture that changes halfway down the screen
    bool zoom = true; // with the mouse wheel over the world
    bool followCamera = false; // the view stays over the group while it walks
    bool healthBars = false; // over the creatures in a fight
    bool spellArea = false; // what an aimed spell will reach
    bool greyPause = false; // the world has no colours while the game is paused
    std::string outline = "off"; // or pointed (the creature at the pointer), all
    std::array<bool, std::size(kExtras)> extras {};
    int quickSaves = 0; // how many are kept; 0 is the original's way
    bool Has(std::string_view extra) const; // by its id
    bool lighting = false; // torches, fires and spells light the world
    int lightStrength = 50; // 0 to 100
    std::string highlightKey = "Alt"; // shows doors and chests while it is held
    // The log names the experience each quest gives. Not set: as the game has it.
    std::optional<bool> questXp;
    // A new game starts in Heart of Fury mode; a saved one keeps its own.
    bool heartOfFury = false;
    // Ctrl+Tab opens the console for cheats.
    bool cheats = false;
    // The game's steps a second, 10 to 60: at 60 everything in it goes twice
    // as fast as at the usual 30.
    int gameSpeed = 30;
    bool sound = true;
    // Music, voices, ambients, effects, movies; kept while the sound is off.
    std::array<int, 5> volumes { { 100, 100, 100, 100, 85 } };
    // An enemy sighted (the start of a fight) and a trap found.
    std::array<bool, 10> pause { { true, false, false, false, false, false, false, false, false, true } };

    // The launcher asks for a newer version when it starts.
    bool lookForUpdates = true;

    // Reads what is there; everything else keeps its value.
    void FromJson(const Json& json);
    void ToJson(Json& json) const;

    // What the INI says now: the player may have changed things in the game or
    // by hand.
    void FromIni(const IniFile& ini);
    // desktop is the player's screen.
    void ToIni(IniFile& ini, const ScreenSize& desktop) const;

    // Whether the game shows HD maps and creatures: at a World Scale of 2 or
    // more, which a small screen has no room for. True when nothing is known
    // about the screen.
    bool ShowsHd(const ScreenSize& desktop) const;
    // Everything the HD pack needs to be seen, as far as the screen allows.
    void TurnOnHd(const ScreenSize& desktop);

    // The value of "World Scale". The engine refuses to start when the size
    // divided by it is under 800x600, so it is never larger than that allows.
    std::string WorldScale(const ScreenSize& desktop) const;
    // The sizes of the interface to choose from, 0 first: those whose panels
    // fit the screen, and the chosen one. Where the world is shown at 2, those
    // that would take it back to 1, and the HD maps with it, are left out.
    std::vector<double> UiSizes(const ScreenSize& desktop) const;
};

// Makes the game's own paths ([Alias]) lead to the copy in folder, whatever
// they were before, relative to the folder the game runs in. A path to the
// original would be used as it stands on Windows, and the game would write
// there; an absolute one also breaks on accents and long names.
void PointAtCopy(IniFile& ini, const std::string& folder);
bool PointsAtCopy(const IniFile& ini, const std::string& folder);

// Why the folder cannot serve as the HD pack or the creature pack; empty when
// it can.
std::string CheckHdPack(const stdfs::path& folder);
std::string CheckCreaturePack(const stdfs::path& folder);

}
