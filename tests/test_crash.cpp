#define NOMINMAX
#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include "data_view.h"
#include "platform/crash.h"
#include "platform/hang_watch.h"
#include "platform/win32_api.h"

#include <chrono>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#ifndef _WIN32
#include <sys/wait.h>
#endif

#ifndef IWD2R_EXE
#error IWD2R_EXE must be defined by tests/CMakeLists.txt
#endif

TEST_CASE("MessageBoxA stderr line is caption then text", "[crash]")
{
    char line[256];
    platform::crash::FormatMessageBoxLine("iwd2r", "Assertion failed: x", line, sizeof(line));
    CHECK(std::string(line) == "MessageBoxA: iwd2r: Assertion failed: x\n");
    platform::crash::FormatMessageBoxLine(nullptr, nullptr, line, sizeof(line));
    CHECK(std::string(line) == "MessageBoxA: : \n");
}

TEST_CASE("crash lines start with the prefix the environment gives", "[crash]")
{
    char line[64];
    platform::crash::FormatCrashPrefix("probe-gpu", line, sizeof(line));
    CHECK(std::string(line) == "probe-gpu crash: ");
    platform::crash::FormatCrashPrefix("", line, sizeof(line));
    CHECK(std::string(line) == "crash: ");
    platform::crash::FormatCrashPrefix(nullptr, line, sizeof(line));
    CHECK(std::string(line) == "crash: ");
    CHECK(std::string(platform::crash::kPrefixVariable) == "IWD2R_CRASH_PREFIX");
}

TEST_CASE("MessageBoxA under a script returns the default button without a window", "[crash]")
{
#ifdef _WIN32
    _putenv_s("IWD2R_SCRIPT", "x.txt");
#else
    setenv("IWD2R_SCRIPT", "x.txt", 1);
#endif
    CHECK(MessageBoxA(NULL, "Are you sure?", "iwd2r", MB_YESNO) == IDYES);
    CHECK(MessageBoxA(NULL, "Sure.", "iwd2r", MB_OK) == IDOK);
#ifdef _WIN32
    _putenv_s("IWD2R_SCRIPT", "");
#else
    unsetenv("IWD2R_SCRIPT");
#endif
}

