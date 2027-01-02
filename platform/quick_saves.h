// Quick Saves (Program Options/Quick Saves, off by default): the last 1 to 10
// quick saves are kept in turn. The newest has the original's name, so that
// Quick Load and every other version find it; the older ones are
// "Quick-Save-2", "Quick-Save-3" and on in the list of saves. The engine's side
// is src/QuickSaves.h.
#pragma once

#include <set>
#include <string>
#include <vector>

namespace platform::quick_saves {

inline constexpr int kMost = 10;
inline constexpr int kUsual = 4; // for "on"

// off, 0, on or a number from 1 to 10; false, and off, for anything else.
bool ParseOption(const std::string& text, int* keep);
// Any thread; 0 is off.
void SetKeep(int keep);
int Keep();
// Off, or back to the number it was set to. The new one.
int Toggle();

// The folder in mpsave of the newest (1) to the oldest (kMost).
std::string Folder(int place);
// The original's own second one, which is there from before the switch.
inline constexpr const char* kBackup = "000000001-Quick-Save-Backup";
// Where a quick save is written until it is complete.
inline constexpr const char* kNew = "000000002-Quick-Save-New";

struct Step {
    std::string from;
    std::string to; // empty: from is given up
};

// What makes room in the first place, in this order. there has the folders
// that hold a save. The original's second one moves into the row when it has
// room and is no older than the save in place 2; it is never given up.
std::vector<Step> MakeRoom(const std::set<std::string>& there, int keep, bool backupIsNewer);

}
