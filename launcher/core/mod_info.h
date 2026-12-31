// What a mod is and what it offers: read from its installer script (the
// .tp2), from the <id>.ini beside it and from WeiDU's list of its choices.
// Only reads; everything in a mod is untrusted text.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/json.h"

#include <cstdint>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace launcher {

// Text from a mod as valid UTF-8 without control characters but line ends.
// Older mods are written in Windows' Western European code page.
std::string Shown(const std::string& text);
// The same in one line.
std::string ShownLine(const std::string& text);

// One thing of a mod that can be installed (WeiDU says component).
struct ModChoice {
    int number = 0;
    std::string name;
    std::string heading; // it stands under this one with others; may be empty
    std::string question; // choices with the same one exclude each other; may be empty
    std::vector<std::string> needs; // conditions in the script's own words
    std::string FullName() const { return question.empty() ? name : question + " -> " + name; }
};

struct ModLanguage {
    std::string name;
    std::string folder;
};

struct Mod {
    std::string id; // the .tp2's name without "setup-", in lower case
    std::string name;
    std::string author;
    std::string about;
    std::string version;
    std::string readme; // an address, or a file below its folder
    std::string page;
    std::string forum;
    std::string address; // where newer versions are
    std::string from; // the page it was fetched from by the launcher, if it was
    std::string release; // and the name of that release
    std::vector<std::string> before; // ids of mods its author wants after it
    std::vector<std::string> after;
    std::string script; // the .tp2, below its folder
    std::vector<ModLanguage> languages;
    int language = 0;
    std::vector<ModChoice> choices;
    bool asks = false; // it may ask something while it installs
    bool changesProgram = false; // it wants to change iwd2.exe
    std::string hash; // of all its files
    uint64_t bytes = 0;

    const ModChoice* Find(int number) const;
};

Json ModToJson(const Mod& mod);
Mod ModFromJson(const Json& json);

// "setup-IWD2-Ease.tp2" and "iwd2-ease/iwd2-ease.tp2" are "iwd2-ease".
std::string ModId(const std::string& script);

// What the script says by itself: version, author, languages, readme and the
// conditions of its choices, by number.
struct ModScript {
    std::string version; // may be "@12", a line of the first language's texts
    std::string author;
    std::string readme;
    std::vector<ModLanguage> languages;
    std::vector<std::vector<std::string>> texts; // each language's files
    std::map<int, std::vector<std::string>> needs;
};
ModScript ReadScript(const std::string& text);

// Reads all of it but the choices from the mod's folder; script is the
// .tp2's name in there.
Mod ReadMod(const stdfs::path& folder, const std::string& script);

// Takes WeiDU's answer to --list-components-json, which has other lines
// before the list. False when there is none.
bool ReadChoices(const std::string& output, const std::map<int, std::vector<std::string>>& needs, std::vector<ModChoice>& choices);

// What is known about the game a mod would be installed on.
struct GameFacts {
    struct Part {
        std::string mod; // its id
        int number = 0;
    };
    std::vector<Part> parts; // what is installed before it
    std::set<std::string> files; // "ar1000.are", in lower case; empty: not known
};
// The names of all files in the game's archives and its override folder.
std::set<std::string> GameFiles(const stdfs::path& game);
// All parts a WeiDU.log lists, in order.
std::vector<GameFacts::Part> PartsInLog(const std::string& log);

// Whether a choice fits, as far as its conditions say. The mod itself has the
// last word when it is installed.
struct Fit {
    enum class Kind { Yes,
        OtherGame, // it is made for other games
        NotWith, // part is in the way
        Needs, // part is missing
        Missing } // files it needs aren't there
    kind
        = Kind::Yes;
    GameFacts::Part part;
};
Fit CheckFit(const ModChoice& choice, const GameFacts& facts);

}
