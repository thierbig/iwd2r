#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CUtil.h"
#include "engine_world.h"
#include "platform/frame_gate.h"

#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>
#include <vector>

#ifndef _WIN32
#include <csignal>
#include <sys/wait.h>
#include <unistd.h>
#endif

extern CBaldurChitin* g_pBaldurChitin;

using platform::frame_gate::Begin;
using platform::frame_gate::End;
using platform::frame_gate::Hold;

namespace {

void Sleep20ms() { std::this_thread::sleep_for(std::chrono::milliseconds(20)); }

}

TEST_CASE("a held frame gate lets no frame start and waits for the one under way", "[frame_gate]")
{
    {
        Hold hold;
        CHECK(hold.WaitForFrame(0));
        CHECK_FALSE(Begin());
    }
    REQUIRE(Begin());

    // The thread that draws the frame holds nothing back.
    {
        Hold own;
        CHECK(own.WaitForFrame(0));
        CHECK(Begin());
    }

    std::atomic<bool> timedOut(false);
    std::atomic<bool> through(false);
    std::thread saver([&] {
        Hold hold;
        timedOut = !hold.WaitForFrame(1);
        hold.WaitForFrame(5000);
        through = true;
    });
    while (!timedOut) {
        std::this_thread::yield();
    }
    Sleep20ms();
    CHECK_FALSE(through);
    End();
    saver.join();
    CHECK(through);
    CHECK(Begin());
    End();
}

// CInfGame::SynchronousUpdate (0x5BE900) on the thread that saves, with a
// frame under way that needs the area's list lock and takes the save picture
// itself: the save waits for the frame, lets it have the lock, gets the lock
// back, and takes no second picture.
TEST_CASE("the save picture waits for the frame under way", "[save][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    INFO(error);
    REQUIRE(engine_world::StartEngine(error));
    engine_world::FramePump pump;

    std::vector<BYTE> cre = engine_world::FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    engine_world::NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pGame->GetVisibleArea();
    REQUIRE(pArea != NULL);

    pGame->BeginListManipulation(pArea);
    pGame->field_366E = 1;

    std::atomic<bool> drawing(false);
    std::atomic<bool> frameOver(false);
    std::thread frame([&] {
        if (!Begin()) {
            return;
        }
        drawing = true;
        // The shim owns the mutex on the heap. Borrow it through an aligned handle.
        CRITICAL_SECTION section { pArea->field_214.impl, {} };
        EnterCriticalSection(&section);
        Sleep20ms();
        pGame->field_366E = 0;
        LeaveCriticalSection(&section);
        frameOver = true;
        End();
    });
    while (!drawing) {
        std::this_thread::yield();
    }

    pGame->SynchronousUpdate();
    CHECK(frameOver);
    CHECK(pArea->m_ListManipulationThreadId == GetCurrentThreadId());
    CHECK(pArea->m_nListManipulationThreadCounter == 1);

    frame.join();
    pGame->EndListManipulation(pArea);
    CHECK(Begin());
    End();
}

#ifndef _WIN32
// An assertion on the AI thread while the main thread draws: the video
// stays until the frame is over, no other one starts, and the log has the assertion.
// In a child, as the process ends with it.
TEST_CASE("a failed assertion waits for the frame under way", "[frame_gate][crash][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    INFO(error);
    REQUIRE(engine_world::StartEngine(error));
    REQUIRE(g_pBaldurChitin->cVideo.m_pVidModes[0] != NULL);

    int log[2];
    REQUIRE(pipe(log) == 0);
    const pid_t child = fork();
    REQUIRE(child != -1);
    if (child == 0) {
        std::signal(SIGABRT, SIG_DFL);
        dup2(log[1], STDERR_FILENO);
        g_pBaldurChitin->m_hMainAIThread = NULL; // they did not come along
        g_pBaldurChitin->m_hMusicThread = NULL;
        Begin();
        std::thread ai([] { CUtil::UtilAssert(7, "Probe.cpp", "probe", NULL); });
        for (int n = 0; n < 15; n++) {
            Sleep20ms();
        }
        if (g_pBaldurChitin->cVideo.m_pVidModes[0] == NULL) {
            _exit(3);
        }
        std::fputs("the frame is over\n", stderr);
        End();
        if (Begin()) {
            _exit(4);
        }
        ai.join();
        _exit(5);
    }
    close(log[1]);
    std::string text;
    char buffer[512];
    for (ssize_t n; (n = read(log[0], buffer, sizeof(buffer))) > 0;) {
        text.append(buffer, static_cast<size_t>(n));
    }
    close(log[0]);
    int status = 0;
    REQUIRE(waitpid(child, &status, 0) == child);
    INFO(text);
    CHECK_FALSE(WIFEXITED(status));
    CHECK((WIFSIGNALED(status) && WTERMSIG(status) == SIGABRT));
    const size_t logged = text.find("assertion failed: Probe.cpp:7: probe");
    const size_t frameOver = text.find("the frame is over");
    const size_t box = text.find("An Assertion failed in Probe.cpp at line number 7");
    REQUIRE(logged != std::string::npos);
    REQUIRE(frameOver != std::string::npos);
    REQUIRE(box != std::string::npos);
    CHECK(logged < frameOver);
    CHECK(frameOver < box);
}
#endif
