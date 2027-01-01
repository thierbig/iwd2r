// What a step of the launcher answers: a code the unattended runs and the
// window act on, and one plain sentence for the player.
#pragma once

#include <string>

namespace launcher {

enum class Code {
    Ok,
    Stopped, // the player stopped it; it can go on later
    NotAGame, // the folder holds no Icewind Dale II
    OtherGame, // another Infinity Engine game
    Incomplete, // files are missing or cut short
    OtherLanguage, // whole, but not the English version
    WrongVersion, // not 2.01
    HasIwd2ee, // IWD2EE is installed in it
    Modded, // other mods; the player has to say yes first
    BadFolder, // the chosen folders overlap
    NoSpace,
    ReadFailed,
    WriteFailed,
    Damaged, // files are still wrong after a repair
    Busy, // another launcher works in this folder
    GameRunning,
    NotInstalled,
    NoProgram, // no iwd2r program to start
    GameFailed, // the game ended with an error or a crash
    NoNetwork, // a download broke off; it can go on later
    Refused, // a download that isn't the expected file; never used
    NoIwd2ee, // this iwd2r was built without IWD2EE
    InstallFailed, // IWD2EE's installer didn't do all it was asked
    OldLauncher, // a release that needs a newer launcher
    NoUpdate, // there is no newer version
    BadAnswers, // the answers file cannot be used
};

// The code's name in the unattended output ("ok", "not-a-game", ...).
const char* CodeName(Code code);

struct Result {
    Code code = Code::Ok;
    std::string message;

    bool Good() const { return code == Code::Ok; }
};

}
