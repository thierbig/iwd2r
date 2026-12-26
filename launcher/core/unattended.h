// launcher --unattended <answers file>: the same work without a window, for
// tests and scripts. launcher/README.md lists the answers.
#pragma once

#include "launcher/core/system.h"

#include <string>

namespace launcher {

// Prints what happens to stdout, one line each, the last one
// "result: <code> <sentence>". Returns the process exit code: 0 when every
// step worked, 2 for a bad answers file, 1 for anything else.
int RunUnattended(const std::string& answersFile, System& system);

}
