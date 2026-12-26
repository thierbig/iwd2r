#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "engine_world.h"
#include "platform/frame_gate.h"

#include <atomic>
#include <chrono>
#include <cstdlib>
#include <string>
#include <thread>
#include <vector>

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
        EnterCriticalSection(&(pArea->field_214));
        Sleep20ms();
        pGame->field_366E = 0;
        LeaveCriticalSection(&(pArea->field_214));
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
