#include "launcher/core/result.h"

namespace launcher {

const char* CodeName(Code code)
{
    switch (code) {
    case Code::Ok:
        return "ok";
    case Code::Stopped:
        return "stopped";
    case Code::NotAGame:
        return "not-a-game";
    case Code::OtherGame:
        return "other-game";
    case Code::Incomplete:
        return "incomplete";
    case Code::OtherLanguage:
        return "other-language";
    case Code::WrongVersion:
        return "wrong-version";
    case Code::HasIwd2ee:
        return "has-iwd2ee";
    case Code::Modded:
        return "modded";
    case Code::BadFolder:
        return "bad-folder";
    case Code::NoSpace:
        return "no-space";
    case Code::ReadFailed:
        return "read-failed";
    case Code::WriteFailed:
        return "write-failed";
    case Code::Damaged:
        return "damaged";
    case Code::Busy:
        return "busy";
    case Code::GameRunning:
        return "game-running";
    case Code::NotInstalled:
        return "not-installed";
    case Code::NoProgram:
        return "no-program";
    case Code::GameFailed:
        return "game-failed";
    case Code::NoNetwork:
        return "no-network";
    case Code::Refused:
        return "refused";
    case Code::NoIwd2ee:
        return "no-iwd2ee";
    case Code::InstallFailed:
        return "install-failed";
    case Code::OldLauncher:
        return "old-launcher";
    case Code::NoUpdate:
        return "no-update";
    case Code::BadAnswers:
        return "bad-answers";
    }
    return "unknown";
}

}
