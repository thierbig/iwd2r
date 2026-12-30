// What the bug report (platform/bug_report.h) says about the computer, and
// what it must not say.
#pragma once

#include "platform/bug_report_file.h"

#include <string>

namespace platform::system_facts {

// "Windows 10.0.26100", "Linux 6.6.87 x86_64, Ubuntu 24.04".
std::string System();

// The graphics cards the system names; empty where only the presenter knows.
std::string GraphicsCards();

// The home folder, as it can be written, and the account's names.
bug_report::Private Names();

}
