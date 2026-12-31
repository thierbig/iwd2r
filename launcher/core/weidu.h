// WeiDU, the program that installs IWD2EE and other mods: the program itself,
// what its text files need, and the words it is always called with.
#pragma once

#include "launcher/core/download.h"
#include "launcher/core/files.h"
#include "launcher/core/job.h"
#include "launcher/core/result.h"

#include <string>
#include <vector>

namespace launcher {

struct Iwd2eeSources;

// WeiDU's Linux and macOS versions take a Windows line end for a part of the
// text, and then find none of the game's texts. Changes only its text files,
// and nothing on Windows.
void WeiduLines(const std::string& name, std::string& data);

// Puts the program into downloads/weidu, from the checked archive again each
// time, so that nothing changed on the disk since is ever run.
Result UnpackWeidu(const Iwd2eeSources& sources, const stdfs::path& downloads, Job& job, stdfs::path& program);

// The words after the choices: no waiting for a key, no readme opened, no
// update of itself. details is WeiDU's own log.
std::vector<std::string> WeiduWords(const stdfs::path& game, stdfs::path details, int language, const std::string& script);

// Linux and macOS: gives the game's changing folder the name in small letters
// that installers list it by. Makes it when there is none.
Result PlainOverride(const stdfs::path& game);

// Mods bring their sounds as Ogg files. For Windows they have their own
// oggdec.exe; elsewhere they count on an installed one, which few players
// have. This is one: a folder for PATH with an "oggdec" that calls program
// with --oggdec. Empty on Windows, or when it can't be written.
stdfs::path MakeOggdec(const stdfs::path& downloads, const stdfs::path& program);
// The program's side of it: "sound.ogg" becomes "sound.wav".
int RunOggdec(const std::vector<std::string>& words);

}
