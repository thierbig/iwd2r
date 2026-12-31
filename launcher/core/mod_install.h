// Installs one mod into a game's folder with WeiDU, follows what it prints,
// answers its questions, and says choice by choice what became of it.
#pragma once

#include "launcher/core/job.h"
#include "launcher/core/lock.h"
#include "launcher/core/mods.h"

#include <functional>
#include <optional>
#include <string>
#include <vector>

namespace launcher {

struct ChoiceResult {
    enum class Kind { Installed,
        Warned, // installed, and WeiDU said something about it
        LeftOut, // the mod left it out by its own rules
        Failed } kind
        = Kind::Installed;
    int number = 0;
    std::string name;
    std::string why; // the mod's own words
};

struct ModResult {
    std::string id;
    std::string name;
    std::string version;
    std::vector<ChoiceResult> choices;
    bool changedProgram = false; // iwd2.exe, which the launcher's game doesn't use
    std::vector<std::string> libraries; // DLLs it brought for iwd2.exe
    std::string log; // what WeiDU printed, UTF-8 path

    bool Failed() const;
    size_t Count(ChoiceResult::Kind kind) const;
};

Json ResultToJson(const ModResult& result);
ModResult ResultFromJson(const Json& json);

// An installer waits for the player.
struct ModQuestion {
    std::string id;
    std::string mod;
    int choice = 0;
    std::string choiceName;
    std::string text; // what it printed; may be empty
    std::string before; // typed for the same question the last time
};
// Called several times a second while the installer waits, until it gives an
// answer; and once with nullptr when it doesn't wait any more.
using AskPlayer = std::function<std::optional<std::string>(const ModQuestion* question)>;

struct ModInstall {
    const Mod* mod = nullptr;
    stdfs::path files; // copied into the game first; none for files that are there
    std::vector<int> choices;
    std::map<int, std::vector<ModAnswer>> answers; // of the last time; the new ones after it
    stdfs::path game; // changed
    stdfs::path weidu;
    stdfs::path tools; // for PATH; may be empty
    stdfs::path log;
    const FileLock* lock = nullptr;
    AskPlayer ask; // without it the installer finds no keyboard
    std::string doing; // "Installing The Tweaks Anthology (2 of 4)"
};

// Good when every choice was installed or left out by the mod itself. A game
// where it wasn't is good for nothing. words gets the end of what WeiDU
// printed.
Result InstallMod(ModInstall& install, Job& job, ModResult& result, std::string& words);

// What WeiDU printed about each asked choice; those it doesn't mention are
// left as they are in results.
struct WeiduWord {
    std::string name;
    ChoiceResult::Kind kind = ChoiceResult::Kind::Installed;
    std::string why;
};
std::vector<WeiduWord> ReadWeiduWords(const std::string& output);

}
