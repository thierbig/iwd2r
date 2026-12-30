// The engine's side of the bug report (platform/bug_report.h): where the game
// is, whether it can be saved, and the report's own save. Registered at
// start-up, as src/StateDumpSources.cpp is; no exe counterpart. All of it runs
// on the AI thread at the start of an update, where no lock is held and a
// quick save runs too.

#include "mfc.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CScreenCharacter.h"
#include "CScreenWorld.h"
#include "CTimerWorld.h"
#include "platform/bug_report.h"
#include "platform/frame_gate.h"
#include "render/world_zoom.h"

#include <cstdio>
#include <cstring>
#include <string>

namespace {

struct Screen {
    const char* name;
    const void* engine;
};

const char* ScreenName(const CBaldurChitin* chitin)
{
    const Screen screens[] = {
        { "world", chitin->m_pEngineWorld },
        { "inventory", chitin->m_pEngineInventory },
        { "character record", chitin->m_pEngineCharacter },
        { "spellbook", chitin->m_pEngineSpellbook },
        { "journal", chitin->m_pEngineJournal },
        { "area map", chitin->m_pEngineMap },
        { "world map", chitin->m_pEngineWorldMap },
        { "options", chitin->m_pEngineOptions },
        { "save", chitin->m_pEngineSave },
        { "load", chitin->m_pEngineLoad },
        { "store", chitin->m_pEngineStore },
        { "start", chitin->m_pEngineStart },
        { "character creation", chitin->m_pEngineCreateChar },
        { "party selection", chitin->m_pEngineSinglePlayer },
        { "main menu", chitin->m_pEngineConnection },
        { "chapter text", chitin->m_pEngineChapter },
        { "movie", chitin->m_pEngineProjector },
        { "movie list", chitin->m_pEngineMovies },
        { "key settings", chitin->m_pEngineKeymaps },
    };
    const void* const active = chitin->pActiveEngine;
    for (const Screen& screen : screens) {
        if (active != nullptr && screen.engine == active) {
            return screen.name;
        }
    }
    return active != nullptr ? "unknown" : "none";
}

CGameArea* VisibleArea(CInfGame* game)
{
    return game != nullptr && game->m_visibleArea < CINFGAME_MAX_AREAS ? game->m_gameAreas[game->m_visibleArea] : nullptr;
}

// Why the game cannot be saved now; empty when it can. Besides the game's own
// rules: only from the world and the options, whose keys and buttons lead to a
// save, and not while another save's pictures are on their way.
std::string WhyNoSave(CBaldurChitin* chitin)
{
    CInfGame* const game = chitin->m_pObjectGame;
    if (VisibleArea(game) == nullptr || game->m_nCharacters < 1) {
        return "no game is running";
    }
    const void* const active = chitin->pActiveEngine;
    if (active != chitin->m_pEngineWorld && active != chitin->m_pEngineOptions) {
        return "a new save can only be made from the world or the options";
    }
    if (chitin->cProgressBar.m_bProgressBarActivated || game->field_366E || game->field_50D8) {
        return "the game was loading or saving";
    }
    STRREF error = -1;
    if (!game->CanSaveGame(error, FALSE, FALSE)) {
        STR_RES text;
        if (error != static_cast<STRREF>(-1) && chitin->GetTlkTable().Fetch(error, text)) {
            std::string why = (LPCSTR)text.szText;
            while (!why.empty() && (why.back() == '.' || why.back() == ' ')) {
                why.pop_back();
            }
            if (!why.empty()) {
                return why;
            }
        }
        return "the game does not allow it now";
    }
    return std::string();
}

class EngineSource : public platform::bug_report::Engine {
public:
    EngineSource() { platform::bug_report::SetEngine(this); }
    ~EngineSource() override { platform::bug_report::SetEngine(nullptr); }

