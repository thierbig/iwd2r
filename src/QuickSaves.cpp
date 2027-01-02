#include "QuickSaves.h"

#include <iostream>
#include <set>
#include <string>

#include "CBaldurChitin.h"
#include "CInfGame.h"
#include "CScreenCharacter.h"
#include "platform/frame_gate.h"
#include "platform/quick_saves.h"

namespace quick_saves {

namespace {

    // The question the game asks when a save failed (CInfGame::SaveGame).
    constexpr DWORD kNotSaved = 23554;

    bool g_saving = false;
    DWORD g_question = 0;

    void Name(CInfGame& game, const char* folder)
    {
        game.m_sSaveGame = folder;
        CScreenCharacter::SAVE_NAME = folder;
    }

    LONGLONG Written(CInfGame& game, const std::string& folder)
    {
        CFileStatus status;
        if (!CFile::GetStatus(game.GetDirSaveRoot() + folder.c_str() + "\\ICEWIND2.GAM", status)) {
            return 0;
        }
        return static_cast<LONGLONG>(status.m_mtime.GetTime());
    }

    bool Move(CInfGame& game, const std::string& from, const std::string& to)
    {
        const CString sFrom = game.GetDirSaveRoot() + from.c_str();
        const CString sTo = game.GetDirSaveRoot() + to.c_str();
        if (MoveFileA(sFrom, sTo)) {
            return true;
        }
        // A folder that something else has open can't get another name.
        return g_pChitin->cDimm.DirectoryRemoveFiles(sTo + "\\")
            && g_pChitin->cDimm.DirectoryCopyFiles(sFrom + "\\", sTo + "\\")
            && game.DeleteSaveGame(from.c_str());
    }

}

bool Begin()
{
    g_saving = platform::quick_saves::Keep() > 0;
    if (!g_saving) {
        return false;
    }
    g_question = g_pBaldurChitin->m_dwCloseConfirmationStrId;
    g_pBaldurChitin->m_dwCloseConfirmationStrId = 0;
    Name(*g_pBaldurChitin->GetObjectGame(), platform::quick_saves::kNew);
    return true;
}

void End()
{
    namespace saves = platform::quick_saves;
    if (!g_saving) {
        return;
    }
    g_saving = false;
    CInfGame& game = *g_pBaldurChitin->GetObjectGame();
    const bool failed = g_pBaldurChitin->m_dwCloseConfirmationStrId == kNotSaved;
    if (g_pBaldurChitin->m_dwCloseConfirmationStrId == 0) {
        g_pBaldurChitin->m_dwCloseConfirmationStrId = g_question;
    }
    // The main thread puts the save's pictures into the folder of this name.
    const platform::frame_gate::Hold hold;
    const bool complete = !failed && game.SaveGameExists(saves::kNew);
    if (complete) {
        std::set<std::string> there;
        for (int place = 1; place <= saves::Keep(); place++) {
            if (game.SaveGameExists(saves::Folder(place).c_str())) {
                there.insert(saves::Folder(place));
            }
        }
        if (game.SaveGameExists(saves::kBackup)) {
            there.insert(saves::kBackup);
        }
        const bool backupIsNewer = Written(game, saves::kBackup) >= Written(game, saves::Folder(2));
        bool moved = true;
        for (const saves::Step& step : saves::MakeRoom(there, saves::Keep(), backupIsNewer)) {
            moved = moved && (step.to.empty() ? game.DeleteSaveGame(step.from.c_str()) != FALSE : Move(game, step.from, step.to));
        }
        // Quick Load finds the new one even if an older one stayed in its way.
        if (!Move(game, saves::kNew, saves::Folder(1)) || !moved) {
            std::cerr << "quick saves: a folder in mpsave could not be moved" << std::endl;
        }
    }
    Name(game, saves::Folder(1).c_str());
}

}
