// A list of mods as a small text file that players can give to each other,
// and the look for newer versions of the mods that are here. The file names
// the mods and where they are; the mods themselves stay with their authors.
#pragma once

#include "launcher/core/mods.h"

#include <optional>
#include <string>
#include <vector>

namespace launcher {

struct SharedMod {
    ListedMod listed;
    std::string name;
    std::string version;
    std::string address;
    std::string release; // of the page, when it was fetched from there
    std::string language;
};

struct SharedList {
    bool enhanced = false;
    std::vector<SharedMod> mods;
};

std::string WriteShared(const ModShelf& shelf, bool enhanced);
// False when text is something else.
bool ReadShared(const std::string& text, SharedList& list);

// What became of a list that was loaded.
struct SharedReport {
    std::vector<SharedMod> missing; // the player has to find these
    std::vector<std::string> others; // "Small Repairs 1.15 instead of 1.14"
};

struct NewerMod {
    std::string id;
    std::string name;
    std::string address;
    std::string release; // its new version's name
};
struct NewerReport {
    std::vector<NewerMod> newer;
    size_t asked = 0;
    std::vector<std::string> unknown; // names of those without a page on GitHub
    std::vector<NewerMod> unsure; // whose versions can't be compared
};

// Whether a release is newer than the mod that is here. Authors name their
// versions as they like, so nothing is said where they can't be compared.
std::optional<bool> IsNewer(const Mod& mod, const std::string& release);

}