    platform::bug_report::Game Read() const override
    {
        platform::bug_report::Game out;
        CBaldurChitin* const chitin = g_pBaldurChitin;
        if (chitin == nullptr) {
            out.whyNot = "no game is running";
            return out;
        }
        out.screen = ScreenName(chitin);
        CInfGame* const game = chitin->m_pObjectGame;
        if (CGameArea* const area = VisibleArea(game)) {
            char resRef[RESREF_SIZE + 1] = {};
            std::memcpy(resRef, area->m_resRef.GetResRef(), RESREF_SIZE);
            out.area = resRef;
            const unsigned long time = game->m_worldTime.m_gameTime;
            char text[64];
            std::snprintf(text, sizeof(text), "day %lu, hour %d (%lu)", time / CTimerWorld::TIMESCALE_MSEC_PER_DAY + 1, static_cast<int>(game->m_worldTime.GetCurrentHour()), time);
            out.time = text;
            out.chapter = std::to_string(game->GetCurrentChapter());
            out.party = std::to_string(game->m_nCharacters) + (game->m_nCharacters == 1 ? " character" : " characters");
            out.paused = !game->m_worldTime.m_active;
            std::snprintf(text, sizeof(text), "%.2f", render::world_zoom::Zoom(area->m_cInfinity));
            out.zoom = text;
        }
        out.whyNot = WhyNoSave(chitin);
        out.canSave = out.whyNot.empty();
        return out;
    }

    // As CMessageSaveGame::Run (0x511BE0) saves: no progress bar, and no frame
    // while it lasts. The folder is not in mpsave, so none of the player's
    // saves is touched and no list ever shows this one.
    bool Save(const std::string& folder, std::string* why) override
    {
        *why = WhyNoSave(g_pBaldurChitin);
        if (!why->empty()) {
            return false;
        }
        CInfGame* const game = g_pBaldurChitin->GetObjectGame();
        const platform::frame_gate::Hold hold;

        const CString sSaveGame = game->m_sSaveGame;
        const CString sSaveName = CScreenCharacter::SAVE_NAME;
        const ULONG nLastSaveTime = game->m_nLastSaveTime;
        const BYTE bOldFlag = game->field_50DC;
        // A failed save changes the question before the game closes.
        const DWORD dwQuestion = g_pBaldurChitin->m_dwCloseConfirmationStrId;
        const DWORD dwQuestionFlags = g_pBaldurChitin->m_dwCloseConfirmationFlags;
        game->m_sSaveGame = CString("..\\") + folder.c_str();
        CScreenCharacter::SAVE_NAME = game->m_sSaveGame;

        // The picture into mpsave\default, the save, and the picture after it.
        game->field_366E = TRUE;
        game->field_50DC = 0;
        game->SynchronousUpdate();
        game->field_50D8 = TRUE;
        // A running game is paused for a save and goes on after it, with a
        // line in the log for each; one that counts as paused is left alone.
        CScreenWorld* const world = g_pBaldurChitin->m_pEngineWorld;
        const BOOL bPaused = world->m_bPaused;
        world->m_bPaused = TRUE;
        game->SaveGame(FALSE, FALSE, TRUE);
        world->m_bPaused = bPaused;
        // SaveGame says TRUE for files it could not write: they are looked at.
        const CString sFolder = game->GetDirSave();
        const bool saved = game->SaveGameExists(game->m_sSaveGame)
            && GetFileAttributesA(sFolder + "ICEWIND2.SAV") != INVALID_FILE_ATTRIBUTES;
        if (saved) {
            game->SynchronousUpdate();
        }

        // What asks whether there is something new to save still knows.
        game->field_366E = 0;
        game->field_50D8 = FALSE;
        game->field_50DC = bOldFlag;
        g_pBaldurChitin->m_dwCloseConfirmationStrId = dwQuestion;
        g_pBaldurChitin->m_dwCloseConfirmationFlags = dwQuestionFlags;
        game->m_nLastSaveTime = nLastSaveTime;
        CScreenCharacter::SAVE_NAME = sSaveName;
        game->m_sSaveGame = sSaveGame;
        if (!saved) {
            *why = "the game could not save";
        }
        return saved;
    }
};

EngineSource g_source;

}
