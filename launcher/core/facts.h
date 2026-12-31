// What a player can let us know: versions, mods and how far the newest saves
// are. Nothing goes out before the player said yes, and what goes out is the
// text the window shows. docs/telemetry.md says it for players;
// server/facts/ takes it in. A field added here has to be added there, in
// the tests and on that page.
#pragma once

#include "launcher/core/http.h"
#include "launcher/core/job.h"

#include <array>
#include <filesystem>
#include <optional>
#include <string>
#include <vector>

namespace launcher {

// Where they go (IWD2R_FACTS_URL); empty: this build neither asks nor sends.
std::string FactsAddress();
// Only https, but for a server on this computer.
bool IsFactsAddress(const std::string& url);

enum class FactsAnswer { Open, // not asked yet
    Yes,
    No };

// The player's answer, in facts.json.
struct FactsNote {
    FactsAnswer answer = FactsAnswer::Open;
    std::string number; // made at the yes and gone with the no; 32 hexadecimal digits
    std::string day; // the last one something was sent on: "20261231"
};
FactsNote ReadFactsNote(const std::filesystem::path& file);
bool WriteFactsNote(const std::filesystem::path& file, const FactsNote& note);
std::string NewFactsNumber();

// The classes as the save has them.
constexpr size_t kClasses = 11;
extern const std::array<const char*, kClasses> kClassNames;

struct SaveFacts {
    int chapter = 0;
    int hours = 0; // of game time, as the load screen counts them
    std::vector<std::array<int, kClasses>> heroes; // their levels
};
// Reads an ICEWIND2.GAM; nothing when anything in it is wrong. Names are never
// looked at.
std::optional<SaveFacts> ReadSaveFacts(const std::string& data);

// What the facts are made of. It is put together while nothing changes, and
// read on another thread.
struct FactsSource {
    struct Game {
        std::string name; // "original", "enhanced", and both with "-mods"
        std::filesystem::path folder;
    };
    struct Mod {
        std::string game;
        std::string name;
        std::string version;
        std::vector<int> parts;
    };
    std::string number;
    std::string version; // of iwd2r
    std::vector<Game> games;
    std::string enhancedVersion;
    std::vector<int> enhancedParts; // none: its own log says them
    std::vector<std::pair<std::string, int>> pack; // part and version
    std::vector<Mod> mods; // those from a public page
    int otherMods = 0; // the rest is only counted
};

// The exact text that is sent.
std::string FactsText(const FactsSource& source);

// Sends it. Whether it arrived is nobody's concern: tomorrow is another day.
bool SendFacts(const std::string& text, const std::string& url, Http& web, const Job& job);

}
