// The player's mods: kept unpacked in the launcher's folder, and for each game
// the list of those it should have, in order, with the choices made. Nothing
// here touches a game; modded.cpp builds one from a list.
//
//   mods/cdtweaks/files/   what the mod brings into the game's folder
//   mods/cdtweaks/mod.json what was read from it (mod_info.h)
//   mods.json              the lists
#pragma once

#include "launcher/core/job.h"
#include "launcher/core/mod_info.h"
#include "launcher/core/result.h"

#include <functional>
#include <map>
#include <string>
#include <vector>

namespace launcher {

// What a mod's installer asked and what the player typed.
struct ModAnswer {
    std::string question;
    std::string answer;
    bool operator==(const ModAnswer& other) const { return question == other.question && answer == other.answer; }
};

// A mod in a game's list.
struct ListedMod {
    std::string id;
    bool on = true;
    std::vector<int> choices; // in the order they are installed
    std::map<int, std::vector<ModAnswer>> answers; // by choice

    bool Has(int choice) const;
};
using ModList = std::vector<ListedMod>;

Json ListToJson(const ModList& list);
ModList ListFromJson(const Json& json);

// A mod whose author wants it before another one that comes first now.
struct OrderTrouble {
    std::string first; // ids: this one should come first
    std::string then;
};

class ModShelf {
public:
    // Reads what is there, and clears away what an interruption left.
    void Open(const stdfs::path& root);

    const std::vector<Mod>& All() const { return m_mods; }
    const Mod* Find(const std::string& id) const;
    stdfs::path Files(const std::string& id) const { return m_folder / FromUtf8(id) / "files"; }
    stdfs::path Folder() const { return m_folder; }

    // Runs WeiDU in folder and gives back what it lists for a mod there.
    using Lister = std::function<Result(const stdfs::path& folder, const std::string& script, int language, Job& job, std::string& output)>;
    // Takes every mod in an archive or a folder; one that is there already is
    // replaced. added gets their ids. from is noted in them.
    Result Add(const stdfs::path& source, const std::string& address, const std::string& release, const Lister& lister, Job& job, std::vector<std::string>& added);
    // Lists the choices in another of the mod's languages.
    Result SetLanguage(const std::string& id, int language, const Lister& lister, Job& job);

    // One list for the original game, one for the Enhanced Edition.
    const ModList& List(bool enhanced) const { return m_lists[enhanced ? 1 : 0]; }
    // Writes it to the disk; drops mods that aren't here and doubles.
    Result SetList(bool enhanced, ModList list);
    // Puts a mod that is here into a list, where it belongs. A mod with a
    // single thing to install gets it chosen; anything else is the player's.
    Result Enlist(const std::string& id, bool enhanced, const GameFacts& facts);
    // Takes it out of one list, and its files when the other hasn't got it.
    Result Remove(const std::string& id, bool enhanced);

    // Where a mod belongs in a list: as late as its author's and the others'
    // wishes allow.
    size_t PlaceFor(const ModList& list, const std::string& id) const;
    std::vector<OrderTrouble> Troubles(const ModList& list) const;
    // Puts a list in the order the mods want, and moves none without need.
    // Mods that want it in a circle are named and stay as they are.
    std::vector<std::string> Sort(ModList& list) const;

    // How long a mod took the last time, in seconds; below 0 when not known.
    double Took(const std::string& id) const;
    void NoteTime(const std::string& id, double seconds);

private:
    Result TakeOne(const stdfs::path& source, bool archive, const std::string& prefix, const std::string& script, const std::vector<std::string>& others, const std::string& address, const std::string& release, const Lister& lister, Job& job, std::string& id);
    bool Wants(const std::string& first, const std::string& then) const;
    bool Save() const;

    stdfs::path m_root;
    stdfs::path m_folder;
    std::vector<Mod> m_mods; // by name
    ModList m_lists[2];
    std::map<std::string, double> m_took;
};

// The hash of all files below folder: SHA-256 over "name size sha256\n" of
// each, sorted by name. bytes gets their size.
Result HashFolder(const stdfs::path& folder, Job& job, std::string& hash, uint64_t& bytes);

// The installer scripts in a list of names (forward slashes): each as the
// folder the mod's files lie in ("wrapper/", or nothing) and the script's name
// below it.
struct FoundScript {
    std::string prefix;
    std::string script;
};
std::vector<FoundScript> FindScripts(const std::vector<std::string>& names);

}
