// Test helpers: the engine as iwd2r_main starts it on a private view of the
// install (tests/data_view.h), and a new game with one party member in
// AR1000 to which creatures of the game's files are added. Header-only; the
// engine starts once per process, whichever test file asks first.
#pragma once

#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CGameArea.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenCreateChar.h"
#include "CScreenWorld.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif
#include "ScreenLayout.h"
#include "data_view.h"
#include "platform/data_dir.h"
#include "platform/window.h"

#include <algorithm>
#include <atomic>
#include <cctype>
#include <chrono>
#include <climits>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <string>
#include <thread>
#include <vector>

namespace engine_world {

namespace fs = std::filesystem;

// Initialize reads only m_hWnd. Give it an aligned window carrying the
// same handle instead of a pointer into the packed CChitin.
inline void InitializeSoundMixer()
{
    CWnd window;
    window.m_hWnd = g_pChitin->cWnd.m_hWnd;
    g_pChitin->cSoundMixer.Initialize(&window, 16, g_pChitin->GetNumberSoundChannels());
}

// The engine's private view of the install, once StartEngine made it.
inline fs::path& ViewPath()
{
    static fs::path view;
    return view;
}

inline const char* DataDir()
{
    const char* env = std::getenv("IWD2_DATA");
    return env != nullptr && *env != '\0' ? env : nullptr;
}

inline std::string Lower(std::string s)
{
    for (char& c : s)
        c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return s;
}

inline fs::path Child(const fs::path& dir, const std::string& name)
{
    std::error_code ec;
    for (const auto& entry : fs::directory_iterator(dir, ec)) {
        if (Lower(entry.path().filename().string()) == Lower(name))
            return entry.path();
    }
    return dir / name;
}

inline uint32_t Le32(const std::string& d, size_t at)
{
    return uint32_t(static_cast<unsigned char>(d[at])) | (uint32_t(static_cast<unsigned char>(d[at + 1])) << 8)
        | (uint32_t(static_cast<unsigned char>(d[at + 2])) << 16) | (uint32_t(static_cast<unsigned char>(d[at + 3])) << 24);
}

// The engine's private view of the install, removed by tests/main.cpp.
inline std::unique_ptr<DataView>& View()
{
    static std::unique_ptr<DataView> view;
    return view;
}

// The engine as iwd2r_main builds it, on a private view of the install (the
// engine writes into its data folder). One engine per process, shared by
// every test file and leaked: a second CBaldurChitin would take the globals
// from under the first one's threads. `saves` counts only for the call that
// starts it. tests/main.cpp ends the process without running destructors
// under those threads.
inline bool StartEngine(std::string& error, DataView::Saves saves = DataView::Saves::FromInstall)
{
    static bool started = false;
    static std::string startError;
    static bool tried = false;
    if (tried) {
        error = startError;
        return started;
    }
    tried = true;
    const auto fail = [&](const std::string& why) {
        startError = why;
        error = why;
        return false;
    };

#ifdef _WIN32
    _putenv_s("SDL_VIDEO_DRIVER", "dummy");
    _putenv_s("SDL_AUDIO_DRIVER", "dummy");
#else
    setenv("SDL_VIDEO_DRIVER", "dummy", 1);
    setenv("SDL_AUDIO_DRIVER", "dummy", 1);
#endif
    const std::string original = DataDir();
    View() = std::make_unique<DataView>(original, saves);
    ViewPath() = View()->Path();
#ifdef _WIN32
    _putenv_s("IWD2_DATA", View()->Path().c_str());
#else
    setenv("IWD2_DATA", View()->Path().c_str(), 1);
#endif
    const bool found = platform::ResolveDataDir();
#ifdef _WIN32
    _putenv_s("IWD2_DATA", original.c_str());
#else
    setenv("IWD2_DATA", original.c_str(), 1);
#endif
    if (!found) {
        return fail("data folder not found");
    }
#ifdef IWD2R_IWD2EE
    // The IWD2EE rules run when the data is an IWD2EE install and this names
    // the build's Lua.
    if (std::getenv("IWD2R_IWD2EE_DIR") != nullptr) {
        ::iwd2ee::DetectInstall();
    }
#endif
    std::error_code ec;
    if (!fs::exists(Child(ViewPath(), "mpsave"), ec)) {
        fs::create_directories(ViewPath() / "mpsave", ec);
    }
    const iwd2r::ScreenSize screen = iwd2r::ReadScreenSize(".\\Icewind2.ini");
    if (!screen.ok) {
        return fail(screen.error);
    }
    if (!platform::window::InitScreen(screen.width, screen.height, screen.scale)) {
        return fail("SDL video could not start");
    }
    CBaldurChitin* chitin = new CBaldurChitin();
    // The constructor leaves these two alone (the game's own object is static,
    // so zero); an assertion's ShutDown resumes the threads they name.
    chitin->m_hMainAIThread = NULL;
    chitin->m_hMessageThread = NULL;
    if (chitin->field_1932 != 0) {
        return fail("CBaldurChitin refused to start");
    }
    chitin->Init(NULL);
    POSITION pos = chitin->lEngines.GetHeadPosition();
    while (pos != NULL) {
        CWarp* pEngine = static_cast<CWarp*>(chitin->lEngines.GetNext(pos));
        if (pEngine != NULL) {
            pEngine->EngineInitialized();
        }
    }
    chitin->m_pEngineCreateChar->SetVideoMode(0);
    chitin->pActiveEngine = chitin->m_pEngineCreateChar;
    started = true;
    return true;
}

// The main loop's drawn frames (tests/test_gam.cpp's FramePump).
class FramePump {
public:
    FramePump()
        : m_running(true)
        , m_thread([this] {
            while (m_running) {
                g_pChitin->m_bDisplayStale = FALSE;
                std::this_thread::sleep_for(std::chrono::milliseconds(1));
            }
        })
    {
    }
    ~FramePump()
    {
        m_running = false;
        m_thread.join();
    }
    FramePump(const FramePump&) = delete;
    FramePump& operator=(const FramePump&) = delete;

private:
    std::atomic<bool> m_running;
    std::thread m_thread;
};

// The first finished character in the view's Characters folder
// (tests/test_combat.cpp's FinishedCharacter).
inline std::vector<BYTE> FinishedCharacter()
{
    std::vector<fs::path> files;
    std::error_code ec;
    for (const auto& entry : fs::directory_iterator(Child(ViewPath(), "Characters"), ec)) {
        if (Lower(entry.path().extension().string()) == ".chr")
            files.push_back(entry.path());
    }
    std::sort(files.begin(), files.end());
    for (const fs::path& file : files) {
        std::ifstream in(file, std::ios::binary);
        const std::string chr((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
        if (chr.size() > 0x224 && chr.compare(0, 8, "CHR V2.2") == 0) {
            const uint32_t offset = Le32(chr, 0x28);
            const uint32_t size = Le32(chr, 0x2C);
            if (offset + size <= chr.size() && chr.compare(offset, 8, "CRE V2.2") == 0)
                return std::vector<BYTE>(chr.begin() + offset, chr.begin() + offset + size);
        }
    }
    return std::vector<BYTE>();
}

// CInfGame::NewGame (0x5ABA20) on the process's one engine: the game an earlier
// test case left is destroyed first, as leaving for the main menu does
// (CInfGame::DestroyGame, 0x59FB50); NewGame asserts an empty party.
inline void NewGame()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    const bool standing = pGame->m_nCharacters != 0
        || std::any_of(std::begin(pGame->m_gameAreas), std::end(pGame->m_gameAreas),
            [](const CGameArea* pArea) { return pArea != NULL; });
    if (standing) {
        pGame->DestroyGame(FALSE, FALSE);
    }
    pGame->NewGame(FALSE, FALSE);
}

// A new game with one party member standing in AR1000 (tests/test_combat.cpp's
// NewGameInStartArea).
inline CGameSprite* NewGameInStartArea(std::vector<BYTE>& bytes)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    NewGame();

    CGameSprite* pSprite = new CGameSprite(bytes.data(),
        static_cast<LONG>(bytes.size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pSprite->m_sName = "Probe";
    pSprite->m_bGlobal = TRUE;
    pGame->SetCharacterSlot(0, pSprite->GetId());
    pGame->UpdateCharacterSlots();
    pGame->SetupCharacters(FALSE);
    for (int n = 0; n < CINFGAME_MAX_AREAS; n++) {
        if (pGame->m_gameAreas[n] != NULL)
            pGame->m_gameAreas[n]->SortLists();
    }

    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    pWorld->EngineGameInit();
    g_pBaldurChitin->pActiveEngine = pWorld;
    pGame->m_bGameLoaded = TRUE;
    return pSprite;
}

// A creature of the game's files put on the area's front list at `pos`
// (tests/test_combat.cpp's AddCreature).
inline CGameSprite* AddCreature(CGameArea* pArea, const char* resRef, const CPoint& pos)
{
    CCreatureFile creatureData;
    creatureData.SetResRef(CResRef(resRef), TRUE, TRUE);
    if (creatureData.GetDataSize() == 0) {
        return NULL;
    }
    CGameSprite* pSprite = new CGameSprite(creatureData.GetData(),
        creatureData.GetDataSize(),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        pos,
        0);
    pSprite->SetResRef(CResRef(resRef));
    creatureData.ReleaseData();
    pSprite->AddToArea(pArea, pos, 0, CGameObject::LIST_FRONT);
    return pSprite;
}

} // namespace engine_world
