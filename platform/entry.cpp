// Process entry point for the future iwd2r executable (Task 21); not part of iwd2r_platform.
#include <SDL3/SDL_main.h>

#include "compat/mfc_string.h"
#include "platform/crash.h"
#include "platform/hang_watch.h"
#include "platform/log_tail.h"
#include "src/main.h"

int main(int argc, char** argv)
{
    int exitCode = 0;
    if (platform::hang_watch::DumpCommand(argc, argv, &exitCode))
        return exitCode;
    platform::crash::Install();
    platform::log_tail::Start();
    platform::hang_watch::Start();
    compat::InitCodePageCase();
    return iwd2r_main(argc, argv);
}
