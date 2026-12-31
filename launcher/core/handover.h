// The launcher updates itself by standing aside. A released version brings its
// own launcher (versions/1.0.4/Icewind Dale II Resurrected); an older one that is started
// checks it against the signed list and lets it take over. The file the player
// starts is never written to, so it always works, also when the new one
// doesn't: after two starts without a window the older one stays.
#pragma once

#include "launcher/core/files.h"
#include "launcher/core/release.h"

#include <optional>
#include <string>

namespace launcher {

struct NewerLauncher {
    Version version;
    stdfs::path program;
};

// The newest version's launcher, when it is newer than this one, as it was
// released, and wasn't tried in vain. root is iwd2r's folder.
std::optional<NewerLauncher> FindNewerLauncher(const stdfs::path& root, const ReleaseSource& source);

// Lets it take over, with this folder. False when it can't be started; the
// caller ends when it is true.
bool HandOver(const NewerLauncher& launcher, const stdfs::path& root);

// This launcher's window is there: it needn't be given up.
void LauncherWorks(const stdfs::path& root);

}