#ifndef _WIN32
TEST_CASE("crash handler reports signal and backtrace", "[crash][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    const std::string data = env;
    // The probe child's prefix (IWD2R_CRASH_PREFIX, which gpu_probe::Run
    // sets) starts every line; without it they start with "crash: ".
    const bool prefixed = GENERATE(false, true);
    INFO("prefixed " << prefixed);
    const std::string out = (std::filesystem::temp_directory_path() / ("iwd2r-crash-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()) + ".txt")).string();
    int raw = 0;
    {
        DataView view(data);
        const std::string full = "SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy IWD2R_AUDIO=null IWD2R_CRASH_TEST=1 IWD2R_SMOKE_FRAMES=300 "
            + std::string(prefixed ? "IWD2R_CRASH_PREFIX=probe-gpu " : "") + "IWD2_DATA=\""
            + view.Path() + "\" timeout 120 \"" IWD2R_EXE "\" > \"" + out + "\" 2>&1";
        raw = std::system(full.c_str());
    }
    std::ifstream in(out);
    std::stringstream ss;
    ss << in.rdbuf();
    in.close();
    std::remove(out.c_str());
    const std::string text = ss.str();
    INFO("output:\n"
        << text);
    // Re-raised with the default action: the status stays the signal's. The
    // shell and coreutils timeout between us and the engine report it as 128+11.
    const bool segv = (WIFSIGNALED(raw) && WTERMSIG(raw) == SIGSEGV) || (WIFEXITED(raw) && WEXITSTATUS(raw) == 128 + SIGSEGV);
    CHECK(segv);
    CHECK(text.find("SIGSEGV") != std::string::npos);
    CHECK(text.find("backtrace") != std::string::npos);
    CHECK(text.find("end of backtrace") != std::string::npos);
    const std::string prefix = prefixed ? "probe-gpu crash: " : "crash: ";
    CHECK(text.find(prefix + "SIGSEGV") != std::string::npos);
    CHECK(text.find(prefix + "end of backtrace") != std::string::npos);
    if (!prefixed) {
        CHECK(text.find("probe-gpu crash") == std::string::npos);
    }
}
#endif

TEST_CASE("hang watchdog threshold comes from IWD2R_HANG_SECONDS", "[crash][hang]")
{
    using platform::hang_watch::ParseSeconds;
    CHECK(ParseSeconds(nullptr) == 10);
    CHECK(ParseSeconds("") == 10);
    CHECK(ParseSeconds("0") == 0);
    CHECK(ParseSeconds("3") == 3);
    CHECK(ParseSeconds("3600") == 3600);
    CHECK(ParseSeconds("3601") == 10);
    CHECK(ParseSeconds("-1") == 10);
    CHECK(ParseSeconds("5s") == 10);
}

#ifndef _WIN32
TEST_CASE("hang watchdog writes every thread's backtrace and the game goes on", "[crash][hang][data]")
{
    // The message loop, or the AI thread while the message loop goes on.
    const bool aiThread = GENERATE(false, true);
    INFO("AI thread " << aiThread);
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    const std::string data = env;
    const std::filesystem::path dir = std::filesystem::temp_directory_path() / ("iwd2r-hang-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    std::filesystem::create_directories(dir);
    const std::string out = (dir / "log.txt").string();
    int raw = 0;
    {
        DataView view(data);
        // IWD2R_HANG_TEST: the message loop (1) or the AI thread (2) sleeps for
        // twice the threshold once, two seconds in; IWD2R_SMOKE_FRAMES ends the
        // run afterwards. The AI thread gets a threshold no slow start reaches.
        const std::string full = std::string("SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy IWD2R_AUDIO=null ")
            + (aiThread ? "IWD2R_HANG_TEST=2 IWD2R_HANG_SECONDS=3 " : "IWD2R_HANG_TEST=1 IWD2R_HANG_SECONDS=1 ")
            + "IWD2R_SMOKE_FRAMES=300 IWD2R_SHOT_DIR=\""
            + dir.string() + "\" IWD2_DATA=\"" + view.Path() + "\" timeout 120 \"" IWD2R_EXE "\" > \"" + out + "\" 2>&1";
        raw = std::system(full.c_str());
    }
    auto slurp = [](const std::filesystem::path& p) {
        std::ifstream in(p);
        std::stringstream ss;
        ss << in.rdbuf();
        return ss.str();
    };
    const std::string log = slurp(out);
    const std::string report = slurp(dir / "hang-1.txt");
    const bool second = std::filesystem::exists(dir / "hang-2.txt");
    std::filesystem::remove_all(dir);
    INFO("log:\n"
        << log << "\nreport:\n"
        << report);
    CHECK(WIFEXITED(raw));
    CHECK(WEXITSTATUS(raw) == 0);
    CHECK(log.find(aiThread ? "hang: no AI thread pass for" : "hang: no message loop pass for") != std::string::npos);
    CHECK(report.find(aiThread ? "hang 1: the AI thread has not finished an update for" : "hang 1: the message loop has not come round for") != std::string::npos);
    CHECK(report.find("\nthread ") != std::string::npos);
    // The stuck thread's stack shows where it sleeps.
    CHECK(report.find("Beat") != std::string::npos);
#ifdef __APPLE__
    // The message loop can be in Beat while the AI thread is stuck. Check
    // that the expected heartbeat and its caller are on the same stack.
    const auto caller = report.find(aiThread ? "MainAIThread" : "WinMain");
    REQUIRE(caller != std::string::npos);
    const auto stack = report.rfind("\nthread ", caller);
    REQUIRE(stack != std::string::npos);
    CHECK(report.find(aiThread ? "BeatAi" : "Beat", stack) < caller);
#endif
    CHECK(report.find("end of report") != std::string::npos);
    // The engine's hook (src/HangReport.cpp) adds the locked-object section.
    CHECK(report.find("objects") != std::string::npos);
    // One stall, one report.
    CHECK_FALSE(second);
}
#endif
