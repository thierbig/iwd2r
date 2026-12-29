#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CVidInf.h"
#include "engine_world.h"

#include <atomic>
#include <chrono>
#include <cstdlib>
#include <string>
#include <thread>
#include <vector>

extern CBaldurChitin* g_pBaldurChitin;

// A script that starts a movie the game cannot play comes back to the world
// screen on the AI thread while it still denies its own object
// (CInfGame::WorldEngineActivated 0x5AF7F0). The main thread draws under the
// area's field_1FC and waits for that object, so the activation must not wait
// for the frame; the tile pool swap is left to the next one.
TEST_CASE("activating the world screen does not wait for the frame being drawn", "[area][data]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0') {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    INFO(error);
    REQUIRE(engine_world::StartEngine(error));
    engine_world::FramePump pump;

    // The activation sets the volume of every channel.
    g_pBaldurChitin->cSoundMixer.m_nMaxChannels = -1;
    g_pBaldurChitin->cSoundMixer.InitializeChannels(g_pBaldurChitin->GetNumberSoundChannels());

    std::vector<BYTE> cre = engine_world::FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    engine_world::NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pGame->GetVisibleArea();
    REQUIRE(pArea != NULL);

    // The tests open no window; a mode without tile surfaces will do.
    static CVidInf vidMode;

    std::atomic<bool> drawing(false);
    std::atomic<bool> activated(false);
    bool activatedInTime = false;

    // The frame: it ends when the activation is through, or gives up on it.
    std::thread frame([&] {
        // The shim owns the mutex on the heap. Borrow it through an aligned handle.
        CRITICAL_SECTION section { pArea->field_1FC.impl, {} };
        EnterCriticalSection(&section);
        drawing = true;
        for (int i = 0; i < 3000 && !activated; i++) {
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        activatedInTime = activated;
        LeaveCriticalSection(&section);
    });

    while (!drawing) {
        std::this_thread::yield();
    }
    pGame->WorldEngineActivated(&vidMode);
    activated = true;
    frame.join();

    CHECK(activatedInTime);

    // The next frame does the swap, once.
    CHECK(pGame->SwapPendingVRamPool() == TRUE);
    CHECK(pGame->SwapPendingVRamPool() == FALSE);

    // With no frame under way the swap happens at once.
    pGame->WorldEngineActivated(&vidMode);
    CHECK(pGame->SwapPendingVRamPool() == FALSE);
}
