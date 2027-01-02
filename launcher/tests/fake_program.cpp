// Stands in for iwd2r: says which data folder it was given, writes there as
// the game does, then ends the way FAKE_END asks.
#include <chrono>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>

int main()
{
    const char* data = std::getenv("IWD2_DATA");
    std::printf("data: %s\n", data != nullptr ? data : "none");
    // As the game writes its achievements.
    const char* earned = std::getenv("IWD2R_ACHIEVEMENTS");
    if (std::FILE* const file = earned != nullptr ? std::fopen(earned, "wb") : nullptr) {
        std::fputs("earned ghost 2027-01-01\n", file);
        std::fclose(file);
    }
    const char* end = std::getenv("FAKE_END");
    if (end == nullptr)
        return 0;
    if (std::strcmp(end, "error") == 0) {
        std::fprintf(stderr, "iwd2r: the screen size is too small\n");
        return 4;
    }
    if (std::strcmp(end, "missing") == 0)
        std::fprintf(stderr, "iwd2r: no drive holds data\\GUIfont.bif (drives 0x1); the CD request is not ported, quitting\n");
    if (std::strcmp(end, "wait") == 0) {
        std::fflush(stdout);
        std::this_thread::sleep_for(std::chrono::milliseconds(1500));
    }
    if (std::strcmp(end, "crash") == 0) {
        std::fprintf(stderr, "crash: made up, in %s\n", data != nullptr ? data : "none");
        std::fflush(stderr);
        volatile int* nowhere = nullptr;
        *nowhere = 1;
    }
    return 0;
}
