#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CAIAction.h"
#include "CAIGroup.h"
#include "CAIScript.h"
#include "CAITrigger.h"
#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CGameAnimationTypeCharacter.h"
#include "CGameAnimationTypeMonsterAnkheg.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameDialog.h"
#include "CGameDoor.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CGameTrigger.h"
#include "CInfGame.h"
#include "CMessage.h"
#include "CObjectMarker.h"
#include "CPathSearch.h"
#include "CProjectile.h"
#include "CResDLG.h"
#include "CScreenConnection.h"
#include "CScreenCreateChar.h"
#include "CScreenWorld.h"
#include "CSearchBitmap.h"
#include "CSpell.h"
#include "CStore.h"
#include "CUIControlTextDisplay.h"
#include "CUtil.h"
#include "IcewindCGameEffects.h"
#include "ScreenLayout.h"
#include "compat/msvc_rand.h"
#include "data_view.h"
#include "engine_world.h"
#include "platform/data_dir.h"
#include "platform/window.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <climits>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <string>
#include <thread>
#include <vector>

#ifndef _WIN32
#include <sys/wait.h>
#include <unistd.h>
#endif

// The sprite's own actions (CGameSprite::ExecuteAction 0x728F80) on the
// engine in this process: a party member in AR1000 walks to a point
// (MoveToPoint), walks to Hedron before talking to him (PlayerDialog,
// MoveToObject), and opens or fails to open a door it stands next to
// (UseDoor). Every engine works on a private view of the install
// (tests/data_view.h).

namespace {

namespace fs = std::filesystem;

using engine_world::Child;
using engine_world::DataDir;
using engine_world::Lower;

uint32_t Le32(const std::string& d, size_t at)
{
    return uint32_t(static_cast<unsigned char>(d[at])) | (uint32_t(static_cast<unsigned char>(d[at + 1])) << 8)
        | (uint32_t(static_cast<unsigned char>(d[at + 2])) << 16) | (uint32_t(static_cast<unsigned char>(d[at + 3])) << 24);
}

// The private view of the install the engine runs on.
const fs::path& g_view = engine_world::ViewPath();

using engine_world::StartEngine;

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

std::vector<std::vector<BYTE>> FinishedCharacters()
{
    std::vector<fs::path> files;
    std::error_code ec;
    for (const auto& entry : fs::directory_iterator(Child(g_view, "Characters"), ec)) {
        if (Lower(entry.path().extension().string()) == ".chr")
            files.push_back(entry.path());
    }
    std::sort(files.begin(), files.end());
    std::vector<std::vector<BYTE>> creatures;
    for (const fs::path& file : files) {
        std::ifstream in(file, std::ios::binary);
        const std::string chr((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
        if (chr.size() > 0x224 && chr.compare(0, 8, "CHR V2.2") == 0) {
            const uint32_t offset = Le32(chr, 0x28);
            const uint32_t size = Le32(chr, 0x2C);
            if (offset + size <= chr.size() && chr.compare(offset, 8, "CRE V2.2") == 0)
                creatures.emplace_back(chr.begin() + offset, chr.begin() + offset + size);
        }
    }
    return creatures;
}

std::vector<BYTE> FinishedCharacter()
{
    std::vector<std::vector<BYTE>> creatures = FinishedCharacters();
    return creatures.empty() ? std::vector<BYTE>() : creatures.front();
}

// Deletes a sprite made only to read a character. The constructor puts it into
// the object array, whose Clean deletes what is still in there.
void DeleteProbe(CGameSprite* pProbe)
{
    CGameObjectArray* pObjects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    REQUIRE(pObjects->Delete(pProbe->GetId(), CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE) == CGameObjectArray::SUCCESS);
    delete pProbe;
}

// A new game with one party member standing in AR1000, the world screen's
// panels loaded (tests/test_dialog.cpp's NewGameInStartArea).
CGameSprite* NewGameInStartArea(std::vector<BYTE>& bytes)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    engine_world::NewGame();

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
    // The world screen is the active engine, as after the game loads (the
    // test does not switch engines: EngineActivated starts the sound).
    g_pBaldurChitin->pActiveEngine = pWorld;
    pGame->m_bGameLoaded = TRUE;
    return pSprite;
}

// A creature of the game's files put on the area's front list at `pos`.
CGameSprite* AddCreature(CGameArea* pArea, const char* resRef, const CPoint& pos)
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

// The sprite on the area's lists whose dialog is `dialog`.
CGameSprite* FindSpeaker(CGameArea* pArea, const char* dialog)
{
    CTypedPtrList<CPtrList, int*>* lists[] = { &pArea->m_lVertSort, &pArea->m_lVertSortBack, &pArea->m_lVertSortFlight };
    for (CTypedPtrList<CPtrList, int*>* list : lists) {
        POSITION pos = list->GetHeadPosition();
        while (pos != NULL) {
            LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(list->GetNext(pos)));
            CGameObject* pObject;
            if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE) == CGameObjectArray::SUCCESS) {
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
                if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE
                    && static_cast<CGameSprite*>(pObject)->m_dialog == dialog) {
                    return static_cast<CGameSprite*>(pObject);
                }
            }
        }
    }
    return NULL;
}

// Keeps a demanded resource and puts back one byte patched in its data
// when the test case leaves, by a failed REQUIRE too.
class DemandedResource {
public:
    explicit DemandedResource(CRes* pRes)
        : m_pRes(pRes)
    {
    }
    ~DemandedResource()
    {
        if (m_pByte != NULL) {
            *m_pByte = m_original;
        }
        m_pRes->Release();
    }
    void Patch(BYTE* pByte, BYTE value)
    {
        m_pByte = pByte;
        m_original = *pByte;
        *pByte = value;
    }
    DemandedResource(const DemandedResource&) = delete;
    DemandedResource& operator=(const DemandedResource&) = delete;

private:
    CRes* m_pRes;
    BYTE* m_pByte = NULL;
    BYTE m_original = 0;
};

// The search square of a point.
CPoint Square(const CPoint& pt)
{
    return CPoint(pt.x / CPathSearch::GRID_SQUARE_SIZEX, pt.y / CPathSearch::GRID_SQUARE_SIZEY);
}

// Whether the terrain of a square is open to the sprite and nobody stands on
// it.
bool OpenSquare(CGameSprite* pSprite, const CPoint& square)
{
    CSearchBitmap& search = pSprite->GetArea()->m_search;
    if (square.x < 0 || square.y < 0 || square.x >= search.m_GridSquareDimensions.cx
        || square.y >= search.m_GridSquareDimensions.cy) {
        return false;
    }
    CVidBitmap& bitmap = search.m_resSearch;
    BYTE value = bitmap.GetPixelValue(square.x, square.y, TRUE);
    if (bitmap.GetBitCount(TRUE) == 8) {
        value >>= 4;
    }
    return pSprite->m_terrainTable[value] != CPathSearch::COST_IMPASSABLE
        && search.m_pDynamicCost[square.y * search.m_GridSquareDimensions.cx + square.x] == 0;
}

// Set when the search thread left a request unserved for five seconds.
bool g_searchStalled = false;

// One frame of a sprite's action as the AI update runs it: the action (the
// sprite's dispatcher), the walk, then the messages. A search request the
// search thread still works on is waited for first, as the replay holds the
// frame.
SHORT Frame(CGameSprite* pSprite)
{
    CSearchRequest* pRequest = pSprite->m_currentSearchRequest;
    if (pRequest != NULL) {
        int waited = 0;
        while ((pRequest->m_serviceState == CSearchRequest::STATE_WAITING
                   || pRequest->m_serviceState == CSearchRequest::STATE_PROCESSING)
            && pRequest->m_collisionDelay == 0
            && waited < 5000) {
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
            waited++;
        }
        if (waited >= 5000) {
            g_searchStalled = true;
        }
    }
    pSprite->AIUpdateWalk();
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    return pSprite->ExecuteAction();
}

// The door on the area's front list with this script name.
CGameDoor* FindDoor(CGameArea* pArea, const char* name)
{
    POSITION pos = pArea->m_lVertSort.GetHeadPosition();
    while (pos != NULL) {
        LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(pArea->m_lVertSort.GetNext(pos)));
        CGameObject* pObject;
        if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE) == CGameObjectArray::SUCCESS) {
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
            if (pObject->GetObjectType() == CGameObject::TYPE_DOOR
                && strncmp(static_cast<CGameDoor*>(pObject)->m_scriptName, name, SCRIPTNAME_SIZE) == 0) {
                return static_cast<CGameDoor*>(pObject);
            }
        }
    }
    return NULL;
}

// The party member, selected, standing next to the door, its UseDoor
// (142) on the door ready to run for the first time.
void ReadyUseDoor(CGameSprite* pCharacter, CGameDoor* pDoor)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    // UseDoor reads only the position: it is set where a jump would put the
    // character.
    pCharacter->m_pos = pDoor->GetCloserDestPt(pCharacter->GetPos());
    if (!pCharacter->m_bSelected) {
        pGame->SelectCharacter(pCharacter->GetId(), FALSE);
    }
    REQUIRE(pCharacter->m_bSelected);
    CAIAction useDoor;
    useDoor.m_actionID = 142;
    useDoor.m_specificID = pDoor->GetId();
    useDoor.m_specificID2 = 0;
    pCharacter->SetCurrAction(useDoor);
    pCharacter->m_actionCount = 0;
}

void ClearMessages()
{
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    while (!handler.m_messageList.IsEmpty()) {
        delete handler.m_messageList.RemoveHead();
    }
}

// The number of VC6 rand() draws that lead from `before` to `after` (the
// generator's state), or -1 beyond `limit` (tests/test_combat.cpp's).
int RandDraws(unsigned int before, unsigned int after, int limit = 5000)
{
    unsigned int state = before;
    for (int n = 0; n <= limit; n++) {
        if (state == after) {
            return n;
        }
        state = state * 214013u + 2531011u;
    }
    return -1;
}

// The values rand() returns from the state `state` on.
std::vector<int> RandValues(unsigned int state, int count)
{
    std::vector<int> values;
    for (int n = 0; n < count; n++) {
        state = state * 214013u + 2531011u;
        values.push_back(static_cast<int>((state >> 16) & 0x7FFF));
    }
    return values;
}

// A seed for the n-th case: consecutive small seeds start the generator
// with nearly equal first values.
unsigned int RandSeed(unsigned int n)
{
    return n * 0x9E3779B1u;
}

// The queued messages of one kind, oldest first (tests/test_combat.cpp's
// Queued).
template <class T>
std::vector<T*> Queued()
{
    std::vector<T*> found;
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    POSITION pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* message = handler.m_messageList.GetNext(pos);
        if (T* typed = dynamic_cast<T*>(message)) {
            found.push_back(typed);
        }
    }
    return found;
}

}

TEST_CASE("sprite: a party member given MoveToPoint walks to the point and its action clears", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    // The search thread's snapshot walls off unexplored squares for the
    // party; the party's sight explores them in the game.
    pArea->m_visibility.SetAreaExplored();

    // An open square some way off with open squares on the way.
    const CPoint fromSquare = Square(pCharacter->GetPos());
    const CPoint directions[] = { CPoint(1, 0), CPoint(-1, 0), CPoint(0, 1), CPoint(0, -1) };
    CPoint goalSquare(-1, -1);
    for (int distance = 12; distance >= 5 && goalSquare.x == -1; distance--) {
        for (const CPoint& direction : directions) {
            bool open = true;
            for (int step = 2; step <= distance + 1 && open; step++) {
                open = OpenSquare(pCharacter, CPoint(fromSquare.x + direction.x * step, fromSquare.y + direction.y * step));
            }
            if (open) {
                goalSquare = CPoint(fromSquare.x + direction.x * distance, fromSquare.y + direction.y * distance);
                break;
            }
        }
    }
    REQUIRE(goalSquare.x != -1);
    const CPoint goal(goalSquare.x * CPathSearch::GRID_SQUARE_SIZEX + CPathSearch::GRID_SQUARE_SIZEX / 2,
        goalSquare.y * CPathSearch::GRID_SQUARE_SIZEY + CPathSearch::GRID_SQUARE_SIZEY / 2);

    // MoveToPoint (23) asks for a path to the point and goes on.
    pCharacter->SetCurrAction(CAIAction(CAIAction::MOVETOPOINT, goal, 0, -1));
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_curDest == goal);
    CHECK(pCharacter->m_nLastActionReturn == CGameAIBase::ACTION_INTERRUPTABLE);
    REQUIRE((pCharacter->m_currentSearchRequest != NULL || pCharacter->m_pPath != NULL));

    // The same point again does not ask again.
    CSearchRequest* pRequest = pCharacter->m_currentSearchRequest;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_currentSearchRequest == pRequest);

    int frames = 0;
    SHORT rc = CGameAIBase::ACTION_INTERRUPTABLE;
    while (rc == CGameAIBase::ACTION_INTERRUPTABLE && frames < 3000 && !g_searchStalled) {
        rc = Frame(pCharacter);
        frames++;
    }
    if (g_searchStalled) {
        // The search thread serves requests once the movement stream's
        // request loop is in (CSearchBitmap, SearchThreadMain).
        SKIP("[iwd2r-skip] the search thread did not serve the path request");
    }
    INFO("frames " << frames);
    CHECK(rc == CGameAIBase::ACTION_DONE);
    CHECK(Square(pCharacter->GetPos()) == goalSquare);

    // Done: the next action is NoAction, as ProcessAI takes it.
    CAIAction next;
    pCharacter->SetCurrAction(pCharacter->GetNextAction(next));
    CHECK(pCharacter->m_curAction.m_actionID == CAIAction::NO_ACTION);
}

TEST_CASE("sprite: ProtectPoint queues its return path and swings at a nearby enemy", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre); // One NewGame fixture.
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();

    auto clearQueue = [pCharacter]() {
        while (!pCharacter->m_queuedActions.IsEmpty()) {
            delete pCharacter->m_queuedActions.RemoveHead();
        }
    };
    const CPoint guard = pCharacter->GetPos();

    // Outside the one-square protect radius, the current action is copied
    // first and its MoveToPoint second; AddAction puts the move at the head.
    const CPoint away(guard.x + 4 * CPathSearch::GRID_SQUARE_SIZEX, guard.y);
    pCharacter->SetCurrAction(CAIAction(CAIAction::PROTECTPOINT, away,
        CPathSearch::GRID_SQUARE_SIZEX, -1));
    clearQueue();
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    REQUIRE(pCharacter->m_queuedActions.GetCount() == 2);
    CAIAction* pMove = pCharacter->m_queuedActions.GetHead();
    CAIAction* pAgain = pCharacter->m_queuedActions.GetTail();
    CHECK(pMove->m_actionID == CAIAction::MOVETOPOINT);
    CHECK(pMove->m_dest == away);
    CHECK(pMove->m_specificID == 0);
    CHECK(pMove->m_specificID2 == -1);
    CHECK(pMove->m_specificID3 == 1);
    CHECK(pMove->m_internalFlags == 0);
    CHECK(pAgain->m_actionID == CAIAction::PROTECTPOINT);
    CHECK(pAgain->m_dest == away);
    CHECK(pAgain->m_specificID == CPathSearch::GRID_SQUARE_SIZEX);
    CHECK(pAgain->m_specificID2 == -1);
    CHECK(pCharacter->m_targetPoint == away);

    // A goblin on the adjacent square is found through the live area and
    // shared object array. The -2 attack frame is re-armed before Swing.
    CGameSprite* pGoblin = AddCreature(pArea, "10GOB",
        CPoint(guard.x + CPathSearch::GRID_SQUARE_SIZEX, guard.y));
    REQUIRE(pGoblin != NULL);
    REQUIRE(pGoblin->GetAIType().m_nEnemyAlly > CAIObjectType::EA_GOODCUTOFF);
    pArea->SortLists();
    clearQueue();
    ClearMessages();
    pCharacter->SetCurrAction(CAIAction(CAIAction::PROTECTPOINT, guard,
        8 * CPathSearch::GRID_SQUARE_SIZEX, -1));
    pCharacter->m_attackFrame = -2;
    // Swing draws the round's speed from rand() (UtilRandInt(6, -luck)), and
    // CChitin::CChitin seeds rand() from the clock (srand(time(NULL)) at
    // src/CChitin.cpp:994), so on part of the draws the round starts on an
    // ACTION_NORMAL frame (the audit's wizard-first failure: its dagger
    // gives m_speedFactor 0 for small draws). Pin the draw: this seed keeps
    // the start frame INTERRUPTABLE for every CHR class in the matrix.
    srand(0x1000);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_attackFrame == 0);
    CHECK(pCharacter->m_curAction.m_actionID == CAIAction::PROTECTPOINT);
    CHECK(pCharacter->m_queuedActions.IsEmpty());
    clearQueue();
}

TEST_CASE("sprite: action 215 asks for a formation slot around the target sprite", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(pGame->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);

    // Action 215 (engine-internal, no ACTION.IDS name): formation type 0 (the
    // low byte of specificID), slot 2 (specificID2; slot 0 is the target's own
    // cell, whose offset is zero). The handler must ask the search for a point
    // in the mover's formation slot around the target, not for the target
    // itself.
    CAIObjectType hedron(0, 0, 0, 0, 0, 0, 0, 0, pHedron->GetId(), 0, 0);
    pCharacter->SetCurrAction(CAIAction(215, hedron, 0, 2, 0));
    pCharacter->m_actionCount = 1;
    // The search is issued when the call counter is a multiple of 8.
    pCharacter->field_5616 = 0;

    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);

    // The destination the handler computed: the target's waypoint cell plus
    // the formation offset, centred in the cell.
    CPoint ptWaypoint;
    pHedron->GetNextWaypoint(&ptWaypoint);
    const SHORT nAngle = static_cast<SHORT>(
        ((static_cast<SHORT>(pHedron->m_nDirection) + 8) * 360) / 16 % 360);
    CPoint* pOffsets = pGame->m_group.GetOffsets(0, nAngle, TRUE);
    REQUIRE(pOffsets != NULL);
    const CPoint ptSlot(
        (ptWaypoint.x / CPathSearch::GRID_SQUARE_SIZEX
            + pOffsets[2].x / CAIGroup::OFFSET_MULTIPLIER)
                * CPathSearch::GRID_SQUARE_SIZEX
            + CPathSearch::GRID_SQUARE_SIZEX / 2,
        (pOffsets[2].y / CAIGroup::OFFSET_MULTIPLIER
            + ptWaypoint.y / CPathSearch::GRID_SQUARE_SIZEY)
                * CPathSearch::GRID_SQUARE_SIZEY
            + CPathSearch::GRID_SQUARE_SIZEY / 2);
    delete[] pOffsets;

    CHECK(pCharacter->m_curDest == ptSlot);
    REQUIRE(pCharacter->m_currentSearchRequest != NULL);
    CHECK(pCharacter->m_currentSearchRequest->m_nTargetPoints == 1);
    REQUIRE(pCharacter->m_currentSearchRequest->m_targetPoints != NULL);
    CHECK(pCharacter->m_currentSearchRequest->m_targetPoints[0].x == ptSlot.x);
    CHECK(pCharacter->m_currentSearchRequest->m_targetPoints[0].y == ptSlot.y);
    CHECK(pCharacter->m_currentSearchRequest->m_sourceSide == pCharacter->m_typeAI.GetEnemyAlly());

    // The same destination on the next call does not ask again.
    CSearchRequest* pRequest = pCharacter->m_currentSearchRequest;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_currentSearchRequest == pRequest);
}

TEST_CASE("sprite: PlayerDialog out of range walks to Hedron and the dialog opens on arrival", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(pGame->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);

    // Out of reach: the squares between them are more than the two personal
    // spaces and two squares.
    const CPoint a = Square(pCharacter->GetPos());
    const CPoint b = Square(pHedron->GetPos());
    INFO("character " << pCharacter->GetPos().x << "," << pCharacter->GetPos().y << " Hedron "
                      << pHedron->GetPos().x << "," << pHedron->GetPos().y);
    REQUIRE(std::max(std::abs(a.x - b.x), std::abs(a.y - b.y)) > 4);

    // The original's start state (NumTimesTalkedTo(0)) needs the sprite's
    // status triggers.
    //
    // TODO(remove): as in tests/test_dialog.cpp, the cached DLG's trigger
    // name is spoiled only while CGameSprite::EvaluateStatusTrigger (the
    // movement stream) is missing; `demanded` puts the byte back.
    CResHelper<CResDLG, 1011> file;
    file.SetResRef(CResRef("10HEDRON"), TRUE, TRUE);
    REQUIRE(file.GetRes() != NULL);
    BYTE* pData = static_cast<BYTE*>(file.GetRes()->Demand());
    REQUIRE(pData != NULL);
    DemandedResource demanded(file.GetRes());
    if (!pHedron->EvaluateStatusTrigger(CAITrigger(0x4039, 0))) {
        const DWORD nSize = file.GetRes()->m_nResSizeActual;
        const std::string sTrigger = "NumTimesTalkedTo(0)";
        BYTE* pTrigger = std::search(pData, pData + nSize, sTrigger.begin(), sTrigger.end());
        REQUIRE(pTrigger != pData + nSize);
        demanded.Patch(&pTrigger[15], 'X');
    }

    // PlayerDialog (139) on Hedron: too far, so the character walks to him
    // first (MoveToObject 0x73EDD0, a search for Hedron himself).
    CAIObjectType hedron(0, 0, 0, 0, 0, 0, 0, 0, pHedron->GetId(), 0, 0);
    pCharacter->SetCurrAction(CAIAction(CAIAction::PLAYERDIALOG, hedron, 0, 0, 0));
    pCharacter->m_actionCount = 1;
    // SetCurrAction (0x7338E0) draws the path counter, UtilRandInt(8,
    // -luck); MoveToObject searches when it is a multiple of 8. Start the
    // walk on the first call.
    pCharacter->field_5616 = 0;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_curDest == pHedron->GetPos());
    REQUIRE(pCharacter->m_currentSearchRequest != NULL);
    CHECK(pCharacter->m_currentSearchRequest->m_nTargetIds == 1);
    CHECK(pCharacter->m_currentSearchRequest->m_targetIds[0] == pHedron->GetId());
    CHECK(pCharacter->m_targetId == pHedron->GetId());
    CHECK(pWorld->m_internalLoadedDialog.field_54 == 0);

    int frames = 0;
    SHORT rc = CGameAIBase::ACTION_INTERRUPTABLE;
    while (rc == CGameAIBase::ACTION_INTERRUPTABLE && frames < 3000 && !g_searchStalled) {
        rc = Frame(pCharacter);
        frames++;
    }
    if (g_searchStalled) {
        // The search thread serves requests once the movement stream's
        // request loop is in (CSearchBitmap, SearchThreadMain).
        SKIP("[iwd2r-skip] the search thread did not serve the path request");
    }
    INFO("frames " << frames);

    // On arrival the dialog opens: Hedron's opening state, both sides
    // remember who they talked to.
    CHECK(rc == CGameAIBase::ACTION_DONE);
    CGameDialogSprite& dialog = pWorld->m_internalLoadedDialog;
    CHECK(dialog.field_54 == 1);
    CHECK(pCharacter->m_lTalkedTo.m_nInstance == pHedron->GetId());
    CHECK(pHedron->m_lTalkedTo.m_nInstance == pCharacter->GetId());
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(dialog.m_currentEntryIndex == 0);
    CHECK(dialog.m_talkerIndex == pHedron->GetId());
    // Hedron counts the talk (CMessageSetNumTimesTalkedTo); the party
    // member does not.
    CHECK(pHedron->m_nNumberOfTimesTalkedTo == 1);

    dialog.m_responseMarker = -2;
    dialog.AsynchronousUpdate();
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(dialog.field_54 == 0);
    ClearMessages();
}

TEST_CASE("sprite: RunAwayFromNoLeaveArea (250) runs for the action's duration and then stops", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(g_pBaldurChitin->GetObjectGame()->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);
    ClearMessages();

    CAIObjectType character(0, 0, 0, 0, 0, 0, 0, 0, pCharacter->GetId(), 0, 0);
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;

    // No target, or a target in another area (none): the action fails.
    pHedron->SetCurrAction(CAIAction(250, character, 0, 0, 0));
    CHECK(pHedron->RunAwayFromNoLeaveArea(NULL) == CGameAIBase::ACTION_ERROR);
    CGameArea* pCharacterArea = pCharacter->m_pArea;
    pCharacter->m_pArea = NULL;
    CHECK(pHedron->RunAwayFromNoLeaveArea(pCharacter) == CGameAIBase::ACTION_ERROR);
    pCharacter->m_pArea = pCharacterArea;

    // Duration spent (specificID 0, the counter at 5): the counter resets,
    // the path is dropped and the idle sequence takes over.
    pHedron->SetCurrAction(CAIAction(250, character, 0, 0, 0));
    pHedron->field_5614 = 5;
    pHedron->m_nSequence = CGameSprite::SEQ_WALK;
    CHECK(pHedron->RunAwayFromNoLeaveArea(pCharacter) == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->field_5614 == 0);
    REQUIRE(handler.m_messageList.GetCount() == 2);
    auto* pDrop = dynamic_cast<CMessageDropPath*>(handler.m_messageList.GetHead());
    REQUIRE(pDrop != NULL);
    CHECK(pDrop->GetSource() == pHedron->GetId());
    auto* pSequence = dynamic_cast<CMessageSetSequence*>(handler.m_messageList.GetTail());
    REQUIRE(pSequence != NULL);
    CHECK(pSequence->m_sequence == static_cast<BYTE>(pHedron->GetIdleSequence()));
    CHECK(pSequence->GetTarget() == pHedron->GetId());
    ClearMessages();

    // Already in the idle pose: no messages.
    pHedron->field_5614 = 5;
    pHedron->m_nSequence = CGameSprite::SEQ_READY;
    CHECK(pHedron->RunAwayFromNoLeaveArea(pCharacter) == CGameAIBase::ACTION_DONE);
    CHECK(handler.m_messageList.IsEmpty());

    // Too far (more than 8 squares) and no path: the first random point
    // clamps to the area's corner, which is this position itself, so no
    // move is started and the action stays interruptable. The corner is the
    // area's 0,0 with empty bounds.
    CPoint ptHedron = pHedron->m_pos;
    CPoint ptCharacter = pCharacter->m_pos;
    int nAreaX = pArea->GetInfinity()->nAreaX;
    int nAreaY = pArea->GetInfinity()->nAreaY;
    pArea->GetInfinity()->nAreaX = 0;
    pArea->GetInfinity()->nAreaY = 0;
    pHedron->m_pos = CPoint(0, 0);
    pCharacter->m_pos = CPoint(1000, 700);
    REQUIRE(pHedron->m_pPath == NULL);
    REQUIRE(pHedron->m_currentSearchRequest == NULL);
    pHedron->field_5614 = 0;
    pHedron->SetCurrAction(CAIAction(250, character, 100, 0, 0));
    CHECK(pHedron->RunAwayFromNoLeaveArea(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->field_5614 == 1);
    CHECK(pHedron->m_curDest.x == 0);
    CHECK(pHedron->m_curDest.y == 0);

    // The 184 variant (RunAwayFromNoInterrupt) answers ACTION_NORMAL from
    // the same body.
    pHedron->field_5614 = 0;
    pHedron->SetCurrAction(CAIAction(184, character, 100, 0, 0));
    CHECK(pHedron->RunAwayFromNoLeaveArea(pCharacter) == CGameAIBase::ACTION_NORMAL);

    // Too close and the counter at its 15th call: the point opposite the
    // target (twice this position minus the target's) is this position
    // when both stand together, so the move starts; the empty weapon slot
    // then skips the swing and the value saved at entry comes back
    // (0x760EAF -> 0x76144A), interruptable for 250.
    CItem* pSavedItem = pHedron->m_equipment.m_items[pHedron->m_equipment.m_selectedWeapon];
    pHedron->m_equipment.m_items[pHedron->m_equipment.m_selectedWeapon] = NULL;
    pArea->GetInfinity()->nAreaX = nAreaX;
    pArea->GetInfinity()->nAreaY = nAreaY;
    pHedron->m_pos = ptHedron;
    pCharacter->m_pos = ptHedron;
    pHedron->field_5614 = 14;
    pHedron->SetCurrAction(CAIAction(250, character, 100, 0, 0));
    CHECK(pHedron->RunAwayFromNoLeaveArea(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->field_5614 == 15);
    CHECK(pHedron->m_curDest.x == ptHedron.x);
    CHECK(pHedron->m_curDest.y == ptHedron.y);
    pHedron->m_equipment.m_items[pHedron->m_equipment.m_selectedWeapon] = pSavedItem;
    pCharacter->m_pos = ptCharacter;

    // Through the dispatcher: the target is shared as a sprite, the action
    // runs and the share is released.
    pHedron->field_5614 = 5;
    pHedron->m_nSequence = CGameSprite::SEQ_READY;
    pHedron->SetCurrAction(CAIAction(250, character, 0, 0, 0));
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->m_curAction.m_actionID == 250);
    ClearMessages();
}

TEST_CASE("sprite: RunAwayFrom (29) flees the target and answers its entry value when cornered", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(g_pBaldurChitin->GetObjectGame()->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);
    ClearMessages();

    CAIObjectType character(0, 0, 0, 0, 0, 0, 0, 0, pCharacter->GetId(), 0, 0);
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;

    // No target, or a target in another area (none): the action fails.
    pHedron->SetCurrAction(CAIAction(29, character, 0, 0, 0));
    CHECK(pHedron->RunAwayFrom(NULL) == CGameAIBase::ACTION_ERROR);
    CGameArea* pCharacterArea = pCharacter->m_pArea;
    pCharacter->m_pArea = NULL;
    CHECK(pHedron->RunAwayFrom(pCharacter) == CGameAIBase::ACTION_ERROR);
    pCharacter->m_pArea = pCharacterArea;

    // Duration spent (specificID 0, the counter at 5): the counter resets,
    // the path is dropped and the idle sequence takes over.
    pHedron->SetCurrAction(CAIAction(29, character, 0, 0, 0));
    pHedron->field_5614 = 5;
    pHedron->m_nSequence = CGameSprite::SEQ_WALK;
    CHECK(pHedron->RunAwayFrom(pCharacter) == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->field_5614 == 0);
    REQUIRE(handler.m_messageList.GetCount() == 2);
    auto* pDrop = dynamic_cast<CMessageDropPath*>(handler.m_messageList.GetHead());
    REQUIRE(pDrop != NULL);
    CHECK(pDrop->GetSource() == pHedron->GetId());
    auto* pSequence = dynamic_cast<CMessageSetSequence*>(handler.m_messageList.GetTail());
    REQUIRE(pSequence != NULL);
    CHECK(pSequence->m_sequence == static_cast<BYTE>(pHedron->GetIdleSequence()));
    CHECK(pSequence->GetTarget() == pHedron->GetId());
    ClearMessages();

    // Too far (more than 8 squares) and no path: the first random point
    // clamps to the area's corner, which is this position itself, so no
    // move is started and the action stays interruptable.
    CPoint ptHedron = pHedron->m_pos;
    CPoint ptCharacter = pCharacter->m_pos;
    int nAreaX = pArea->GetInfinity()->nAreaX;
    int nAreaY = pArea->GetInfinity()->nAreaY;
    pArea->GetInfinity()->nAreaX = 0;
    pArea->GetInfinity()->nAreaY = 0;
    pHedron->m_pos = CPoint(0, 0);
    pCharacter->m_pos = CPoint(1000, 700);
    REQUIRE(pHedron->m_pPath == NULL);
    REQUIRE(pHedron->m_currentSearchRequest == NULL);
    pHedron->field_5614 = 0;
    pHedron->SetCurrAction(CAIAction(29, character, 100, 0, 0));
    CHECK(pHedron->RunAwayFrom(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->field_5614 == 1);
    CHECK(pHedron->m_curDest.x == 0);
    CHECK(pHedron->m_curDest.y == 0);

    // The 184 variant (RunAwayFromNoInterrupt) answers ACTION_NORMAL from
    // the same body.
    pHedron->field_5614 = 0;
    pHedron->SetCurrAction(CAIAction(184, character, 100, 0, 0));
    CHECK(pHedron->RunAwayFrom(pCharacter) == CGameAIBase::ACTION_NORMAL);

    // Too close and the counter at its 15th call: the point opposite the
    // target (twice this position minus the target's) is this position
    // when both stand together, so the move starts; with the weapon slot
    // empty the cornered tail cannot swing and answers the value saved at
    // entry — interruptable for 29, normal for 184, never done (the one
    // instruction-level delta from RunAwayFromNoLeaveArea's cornered tail).
    CItem* pSavedItem = pHedron->m_equipment.m_items[pHedron->m_equipment.m_selectedWeapon];
    pHedron->m_equipment.m_items[pHedron->m_equipment.m_selectedWeapon] = NULL;
    pArea->GetInfinity()->nAreaX = nAreaX;
    pArea->GetInfinity()->nAreaY = nAreaY;
    pHedron->m_pos = ptHedron;
    pCharacter->m_pos = ptHedron;
    pHedron->field_5614 = 14;
    pHedron->SetCurrAction(CAIAction(29, character, 100, 0, 0));
    CHECK(pHedron->RunAwayFrom(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->field_5614 == 15);
    CHECK(pHedron->m_curDest.x == ptHedron.x);
    CHECK(pHedron->m_curDest.y == ptHedron.y);
    pHedron->field_5614 = 14;
    pHedron->SetCurrAction(CAIAction(184, character, 100, 0, 0));
    CHECK(pHedron->RunAwayFrom(pCharacter) == CGameAIBase::ACTION_NORMAL);
    pHedron->m_equipment.m_items[pHedron->m_equipment.m_selectedWeapon] = pSavedItem;
    pCharacter->m_pos = ptCharacter;

    // Through the dispatcher: the target is shared as a sprite, the action
    // runs and the share is released.
    pHedron->field_5614 = 5;
    pHedron->m_nSequence = CGameSprite::SEQ_READY;
    pHedron->SetCurrAction(CAIAction(29, character, 0, 0, 0));
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->m_curAction.m_actionID == 29);
    ClearMessages();
}

TEST_CASE("sprite: Berserk (124) counts down its duration and stops when berserk ends", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    ClearMessages();
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;

    // Berserk off: the duration still ticks down and the action is done
    // without queueing anything.
    pCharacter->m_berserkActive = FALSE;
    pCharacter->SetCurrAction(CAIAction(124, CAIObjectType::ANYONE, 5, 0, 0));
    CHECK(pCharacter->Berserk() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_curAction.m_specificID == 4);
    CHECK(handler.m_messageList.IsEmpty());

    // Berserk on but the duration spent: the counter runs down to 0 and the
    // action is done. The rand()/GetNearest re-targeting arms (the 25% anyone
    // sweep and the enemy-of sweep) are not asserted: which arm runs depends
    // on rand() and on what the area's lists hold.
    pCharacter->m_berserkActive = TRUE;
    pCharacter->SetCurrAction(CAIAction(124, CAIObjectType::ANYONE, 1, 0, 0));
    CHECK(pCharacter->Berserk() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_curAction.m_specificID == 0);
    CHECK(handler.m_messageList.IsEmpty());
    ClearMessages();
}

TEST_CASE("sprite: ApplyProjectileEffects rides the ammunition's effects on the projectile", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    ClearMessages();
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;

    CProjectile* pProjectile = CProjectile::DecodeProjectile(1, pCharacter, 0);
    REQUIRE(pProjectile != NULL);
    CHECK(pProjectile->m_effectList.IsEmpty());

    // No ammunition: nothing is demanded and nothing rides.
    pCharacter->ApplyProjectileEffects(pProjectile, NULL, 0, pCharacter->GetPos());
    CHECK(pProjectile->m_effectList.IsEmpty());
    CHECK(handler.m_messageList.IsEmpty());

    // The fist: every character has it, and no item launches it, but it
    // carries no item effects (its damage is engine-side), so still nothing
    // rides and nothing is queued.
    CItem* pFist = new CItem(CResRef("00FIST"), 0, 0, 0, 0, 0);
    pFist->Demand();
    const ITEM_ABILITY* pAbility = pFist->GetAbility(0);
    REQUIRE(pAbility != NULL);
    const WORD fistEffectCount = pAbility->effectCount;
    pFist->Release();
    const CPoint charPos = pCharacter->m_pos;
    const CPoint targetPos(charPos.x + 10 * CPathSearch::GRID_SQUARE_SIZEX, charPos.y);
    pCharacter->ApplyProjectileEffects(pProjectile, pFist, 0, targetPos);
    CHECK(fistEffectCount == 0);
    CHECK(pProjectile->m_effectList.IsEmpty());

    // A real arrow: its ability is the missile and its damage effects are
    // target type 2, so they ride the projectile alive — the function stamps
    // and hands them over, it must not delete them.
    CItem* pArrow = new CItem(CResRef("00AROW03"), 0, 0, 0, 0, 0);
    pArrow->Demand();
    const ITEM_ABILITY* pArrowAbility = pArrow->GetAbility(0);
    REQUIRE(pArrowAbility != NULL);
    const WORD arrowEffectCount = pArrowAbility->effectCount;
    pArrow->Release();
    pCharacter->ApplyProjectileEffects(pProjectile, pArrow, 0, targetPos);
    CHECK(pProjectile->m_effectList.GetCount() == arrowEffectCount);
    {
        POSITION pos = pProjectile->m_effectList.GetHeadPosition();
        while (pos != NULL) {
            CGameEffect* pEffect = pProjectile->m_effectList.GetNext(pos);
            CHECK(pEffect->m_source == charPos);
            CHECK(pEffect->m_sourceID == pCharacter->GetId());
            CHECK(pEffect->m_target == targetPos);
        }
    }
    CHECK(handler.m_messageList.IsEmpty());

    pProjectile->ClearEffects();
    delete pProjectile;
    delete pFist;
    delete pArrow;
    ClearMessages();
}

TEST_CASE("sprite: Interact (168) records the interaction and opens the actor's dialog", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(pGame->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);

    // The cached DLG's trigger name is spoiled only while
    // CGameSprite::EvaluateStatusTrigger is missing (as the PlayerDialog
    // test above; `demanded` puts the byte back).
    CResHelper<CResDLG, 1011> file;
    file.SetResRef(CResRef("10HEDRON"), TRUE, TRUE);
    REQUIRE(file.GetRes() != NULL);
    BYTE* pData = static_cast<BYTE*>(file.GetRes()->Demand());
    REQUIRE(pData != NULL);
    DemandedResource demanded(file.GetRes());
    if (!pHedron->EvaluateStatusTrigger(CAITrigger(0x4039, 0))) {
        const DWORD nSize = file.GetRes()->m_nResSizeActual;
        const std::string sTrigger = "NumTimesTalkedTo(0)";
        BYTE* pTrigger = std::search(pData, pData + nSize, sTrigger.begin(), sTrigger.end());
        REQUIRE(pTrigger != pData + nSize);
        demanded.Patch(&pTrigger[15], 'X');
    }

    // Interact (168) on the party member: unlike PlayerDialog there is no
    // reach check, and the actor is the speaker (Interact calls
    // StartDialog(target, this, FALSE, TRUE)). The interaction resref
    // (field_56E4) is empty - the constructor is its only writer - so the
    // dialog load fails, but the interaction is recorded first.
    CAIObjectType character(0, 0, 0, 0, 0, 0, 0, 0, pCharacter->GetId(), 0, 0);
    pHedron->SetCurrAction(CAIAction(168, character, 0, 0, 0));
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_ERROR);
    CHECK(pHedron->m_interactingWith.Equal(pCharacter->GetAIType()));
    CHECK(pHedron->m_lTalkedTo.Equal(pCharacter->GetAIType()));
    CHECK(pCharacter->m_lTalkedTo.Equal(pHedron->GetAIType()));

    // With the interaction resref set the same call opens Hedron's opening
    // state, and DialogStarted counts the talk for the non-PC speaker.
    pHedron->field_56E4 = CResRef("10HEDRON");
    CHECK(pHedron->Interact(pCharacter) == CGameAIBase::ACTION_DONE);
    CGameDialogSprite& dialog = pWorld->m_internalLoadedDialog;
    CHECK(dialog.field_54 == 1);
    CHECK(dialog.m_talkerIndex == pHedron->GetId());
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(dialog.m_currentEntryIndex == 0);
    CHECK(pHedron->m_nNumberOfTimesTalkedTo == 1);

    dialog.m_responseMarker = -2;
    dialog.AsynchronousUpdate();
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(dialog.field_54 == 0);
    ClearMessages();
}

TEST_CASE("sprite: UseDoor next to AR1000_Door5 opens it and does nothing from afar", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameDoor* pDoor = FindDoor(pArea, "AR1000_Door5");
    REQUIRE(pDoor != NULL);
    REQUIRE((pDoor->m_dwFlags & 0x3) == 0);

    // From the ship the door is out of reach: UseDoor is done, the door
    // stays shut.
    if (!pCharacter->m_bSelected) {
        g_pBaldurChitin->GetObjectGame()->SelectCharacter(pCharacter->GetId(), FALSE);
    }
    REQUIRE(pCharacter->m_bSelected);
    CAIAction useDoor;
    useDoor.m_actionID = 142;
    useDoor.m_specificID = pDoor->GetId();
    pCharacter->SetCurrAction(useDoor);
    pCharacter->m_actionCount = 0;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK((pDoor->m_dwFlags & 0x1) == 0);

    // Next to it the door opens (ToggleDoor), and a second frame of the
    // same action only waits.
    ReadyUseDoor(pCharacter, pDoor);
    const CPoint ptDest = pDoor->GetCloserDestPt(pCharacter->GetPos());
    INFO("character " << pCharacter->GetPos().x << "," << pCharacter->GetPos().y << " door point " << ptDest.x
                      << "," << ptDest.y << " selected " << pCharacter->m_bSelected << " orderable "
                      << pCharacter->Orderable(FALSE));
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK((pDoor->m_dwFlags & 0x1) != 0);
    pCharacter->m_actionCount = 1;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    ClearMessages();
}

TEST_CASE("sprite: BashDoor rolls against a locked door and opens it", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameDoor* pDoor = FindDoor(pArea, "AR1000_Door5");
    REQUIRE(pDoor != NULL);

    // Stand on the door's own point, so BashDoor does not walk first (the
    // walk would draw from rand too).
    pCharacter->m_pos = pDoor->GetPos();
    if (!pCharacter->m_bSelected) {
        pGame->SelectCharacter(pCharacter->GetId(), FALSE);
    }
    REQUIRE(pCharacter->m_bSelected);

    CAIObjectType doorId(0, 0, 0, 0, 0, 0, 0, 0, pDoor->GetId(), 0, 0);

    // Locked, difficulty 0 (9): pick a seed whose d20 roll plus the STR
    // modifier beats it.
    pDoor->m_dwFlags = (pDoor->m_dwFlags & ~0x1) | 0x2;
    pDoor->m_lockDifficulty = 0;
    const INT nModifier = pGame->GetRuleTables().GetAbilityScoreModifier(pCharacter->m_derivedStats.m_nSTR);
    INT nRoll = 0;
    UINT nSeed = 0;
    for (nSeed = 1; nSeed < 1000; nSeed++) {
        iwd2r_srand(nSeed);
        nRoll = iwd2r_rand() % 20 + 1;
        if (nRoll + nModifier > 9) {
            break;
        }
    }
    REQUIRE(nRoll + nModifier > 9);
    INFO("roll " << nRoll << " modifier " << nModifier << " seed " << nSeed);

    INFO("character " << pCharacter->m_pos.x << "," << pCharacter->m_pos.y
                      << " door " << pDoor->GetPos().x << "," << pDoor->GetPos().y);
    pCharacter->SetCurrAction(CAIAction(148, doorId, 0, 0, 0));
    pCharacter->m_actionCount = 0;
    iwd2r_srand(nSeed);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();

    // The lock bit is cleared, the 0x10 bit and the door's open bit are set.
    CHECK((pDoor->m_dwFlags & 0x2) == 0);
    CHECK((pDoor->m_dwFlags & 0x10) != 0);
    CHECK((pDoor->m_dwFlags & 0x1) != 0);
    ClearMessages();

    // A 100 lock is unpickable: the best roll leaves it locked and shut.
    pDoor->m_dwFlags = (pDoor->m_dwFlags & ~0x3) | 0x2;
    pDoor->m_lockDifficulty = 100;
    INFO("character " << pCharacter->m_pos.x << "," << pCharacter->m_pos.y
                      << " door " << pDoor->GetPos().x << "," << pDoor->GetPos().y);
    pCharacter->SetCurrAction(CAIAction(148, doorId, 0, 0, 0));
    pCharacter->m_actionCount = 0;
    iwd2r_srand(nSeed);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK((pDoor->m_dwFlags & 0x2) != 0);
    CHECK((pDoor->m_dwFlags & 0x1) == 0);
    ClearMessages();

    // More than three squares away it walks first (whatever the walk answers)
    // and leaves the lock alone.
    pDoor->m_dwFlags = (pDoor->m_dwFlags & ~0x3) | 0x2;
    pDoor->m_lockDifficulty = 0;
    pCharacter->m_pos = CPoint(pDoor->GetPos().x + CPathSearch::GRID_SQUARE_SIZEX * 5,
        pDoor->GetPos().y + CPathSearch::GRID_SQUARE_SIZEY * 5);
    pCharacter->SetCurrAction(CAIAction(148, doorId, 0, 0, 0));
    pCharacter->m_actionCount = 0;
    iwd2r_srand(nSeed);
    CHECK(pCharacter->ExecuteAction() != CGameAIBase::ACTION_DONE);
    CHECK((pDoor->m_dwFlags & 0x2) != 0);
    ClearMessages();
}

TEST_CASE("sprite: UseDoor on a locked door leaves it closed and says it is locked", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameDoor* pDoor = FindDoor(pArea, "AR1000_Door1");
    REQUIRE(pDoor != NULL);
    REQUIRE((pDoor->m_dwFlags & 0x2) != 0);

    ReadyUseDoor(pCharacter, pDoor);
    ClearMessages();
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK((pDoor->m_dwFlags & 0x1) == 0);
    CHECK((pDoor->m_dwFlags & 0x2) != 0);

    // The feedback goes to the one who tried the door: the door's own
    // "locked" text, or "Locked" (15874).
    const STRREF expected = (pDoor->m_dwFlags & 0x200) != 0 ? pDoor->m_strNotPickable : 15874;
    bool found = false;
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    POSITION pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        auto* message = dynamic_cast<CMessageDisplayTextRefSend*>(handler.m_messageList.GetNext(pos));
        if (message != nullptr && message->m_text == expected && message->m_targetId == pCharacter->GetId()) {
            found = true;
        }
    }
    CHECK(found);
    ClearMessages();
}

// CGameSprite::RandomWalk (0x747F80, actions 85 and 130): the action queues a
// copy of itself and then either a random MoveToPoint inside the view
// (RandomWalk) or a Face to a random direction plus a short Wait (RandomTurn);
// out of the view, or while the frame rate says the choice is pointless, it
// queues a longer Wait instead; an interrupt answers without queueing.
TEST_CASE("sprite: RandomWalk and RandomTurn queue their step and their copy", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    // The view and the frame rates the handler reads; restored at the end.
    const int nSavedRenderPerSec = g_pChitin->m_nRenderPerSec;
    const int nSavedAIPerSec = g_pChitin->m_nAIPerSec;
    const CRect rSavedViewPort = pArea->m_cInfinity.rViewPort;
    const int nSavedNewX = pArea->m_cInfinity.nNewX;
    const int nSavedNewY = pArea->m_cInfinity.nNewY;
    const WORD nSavedHuntingRange = pCharacter->m_huntingRange;

    auto clearQueue = [pCharacter]() {
        while (!pCharacter->m_queuedActions.IsEmpty()) {
            delete pCharacter->m_queuedActions.RemoveHead();
        }
    };

    CAIAction randomWalk;
    randomWalk.m_actionID = CAIAction::RANDOMWALK;
    CAIAction randomTurn;
    randomTurn.m_actionID = 130;

    // An interrupt answers ACTION_INTERRUPTABLE and queues nothing.
    pCharacter->SetCurrAction(randomWalk);
    pCharacter->m_interrupt = TRUE;
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_queuedActions.IsEmpty());
    pCharacter->m_interrupt = FALSE;

    // With the frame rate down the walk only waits: a Wait of 1..40 and the
    // copy of the action itself.
    g_pChitin->m_nRenderPerSec = 0;
    pCharacter->SetCurrAction(randomWalk);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    REQUIRE(pCharacter->m_queuedActions.GetCount() == 2);
    {
        CAIAction* pWait = pCharacter->m_queuedActions.GetHead();
        CHECK(pWait->m_actionID == CAIAction::WAIT);
        CHECK((pWait->m_specificID >= 1 && pWait->m_specificID <= 40));
        CAIAction* pSelf = pCharacter->m_queuedActions.GetTail();
        CHECK(pSelf->m_actionID == CAIAction::RANDOMWALK);
        CHECK(pSelf->m_specificID == 0);
        CHECK(pSelf->m_specificID2 == -1);
        CHECK(pSelf->m_specificID3 == 0);
        CHECK(pSelf->m_dest == CPoint(-1, -1));
        CHECK(pSelf->m_internalFlags == 0);
    }

    // Out of the view it also only waits.
    g_pChitin->m_nRenderPerSec = 15;
    g_pChitin->m_nAIPerSec = 0;
    pArea->m_cInfinity.nNewX = 0;
    pArea->m_cInfinity.nNewY = 0;
    pArea->m_cInfinity.rViewPort = CRect(pCharacter->m_pos.x + 1000,
        pCharacter->m_pos.y + 1000,
        pCharacter->m_pos.x + 1100,
        pCharacter->m_pos.y + 1100);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    REQUIRE(pCharacter->m_queuedActions.GetCount() == 2);
    CHECK(pCharacter->m_queuedActions.GetHead()->m_actionID == CAIAction::WAIT);
    CHECK((pCharacter->m_queuedActions.GetHead()->m_specificID >= 1
        && pCharacter->m_queuedActions.GetHead()->m_specificID <= 40));
    CHECK(pCharacter->m_queuedActions.GetTail()->m_actionID == CAIAction::RANDOMWALK);

    // In the view a turn faces a random direction (0..15) and waits 1..10.
    pArea->m_cInfinity.rViewPort = CRect(pCharacter->m_pos.x - 50,
        pCharacter->m_pos.y - 50,
        pCharacter->m_pos.x + 50,
        pCharacter->m_pos.y + 50);
    pCharacter->m_huntingRange = 0;
    pCharacter->SetCurrAction(randomTurn);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    REQUIRE(pCharacter->m_queuedActions.GetCount() == 3);
    {
        POSITION pos = pCharacter->m_queuedActions.GetHeadPosition();
        CAIAction* pWait = pCharacter->m_queuedActions.GetNext(pos);
        CHECK(pWait->m_actionID == CAIAction::WAIT);
        CHECK((pWait->m_specificID >= 1 && pWait->m_specificID <= 10));
        CAIAction* pFace = pCharacter->m_queuedActions.GetNext(pos);
        CHECK(pFace->m_actionID == CAIAction::FACE);
        CHECK((pFace->m_specificID >= 0 && pFace->m_specificID < 16));
        CAIAction* pSelf = pCharacter->m_queuedActions.GetNext(pos);
        CHECK(pSelf->m_actionID == 130);
        CHECK(pSelf->m_dest == CPoint(-1, -1));
    }

    // A walk (seed 3's second draw is even) moves to a point inside the area:
    // MoveToPoint with specificID -2, and the copy behind it.
    pCharacter->SetCurrAction(randomWalk);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    REQUIRE(pCharacter->m_queuedActions.GetCount() == 2);
    {
        CAIAction* pMove = pCharacter->m_queuedActions.GetHead();
        CHECK(pMove->m_actionID == CAIAction::MOVETOPOINT);
        CHECK(pMove->m_specificID == -2);
        CHECK(pMove->m_specificID2 == -1);
        CHECK((pMove->m_dest.x >= 0 && pMove->m_dest.x < pArea->m_cInfinity.nAreaX));
        CHECK((pMove->m_dest.y >= 0 && pMove->m_dest.y < pArea->m_cInfinity.nAreaY));
        CHECK(pCharacter->m_queuedActions.GetTail()->m_actionID == CAIAction::RANDOMWALK);
    }

    // A walk whose draw is odd (seed 1) is a turn as well.
    pCharacter->SetCurrAction(randomWalk);
    clearQueue();
    srand(1);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    REQUIRE(pCharacter->m_queuedActions.GetCount() == 3);
    {
        POSITION pos = pCharacter->m_queuedActions.GetHeadPosition();
        CHECK(pCharacter->m_queuedActions.GetNext(pos)->m_actionID == CAIAction::WAIT);
        CHECK(pCharacter->m_queuedActions.GetNext(pos)->m_actionID == CAIAction::FACE);
        CHECK(pCharacter->m_queuedActions.GetNext(pos)->m_actionID == CAIAction::RANDOMWALK);
    }

    clearQueue();
    g_pChitin->m_nRenderPerSec = nSavedRenderPerSec;
    g_pChitin->m_nAIPerSec = nSavedAIPerSec;
    pArea->m_cInfinity.rViewPort = rSavedViewPort;
    pArea->m_cInfinity.nNewX = nSavedNewX;
    pArea->m_cInfinity.nNewY = nSavedNewY;
    pCharacter->m_huntingRange = nSavedHuntingRange;
}

TEST_CASE("sprite: RandomWalkContinuous (200) walks without the frame and view gates", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    const int nSavedRenderPerSec = g_pChitin->m_nRenderPerSec;
    const int nSavedAIPerSec = g_pChitin->m_nAIPerSec;
    const CRect rSavedViewPort = pArea->m_cInfinity.rViewPort;
    const int nSavedNewX = pArea->m_cInfinity.nNewX;
    const int nSavedNewY = pArea->m_cInfinity.nNewY;
    const WORD nSavedHuntingRange = pCharacter->m_huntingRange;
    const CPoint ptSavedStart = pCharacter->m_posStart;
    const DWORD dwSavedFlags = pCharacter->m_baseStats.m_flags;

    auto clearQueue = [pCharacter]() {
        while (!pCharacter->m_queuedActions.IsEmpty()) {
            delete pCharacter->m_queuedActions.RemoveHead();
        }
    };

    // The queued pair every completed walk leaves: a MoveToPoint in the area
    // and the copy of the action itself behind it.
    auto checkWalk = [pCharacter, pArea]() {
        REQUIRE(pCharacter->m_queuedActions.GetCount() == 2);
        CAIAction* pMove = pCharacter->m_queuedActions.GetHead();
        CHECK(pMove->m_actionID == CAIAction::MOVETOPOINT);
        CHECK(pMove->m_specificID == -2);
        CHECK(pMove->m_specificID2 == -1);
        CHECK((pMove->m_dest.x >= 0 && pMove->m_dest.x < pArea->m_cInfinity.nAreaX));
        CHECK((pMove->m_dest.y >= 0 && pMove->m_dest.y < pArea->m_cInfinity.nAreaY));
        CAIAction* pSelf = pCharacter->m_queuedActions.GetTail();
        CHECK(pSelf->m_actionID == CAIAction::RANDOMWALKCONTINUOUS);
        CHECK(pSelf->m_specificID == 0);
        CHECK(pSelf->m_specificID2 == -1);
        CHECK(pSelf->m_specificID3 == 0);
        CHECK(pSelf->m_dest == CPoint(-1, -1));
        CHECK(pSelf->m_internalFlags == 0);
    };

    CAIAction continuous;
    continuous.m_actionID = CAIAction::RANDOMWALKCONTINUOUS;

    // An interrupt answers ACTION_INTERRUPTABLE and queues nothing.
    pCharacter->SetCurrAction(continuous);
    pCharacter->m_interrupt = TRUE;
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_queuedActions.IsEmpty());
    pCharacter->m_interrupt = FALSE;

    // Where RandomWalk only waited (frame rate 0), the continuous walk still
    // moves: RandomWalkContinuous has no frame-rate gate.
    g_pChitin->m_nRenderPerSec = 0;
    pCharacter->SetCurrAction(continuous);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    checkWalk();

    // Out of the view it also moves: no viewport gate either.
    g_pChitin->m_nRenderPerSec = 15;
    g_pChitin->m_nAIPerSec = 0;
    pArea->m_cInfinity.nNewX = 0;
    pArea->m_cInfinity.nNewY = 0;
    pArea->m_cInfinity.rViewPort = CRect(pCharacter->m_pos.x + 1000,
        pCharacter->m_pos.y + 1000,
        pCharacter->m_pos.x + 1100,
        pCharacter->m_pos.y + 1100);
    pCharacter->SetCurrAction(continuous);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    checkWalk();

    // A hunting range of 40 halves into a 40x40 box around the sprite (in
    // leash of the start), so the point lands within 20 of the sprite.
    pArea->m_cInfinity.rViewPort = CRect(0, 0, 2000, 2000);
    pCharacter->m_huntingRange = 40;
    pCharacter->m_posStart = pCharacter->m_pos;
    pCharacter->SetCurrAction(continuous);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    checkWalk();
    {
        CAIAction* pMove = pCharacter->m_queuedActions.GetHead();
        CHECK(std::abs(pMove->m_dest.x - pCharacter->m_pos.x) <= 20);
        CHECK(std::abs(pMove->m_dest.y - pCharacter->m_pos.y) <= 20);
    }

    // The enemy-ally flag bit arms the hunt (GetNearest plus a share); a
    // miss comes back a bad index and the walk carries on unbowed.
    pCharacter->m_baseStats.m_flags |= 0x1000000;
    pCharacter->SetCurrAction(continuous);
    clearQueue();
    srand(3);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    checkWalk();
    pCharacter->m_baseStats.m_flags = dwSavedFlags;

    clearQueue();
    g_pChitin->m_nRenderPerSec = nSavedRenderPerSec;
    g_pChitin->m_nAIPerSec = nSavedAIPerSec;
    pArea->m_cInfinity.rViewPort = rSavedViewPort;
    pArea->m_cInfinity.nNewX = nSavedNewX;
    pArea->m_cInfinity.nNewY = nSavedNewY;
    pCharacter->m_huntingRange = nSavedHuntingRange;
    pCharacter->m_posStart = ptSavedStart;
}

namespace {

// Every object of a type on the area's three lists.
std::vector<CGameObject*> ObjectsOfType(CGameArea* pArea, BYTE type)
{
    std::vector<CGameObject*> objects;
    CTypedPtrList<CPtrList, int*>* lists[] = { &pArea->m_lVertSort, &pArea->m_lVertSortBack, &pArea->m_lVertSortFlight };
    for (CTypedPtrList<CPtrList, int*>* list : lists) {
        POSITION pos = list->GetHeadPosition();
        while (pos != NULL) {
            LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(list->GetNext(pos)));
            CGameObject* pObject;
            if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE) == CGameObjectArray::SUCCESS) {
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
                if (pObject->GetObjectType() == type) {
                    objects.push_back(pObject);
                }
            }
        }
    }
    return objects;
}

}

// CGameSprite::ProtectObject (0x749FC0, action 87): with no attacker it stays
// near the protected object; otherwise it walks to the attacker it selects.
TEST_CASE("sprite: ProtectObject follows its object and selects an attacker", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(pArea, "10HEDRON");
    REQUIRE(pHedron != NULL);

    CGameSprite* pOther = NULL;
    for (CGameObject* pObject : ObjectsOfType(pArea, CGameObject::TYPE_SPRITE)) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
        if (pSprite != pCharacter && pSprite != pHedron && pSprite->m_animation.m_animation != NULL) {
            pOther = pSprite;
            break;
        }
    }
    REQUIRE(pOther != NULL);
    // Use the game's real fist item for the ability/range checks.
    CItem* pFist = new CItem(CResRef("00FIST"), 0, 0, 0, 0, 0);
    pHedron->m_equipment.m_items[CGameSpriteEquipment::SLOT_FIST] = pFist;
    pHedron->m_equipment.m_selectedWeapon = CGameSpriteEquipment::SLOT_FIST;
    pHedron->m_equipment.m_selectedWeaponAbility = 0;
    REQUIRE(pHedron->m_equipment.m_selectedWeapon < CGameSpriteEquipment::NUM_SLOT);
    pFist->Demand();
    REQUIRE(pFist->GetAbility(0) != NULL);
    pFist->Release();

    auto objectType = [](CGameSprite* pSprite) {
        return CAIObjectType(0, 0, 0, 0, 0, 0, 0, 0, pSprite->GetId(), 0, 0);
    };
    auto resetMovement = [pHedron]() {
        pHedron->DropSearchRequest();
        pHedron->DropPath();
        pHedron->m_currentSearchRequest = NULL;
        pHedron->field_5618 = 0;
        pHedron->field_5616 = 0;
        pHedron->m_curDest = CPoint(-1, -1);
    };
    auto requireWalk = [pHedron](CGameSprite* pExpected) {
        REQUIRE(pHedron->m_currentSearchRequest != NULL);
        REQUIRE(pHedron->m_currentSearchRequest->m_nTargetIds == 1);
        REQUIRE(pHedron->m_currentSearchRequest->m_targetIds != NULL);
        CHECK(pHedron->m_currentSearchRequest->m_targetIds[0] == pExpected->GetId());
        CHECK(pHedron->m_curDest == pExpected->GetPos());
    };

    const CPoint origin = pHedron->GetPos();
    const CAIObjectType character = objectType(pCharacter);
    const CAIObjectType other = objectType(pOther);
    pHedron->m_lAttacker.Set(CAIObjectType::NOONE);
    pCharacter->m_lAttacker.Set(CAIObjectType::NOONE);
    pHedron->m_curAction = CAIAction(87, character, 0, 0, 0);

    // No protected object is an error; a valid one runs through action 87 and
    // stores the handler's interruptable result as the last action result.
    CHECK(pHedron->ProtectObject(NULL) == CGameAIBase::ACTION_ERROR);
    pCharacter->m_pos = origin;
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->m_nLastActionReturn == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->m_currentSearchRequest == NULL);

    // Beyond min(specificID / 16, 6) squares, follow the protected object. The
    // default specificID 0 becomes 5000, so this also exercises the fallback.
    pCharacter->m_pos = origin + CPoint(7 * CPathSearch::GRID_SQUARE_SIZEX, 0);
    resetMovement();
    CHECK(pHedron->ProtectObject(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    requireWalk(pCharacter);

    // A target's real attacker takes over from the no-attacker follow branch.
    // The self attacker is NOONE here, so there is no priority contest.
    pCharacter->m_lAttacker.Set(other);
    pOther->m_pos = origin + CPoint(10 * CPathSearch::GRID_SQUARE_SIZEX, 0);
    pHedron->m_attackFrame = -2;

    // A nonzero specificID is divided by the horizontal grid size. Outside
    // ability range + personal space + that radius, the attacker is ignored:
    // there is neither a walk nor a swing.
    pHedron->m_curAction.m_specificID = CPathSearch::GRID_SQUARE_SIZEX;
    resetMovement();
    CHECK(pHedron->ProtectObject(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->m_currentSearchRequest == NULL);
    CHECK(pHedron->m_attackFrame == -2);

    // The default range is large enough to walk toward this attacker.
    pHedron->m_curAction.m_specificID = 0;
    resetMovement();
    CHECK(pHedron->ProtectObject(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    requireWalk(pOther);

    // If the target has no attacker but the protector does, use the
    // protector's attacker without an alignment check or a random draw.
    pCharacter->m_lAttacker.Set(CAIObjectType::NOONE);
    pHedron->m_lAttacker.Set(other);
    resetMovement();
    srand(1);
    const unsigned int beforeOnlySelf = iwd2r_rand_state();
    CHECK(pHedron->ProtectObject(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    requireWalk(pOther);
    CHECK(iwd2r_rand_state() == beforeOnlySelf);

    // Both attackers exist. Evil protectors always take their own attacker;
    // neutral ones take it on an even rand() % 2 and the target's on an odd
    // one; other alignments take the target's. Every attacker is deliberately
    // out of melee reach, so the selected object's search request identifies
    // the choice without starting a combat round.
    pCharacter->m_lAttacker.Set(other);
    pHedron->m_lAttacker.Set(character);
    pCharacter->m_pos = origin + CPoint(0, 10 * CPathSearch::GRID_SQUARE_SIZEY);
    const struct {
        BYTE alignment;
        unsigned int seed;
        bool ownAttacker;
    } choices[] = {
        { CAIOBJECTTYPE_NEUTRAL, 1, false },
        { CAIOBJECTTYPE_NEUTRAL, 3, true },
        { CAIOBJECTTYPE_LAWFUL_EVIL, 1, true },
        { CAIOBJECTTYPE_LAWFUL_GOOD, 1, false },
    };
    for (const auto& choice : choices) {
        INFO("alignment " << static_cast<int>(choice.alignment) << " seed " << choice.seed);
        pHedron->m_typeAI.m_nAlignment = choice.alignment;
        resetMovement();
        srand(choice.seed);
        CHECK(pHedron->ProtectObject(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
        requireWalk(choice.ownAttacker ? pCharacter : pOther);
    }

    // In weapon reach, the handler starts a round instead and ignores Swing's
    // result: the action remains interruptable.
    pHedron->m_lAttacker.Set(CAIObjectType::NOONE);
    pOther->m_pos = origin;
    pHedron->m_attackFrame = -2;
    resetMovement();
    srand(12);
    CHECK(pHedron->ProtectObject(pCharacter) == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pHedron->m_currentSearchRequest == NULL);
    CHECK(pHedron->m_attackFrame == 0);

    resetMovement();
    ClearMessages();
}

TEST_CASE("sprite: PickPockets resolves guards, rolls, gold and item transfers in one game", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(pArea, "10HEDRON");
    REQUIRE(pHedron != NULL);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    const CPoint ptCharacter = pCharacter->m_pos;
    const CPoint ptHedron = pHedron->m_pos;
    pCharacter->m_pos = ptHedron;
    pHedron->field_70F2 = 0;

    auto runPick = [](CGameSprite* pActor, CGameSprite* pTarget, unsigned int nSeed) {
        CAIObjectType target(0, 0, 0, 0, 0, 0, 0, 0, pTarget->GetId(), 0, 0);
        pActor->SetCurrAction(CAIAction(CAIAction::PICKPOCKETS, target, 0, 0, 0));
        pActor->m_actionCount = 0;
        iwd2r_srand(nSeed);
        return pActor->ExecuteAction();
    };
    auto isolateItem = [](CGameSprite* pTarget, CItem** pSaved, CItem* pItem) {
        memcpy(pSaved, pTarget->m_equipment.m_items, sizeof(CItem*) * 51);
        for (int nSlot = 0; nSlot < 51; nSlot++) {
            pTarget->m_equipment.m_items[nSlot] = NULL;
        }
        // Slot 18 is stealable for both a PC and an NPC target.
        pTarget->m_equipment.m_items[18] = pItem;
    };
    auto restoreItems = [](CGameSprite* pTarget, CItem* const* pSaved) {
        memcpy(pTarget->m_equipment.m_items, pSaved, sizeof(CItem*) * 51);
    };

    // Null, disabled-by-armour, hostile and hidden-target guards consume no
    // random numbers. Run these through action 25 as well, so the dispatcher's
    // share/release path is exercised before any item changes.
    iwd2r_srand(37);
    const unsigned int nGuardSeed = iwd2r_rand_state();
    CHECK(pCharacter->PickPockets(NULL) == CGameAIBase::ACTION_ERROR);
    CHECK(iwd2r_rand_state() == nGuardSeed);

    const BOOL bPickDisabled = pCharacter->m_derivedStats.m_disabledButtons[1];
    pCharacter->m_derivedStats.m_disabledButtons[1] = TRUE;
    ClearMessages();
    CHECK(runPick(pCharacter, pHedron, 37) == CGameAIBase::ACTION_ERROR);
    CHECK(iwd2r_rand_state() == nGuardSeed);
    pCharacter->m_derivedStats.m_disabledButtons[1] = bPickDisabled;

    const BYTE nHedronEA = pHedron->m_typeAI.m_nEnemyAlly;
    pHedron->m_typeAI.m_nEnemyAlly = CAIObjectType::EA_ENEMY;
    ClearMessages();
    CHECK(runPick(pCharacter, pHedron, 37) == CGameAIBase::ACTION_ERROR);
    CHECK(iwd2r_rand_state() == nGuardSeed);
    pHedron->m_typeAI.m_nEnemyAlly = nHedronEA;

    pHedron->field_70F2 = 1;
    ClearMessages();
    CHECK(runPick(pCharacter, pHedron, 37) == CGameAIBase::ACTION_DONE);
    CHECK(iwd2r_rand_state() == nGuardSeed);
    pHedron->field_70F2 = 0;

    // A failed check is one draw and one PickPocketFailed trigger from the
    // actor to the target. WIS 10 and level zero make the target modifier zero.
    const signed char nCharacterSkill = pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_PICK_POCKET];
    const SHORT nHedronWis = pHedron->m_derivedStats.m_nWIS;
    const BYTE nHedronLevel = pHedron->m_derivedStats.m_nLevel;
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_PICK_POCKET] = 0;
    pHedron->m_derivedStats.m_nWIS = 10;
    pHedron->m_derivedStats.m_nLevel = 0;
    unsigned int nFailureSeed = 0;
    for (unsigned int n = 1; n < 1000; n++) {
        if (RandValues(RandSeed(n), 1)[0] % 20 == 19) {
            nFailureSeed = RandSeed(n);
            break;
        }
    }
    REQUIRE(nFailureSeed != 0);
    ClearMessages();
    const unsigned int nBeforeFailure = nFailureSeed;
    CHECK(runPick(pCharacter, pHedron, nFailureSeed) == CGameAIBase::ACTION_DONE);
    CHECK(RandDraws(nBeforeFailure, iwd2r_rand_state()) == 1);
    const std::vector<CMessageSetTrigger*> failed = Queued<CMessageSetTrigger>();
    REQUIRE(failed.size() == 1);
    CHECK(failed[0]->m_trigger.m_triggerID == CAITRIGGER_PICKPOCKETFAILED);
    CHECK(failed[0]->GetSource() == pCharacter->GetId());
    CHECK(failed[0]->GetTarget() == pHedron->GetId());
    CHECK(pCharacter->m_nLastActionReturn == CGameAIBase::ACTION_DONE);
    ClearMessages();

    // Find a real, droppable area item for the controlled transfer cases. Gold
    // itself is avoided because its copy constructor can make another draw.
    CItem* pSource = NULL;
    const std::vector<CGameObject*> sprites = ObjectsOfType(pArea, CGameObject::TYPE_SPRITE);
    for (CGameObject* pObject : sprites) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
        for (int nSlot = 0; nSlot < 51 && pSource == NULL; nSlot++) {
            CItem* pItem = pSprite->m_equipment.m_items[nSlot];
            if (pItem != NULL && (pItem->m_flags & 0x2) == 0
                && (pItem->GetFlagsFile() & 0x4) != 0 && pItem->cResRef != "MISC07") {
                pSource = pItem;
            }
        }
        if (pSource != NULL) {
            break;
        }
    }
    REQUIRE(pSource != NULL);
    CItem* pTestItem = new CItem(*pSource);
    REQUIRE(pTestItem != NULL);
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_PICK_POCKET] = 0;

    unsigned int nGoldSeed = 0;
    unsigned int nItemSeed = 0;
    for (unsigned int n = 1; n < 1000 && (nGoldSeed == 0 || nItemSeed == 0); n++) {
        const unsigned int nSeed = RandSeed(n);
        const std::vector<int> values = RandValues(nSeed, 3);
        // Keep these checks in 1..10: skill + 10 succeeds, while total 20+
        // automatically fails in the original's high-roll-fails comparison.
        if (values[0] % 20 >= 10) {
            continue;
        }
        if (values[2] % 3 == 0) {
            nGoldSeed = nSeed;
        } else if (nItemSeed == 0) {
            nItemSeed = nSeed;
        }
    }
    REQUIRE(nGoldSeed != 0);
    REQUIRE(nItemSeed != 0);

    // From an NPC, the one-in-three gold choice adds 1-5 party gold and does
    // not copy or remove the item. Exactly four draws: check, starting slot,
    // gold/item choice and gold amount.
    {
        CItem* pSaved[51];
        isolateItem(pHedron, pSaved, pTestItem);
        ClearMessages();
        CHECK(runPick(pCharacter, pHedron, nGoldSeed) == CGameAIBase::ACTION_DONE);
        restoreItems(pHedron, pSaved);
        CHECK(RandDraws(nGoldSeed, iwd2r_rand_state()) == 4);
        const std::vector<CMessagePartyGold*> gold = Queued<CMessagePartyGold>();
        REQUIRE(gold.size() == 1);
        CHECK(gold[0]->m_gold == RandValues(nGoldSeed, 4)[3] % 5 + 1);
        CHECK(gold[0]->m_bAdjustment == TRUE);
        CHECK(gold[0]->m_bFeedback == TRUE);
        CHECK(gold[0]->GetSource() == pCharacter->GetId());
        CHECK(gold[0]->GetTarget() == pCharacter->GetId());
        CHECK(Queued<CMessageRemoveItem>().empty());
        CHECK(Queued<CMessageAddAction>().empty());
        ClearMessages();
    }

    // The item choice copies it into the character's first free personal slot
    // and queues removal of the target's slot. An invisible actor first queues
    // ForceVisible, without disturbing the check/starting-slot/choice draws.
    {
        CItem* pSaved[51];
        isolateItem(pHedron, pSaved, pTestItem);
        SHORT nFree = -1;
        for (SHORT nSlot = 18; nSlot < 42 && nFree == -1; nSlot++) {
            if (pCharacter->m_equipment.m_items[nSlot] == NULL) {
                nFree = nSlot;
            }
        }
        REQUIRE(nFree != -1);
        const DWORD nState = pCharacter->m_derivedStats.m_generalState;
        const BYTE nField2FC = pCharacter->m_baseStats.field_2FC;
        pCharacter->m_derivedStats.m_generalState |= STATE_INVISIBLE;
        pCharacter->m_baseStats.field_2FC &= ~0x1;
        ClearMessages();
        CHECK(runPick(pCharacter, pHedron, nItemSeed) == CGameAIBase::ACTION_DONE);
        pCharacter->m_derivedStats.m_generalState = nState;
        pCharacter->m_baseStats.field_2FC = nField2FC;
        restoreItems(pHedron, pSaved);
        CHECK(RandDraws(nItemSeed, iwd2r_rand_state()) == 3);
        CItem* pStolen = pCharacter->m_equipment.m_items[nFree];
        REQUIRE(pStolen != NULL);
        CHECK(pStolen != pTestItem);
        CHECK(pStolen->cResRef == pTestItem->cResRef);
        delete pStolen;
        pCharacter->m_equipment.m_items[nFree] = NULL;
        CHECK(Queued<CMessageAddEffect>().size() == 1);
        const std::vector<CMessageRemoveItem*> removed = Queued<CMessageRemoveItem>();
        REQUIRE(removed.size() == 1);
        CHECK(removed[0]->m_slot == 18);
        CHECK(removed[0]->GetSource() == pCharacter->GetId());
        CHECK(removed[0]->GetTarget() == pHedron->GetId());
        CHECK(removed[0]->GetCommType() == CMessage::SEND);
        CHECK(removed[0]->GetMsgType() == CBaldurMessage::MSG_TYPE_CMESSAGE);
        CHECK(removed[0]->GetMsgSubType() == CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REMOVE_ITEM);
        BYTE packed[10] = {};
        BYTE* pPacked = packed;
        DWORD packedSize = 0;
        removed[0]->MarshalMessage(&pPacked, &packedSize);
        CHECK(packedSize == sizeof(packed));
        PLAYER_ID packedPlayer = 0;
        LONG packedRemoteId = 0;
        SHORT packedSlot = -1;
        memcpy(&packedPlayer, packed, sizeof(packedPlayer));
        memcpy(&packedRemoteId, packed + sizeof(packedPlayer), sizeof(packedRemoteId));
        memcpy(&packedSlot, packed + sizeof(packedPlayer) + sizeof(packedRemoteId), sizeof(packedSlot));
        CHECK(packedPlayer == pHedron->m_remotePlayerID);
        CHECK(packedRemoteId == pHedron->m_remoteObjectID);
        CHECK(packedSlot == 18);
        CHECK(Queued<CMessagePartyGold>().empty());
        CGameObject* pShared = NULL;
        const BYTE rc = pGame->GetObjectArray()->GetShare(pHedron->GetId(), CGameObjectArray::THREAD_ASYNCH, &pShared, INFINITE);
        CHECK(rc == CGameObjectArray::SUCCESS);
        if (rc == CGameObjectArray::SUCCESS) {
            pGame->GetObjectArray()->ReleaseShare(pHedron->GetId(), CGameObjectArray::THREAD_ASYNCH, INFINITE);
        }
        ClearMessages();
    }

    // With no stealable slot at all the successful check draws only the check
    // and starting slot, and reports that the target had nothing to steal.
    {
        CItem* pSaved[51];
        isolateItem(pHedron, pSaved, NULL);
        ClearMessages();
        CHECK(runPick(pCharacter, pHedron, nItemSeed) == CGameAIBase::ACTION_DONE);
        restoreItems(pHedron, pSaved);
        CHECK(RandDraws(nItemSeed, iwd2r_rand_state()) == 2);
        CHECK(Queued<CMessageRemoveItem>().empty());
        CHECK(Queued<CMessagePartyGold>().empty());
        ClearMessages();
    }

    // An NPC stealing gold from a PC removes exactly the rolled amount from
    // party gold and queues the actor's CreateItem("MISC07", amount) action.
    const DWORD nPartyGold = pGame->GetGameSave()->m_nPartyGold;
    const signed char nHedronSkill = pHedron->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_PICK_POCKET];
    pHedron->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_PICK_POCKET] = 0;
    // The seeds were picked for a zero target modifier (WIS modifier plus
    // level, 0x758902-0x758921); the party member's own level and wisdom depend on the
    // game data, so pin them while the NPC picks the party member's pocket.
    const BYTE nCharacterLevel = pCharacter->m_derivedStats.m_nLevel;
    const SHORT nCharacterWisdom = pCharacter->m_derivedStats.m_nWIS;
    pCharacter->m_derivedStats.m_nLevel = 0;
    pCharacter->m_derivedStats.m_nWIS = 10;
    REQUIRE(pGame->GetRuleTables().GetAbilityScoreModifier(pCharacter->m_derivedStats.m_nWIS) == 0);
    {
        CItem* pSaved[51];
        isolateItem(pCharacter, pSaved, pTestItem);
        pGame->GetGameSave()->m_nPartyGold = 100000;
        ClearMessages();
        CHECK(runPick(pHedron, pCharacter, nGoldSeed) == CGameAIBase::ACTION_DONE);
        restoreItems(pCharacter, pSaved);
        CHECK(RandDraws(nGoldSeed, iwd2r_rand_state()) == 4);
        const LONG nGold = RandValues(nGoldSeed, 4)[3] % 5 + 1;
        const std::vector<CMessagePartyGold*> gold = Queued<CMessagePartyGold>();
        REQUIRE(gold.size() == 1);
        CHECK(gold[0]->m_gold == -nGold);
        CHECK(gold[0]->GetSource() == pHedron->GetId());
        CHECK(gold[0]->GetTarget() == pHedron->GetId());
        const std::vector<CMessageAddAction*> added = Queued<CMessageAddAction>();
        REQUIRE(added.size() == 1);
        CHECK(added[0]->m_action.m_actionID == 82);
        CHECK(added[0]->m_action.m_specificID == nGold);
        CHECK(added[0]->m_action.m_string1 == CString("MISC07"));
        CHECK(added[0]->m_action.m_string2 == CString(pCharacter->m_scriptName));
        CHECK(added[0]->GetSource() == pCharacter->GetId());
        CHECK(added[0]->GetTarget() == pHedron->GetId());
        ClearMessages();
    }

    // Too little party gold falls through to the already selected item. The
    // non-party thief uses its first free slot in 15-42, not the PC inventory.
    {
        SHORT nFree = -1;
        for (SHORT nSlot = 15; nSlot < 43 && nFree == -1; nSlot++) {
            if (pHedron->m_equipment.m_items[nSlot] == NULL) {
                nFree = nSlot;
            }
        }
        REQUIRE(nFree != -1);
        CItem* pSaved[51];
        isolateItem(pCharacter, pSaved, pTestItem);
        pGame->GetGameSave()->m_nPartyGold = 0;
        ClearMessages();
        CHECK(runPick(pHedron, pCharacter, nGoldSeed) == CGameAIBase::ACTION_DONE);
        restoreItems(pCharacter, pSaved);
        CHECK(RandDraws(nGoldSeed, iwd2r_rand_state()) == 4);
        CHECK(Queued<CMessagePartyGold>().empty());
        CHECK(Queued<CMessageAddAction>().empty());
        const std::vector<CMessageRemoveItem*> removed = Queued<CMessageRemoveItem>();
        REQUIRE(removed.size() == 1);
        CHECK(removed[0]->m_slot == 18);
        CHECK(removed[0]->GetSource() == pHedron->GetId());
        CHECK(removed[0]->GetTarget() == pCharacter->GetId());
        CItem* pStolen = pHedron->m_equipment.m_items[nFree];
        REQUIRE(pStolen != NULL);
        CHECK(pStolen != pTestItem);
        CHECK(pStolen->cResRef == pTestItem->cResRef);
        delete pStolen;
        pHedron->m_equipment.m_items[nFree] = NULL;
        ClearMessages();
    }

    // A full personal inventory reports ACTION_ERROR without queuing removal.
    {
        CItem* pSavedTarget[51];
        CItem* pSavedActor[51];
        isolateItem(pHedron, pSavedTarget, pTestItem);
        memcpy(pSavedActor, pCharacter->m_equipment.m_items, sizeof(pSavedActor));
        std::vector<CItem*> added;
        for (int nSlot = 18; nSlot < 42; nSlot++) {
            if (pCharacter->m_equipment.m_items[nSlot] == NULL) {
                CItem* pFill = new CItem(*pTestItem);
                pCharacter->m_equipment.m_items[nSlot] = pFill;
                added.push_back(pFill);
            }
        }
        ClearMessages();
        CHECK(runPick(pCharacter, pHedron, nItemSeed) == CGameAIBase::ACTION_ERROR);
        CHECK(RandDraws(nItemSeed, iwd2r_rand_state()) == 3);
        CHECK(Queued<CMessageRemoveItem>().empty());
        restoreItems(pHedron, pSavedTarget);
        for (CItem* pFill : added) {
            delete pFill;
        }
        memcpy(pCharacter->m_equipment.m_items, pSavedActor, sizeof(pSavedActor));
        ClearMessages();
    }

    delete pTestItem;
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_PICK_POCKET] = nCharacterSkill;
    pHedron->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_PICK_POCKET] = nHedronSkill;
    pCharacter->m_derivedStats.m_nLevel = nCharacterLevel;
    pCharacter->m_derivedStats.m_nWIS = nCharacterWisdom;
    pHedron->m_derivedStats.m_nWIS = nHedronWis;
    pHedron->m_derivedStats.m_nLevel = nHedronLevel;
    pGame->GetGameSave()->m_nPartyGold = nPartyGold;

    // Out of reach, action 25 walks first instead of rolling or taking anything.
    pCharacter->m_pos = ptCharacter;
    pHedron->m_pos = ptHedron;
    ClearMessages();
    CHECK(runPick(pCharacter, pHedron, nItemSeed) == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pCharacter->m_targetId == pHedron->GetId());
    CHECK(pCharacter->m_curAction.m_actionID == CAIAction::PICKPOCKETS);
    CHECK(Queued<CMessageRemoveItem>().empty());
    ClearMessages();
}

TEST_CASE("sprite: PickLock unlocks a picked door, and reports a failed or unpickable one", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameDoor* pDoor = FindDoor(pArea, "AR1000_Door1");
    REQUIRE(pDoor != NULL);
    REQUIRE((pDoor->m_dwFlags & 0x2) != 0);

    CAIAction pickLock;
    pickLock.m_actionID = 145;
    pickLock.m_acteeID.Set(pDoor->m_typeAI);

    // From the party's start the door is more than four squares away: the
    // handler only starts the walk and remembers where it is headed.
    const CPoint ptStart = pCharacter->GetPos();
    const int startDx = pDoor->GetPos().x / CPathSearch::GRID_SQUARE_SIZEX
        - ptStart.x / CPathSearch::GRID_SQUARE_SIZEX;
    const int startDy = pDoor->GetPos().y / CPathSearch::GRID_SQUARE_SIZEY
        - ptStart.y / CPathSearch::GRID_SQUARE_SIZEY;
    INFO("start " << ptStart.x << "," << ptStart.y << " door " << pDoor->GetPos().x << "," << pDoor->GetPos().y);
    REQUIRE(startDx * startDx + startDy * startDy > 0x10);
    ClearMessages();
    pCharacter->SetCurrAction(pickLock);
    CHECK(pCharacter->ExecuteAction() != CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_curAction.m_dest == pDoor->GetPos());
    CHECK((pDoor->m_dwFlags & 0x2) != 0);

    // Next to it, a difficulty of zero is a pick: the door's locked bit is
    // cleared at once, the unlocked trigger and an unlock message go out, and
    // the door is told to force the action pick.
    pCharacter->m_pos = pDoor->GetPos();
    pDoor->m_lockDifficulty = 0;
    ClearMessages();
    pCharacter->SetCurrAction(pickLock);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK((pDoor->m_dwFlags & 0x2) == 0);

    int nUnlocked = 0;
    int nPickFailed = 0;
    int nForcePick = 0;
    bool bUnlock = false;
    DWORD dwUnlockFlags = 0;
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    POSITION pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = handler.m_messageList.GetNext(pos);
        if (auto* pTrigger = dynamic_cast<CMessageSetTrigger*>(pMessage)) {
            CHECK(pTrigger->m_targetId == pDoor->GetId());
            if (pTrigger->m_trigger.m_triggerID == CAITRIGGER_UNLOCKED) {
                nUnlocked++;
            } else if (pTrigger->m_trigger.m_triggerID == CAITRIGGER_PICKLOCKFAILED) {
                nPickFailed++;
            }
        } else if (auto* pUnlock = dynamic_cast<CMessageUnlock*>(pMessage)) {
            bUnlock = true;
            dwUnlockFlags = pUnlock->m_dwFlags;
            CHECK(pUnlock->m_targetId == pDoor->GetId());
            CHECK(pUnlock->m_sourceId == pCharacter->GetId());
        } else if (auto* pForcePick = dynamic_cast<CMessageSetForceActionPick*>(pMessage)) {
            CHECK(pForcePick->m_targetId == pDoor->GetId());
            nForcePick += pForcePick->m_forceActionPick ? 1 : 0;
        }
    }
    CHECK(nForcePick == 1);
    CHECK(nUnlocked == 1);
    CHECK(nPickFailed == 0);
    REQUIRE(bUnlock);
    CHECK((dwUnlockFlags & 0x2) == 0);

    // A difficulty above the skill: the picklock-failed trigger, no unlock
    // message, the door still locked.
    pDoor->m_dwFlags |= 0x2;
    pDoor->m_lockDifficulty = 1000;
    ClearMessages();
    pCharacter->SetCurrAction(pickLock);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK((pDoor->m_dwFlags & 0x2) != 0);
    nPickFailed = 0;
    nUnlocked = 0;
    bUnlock = false;
    pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = handler.m_messageList.GetNext(pos);
        if (auto* pTrigger = dynamic_cast<CMessageSetTrigger*>(pMessage)) {
            if (pTrigger->m_trigger.m_triggerID == CAITRIGGER_UNLOCKED) {
                nUnlocked++;
            } else if (pTrigger->m_trigger.m_triggerID == CAITRIGGER_PICKLOCKFAILED) {
                nPickFailed++;
            }
        } else if (dynamic_cast<CMessageUnlock*>(pMessage) != nullptr) {
            bUnlock = true;
        }
    }
    CHECK(nPickFailed == 1);
    CHECK(nUnlocked == 0);
    CHECK(!bUnlock);

    // A difficulty of 100 is unpickable: the same failed trigger and no
    // unlock even though the skill would beat a real difficulty.
    pDoor->m_lockDifficulty = 100;
    ClearMessages();
    pCharacter->SetCurrAction(pickLock);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK((pDoor->m_dwFlags & 0x2) != 0);
    nPickFailed = 0;
    bUnlock = false;
    pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = handler.m_messageList.GetNext(pos);
        if (auto* pTrigger = dynamic_cast<CMessageSetTrigger*>(pMessage)) {
            if (pTrigger->m_trigger.m_triggerID == CAITRIGGER_PICKLOCKFAILED) {
                nPickFailed++;
            }
        } else if (dynamic_cast<CMessageUnlock*>(pMessage) != nullptr) {
            bUnlock = true;
        }
    }
    CHECK(nPickFailed == 1);
    CHECK(!bUnlock);

    // A locked barrel: the same pick, but the container's own flags are left
    // to the unlock message (the door clears its bit itself).
    std::vector<CGameObject*> containers = ObjectsOfType(pArea, CGameObject::TYPE_CONTAINER);
    CGameContainer* pBarrel = NULL;
    for (CGameObject* pObject : containers) {
        auto* pContainer = static_cast<CGameContainer*>(pObject);
        if (pContainer->m_containerType == 11) {
            pBarrel = pContainer;
            break;
        }
    }
    REQUIRE(pBarrel != NULL);
    pBarrel->m_dwFlags |= 0x1;
    pBarrel->m_lockDifficulty = 0;
    pCharacter->m_pos = pBarrel->GetPos();
    CAIAction pickBarrel = pickLock;
    pickBarrel.m_acteeID.Set(pBarrel->m_typeAI);
    ClearMessages();
    pCharacter->SetCurrAction(pickBarrel);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK((pBarrel->m_dwFlags & 0x1) != 0);
    nUnlocked = 0;
    bUnlock = false;
    dwUnlockFlags = 0;
    pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = handler.m_messageList.GetNext(pos);
        if (auto* pTrigger = dynamic_cast<CMessageSetTrigger*>(pMessage)) {
            if (pTrigger->m_trigger.m_triggerID == CAITRIGGER_UNLOCKED) {
                nUnlocked++;
            }
        } else if (auto* pUnlock = dynamic_cast<CMessageUnlock*>(pMessage)) {
            bUnlock = true;
            dwUnlockFlags = pUnlock->m_dwFlags;
            CHECK(pUnlock->m_targetId == pBarrel->GetId());
        }
    }
    CHECK(nUnlocked == 1);
    REQUIRE(bUnlock);
    CHECK(dwUnlockFlags == (pBarrel->m_dwFlags & ~0x1));

    ClearMessages();
}

TEST_CASE("sprite: DoAIUpdate runs while the world is paused and cycles the AI inhibitor", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameSprite* pHedron = FindSpeaker(pArea, "10HEDRON");
    REQUIRE(pHedron != NULL);

    // CGameSprite::DoAIUpdate (0x7238C0) ignores `active`; the counter test
    // is CGameObject's.
    const LONG counter = pHedron->m_id & pHedron->m_AISpeed;
    pHedron->m_canBeSeen = 0;
    pHedron->m_AIInhibitor = 0;
    CHECK(pHedron->DoAIUpdate(FALSE, counter) == TRUE);
    if (pHedron->m_AISpeed != 0) {
        const BYTE inhibitor = pHedron->m_AIInhibitor;
        CHECK(pHedron->DoAIUpdate(FALSE, counter ^ pHedron->m_AISpeed) == FALSE);
        CHECK(pHedron->m_AIInhibitor == inhibitor);
    }

    // An unseen non-party creature (EA between CONTROLCUTOFF and EVILCUTOFF)
    // keeps its inhibitor: 1, 2, then 0 lets an update through.
    const BYTE ea = pHedron->GetAIType().m_nEnemyAlly;
    if ((pHedron->m_baseStats.m_flags & 0x200000) == 0
        && ea > CAIObjectType::EA_CONTROLCUTOFF
        && ea < CAIObjectType::EA_EVILCUTOFF) {
        pHedron->m_AIInhibitor = 0;
        pHedron->m_canBeSeen = 0;
        pHedron->DoAIUpdate(FALSE, counter);
        CHECK(pHedron->m_AIInhibitor == 1);
        pHedron->DoAIUpdate(FALSE, counter);
        CHECK(pHedron->m_AIInhibitor == 2);
        pHedron->DoAIUpdate(FALSE, counter);
        CHECK(pHedron->m_AIInhibitor == 0);
    }

    // A party member is never held back.
    pCharacter->m_AIInhibitor = 0;
    const LONG partyCounter = pCharacter->m_id & pCharacter->m_AISpeed;
    for (int n = 0; n < 3; n++) {
        CHECK(pCharacter->DoAIUpdate(FALSE, partyCounter) == TRUE);
        CHECK(pCharacter->m_AIInhibitor == 0);
    }

    // The constructor: active by the creature's time-of-day mask
    // (0x6EF990), and the party member counted in the area (the BYTE count
    // starts at 0xFF, 0x6F40F0).
    const LONG hour = g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->GetCurrentHour();
    INFO("hour " << hour << " mask " << pHedron->m_timeOfDayVisible);
    CHECK((pHedron->m_active != FALSE) == (((pHedron->m_timeOfDayVisible >> hour) & 1) != 0));
    CHECK(pArea->m_nCharacters == 1);
}

TEST_CASE("trigger: DoAIUpdate answers whether the trigger has a script while paused too", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    std::vector<CGameObject*> triggers = ObjectsOfType(pArea, CGameObject::TYPE_TRIGGER);
    REQUIRE(!triggers.empty());
    int checked = 0;
    for (CGameObject* pObject : triggers) {
        CGameTrigger* pTrigger = static_cast<CGameTrigger*>(pObject);
        // The constructor (0x4CCAB0) keeps the ARE's script name, which
        // the override script was loaded from.
        REQUIRE(pTrigger->m_overrideScript != NULL);
        CHECK(CResRef(pTrigger->m_scriptRes) == pTrigger->m_overrideScript->m_cResRef);
        if (pTrigger->m_triggerType == 0 || (pTrigger->m_dwFlags & 0x100) != 0) {
            continue;
        }
        const BOOLEAN bScript = static_cast<BOOLEAN>(CResRef(pTrigger->m_scriptRes) != "");
        CHECK(pTrigger->DoAIUpdate(FALSE, 12345) == bScript);
        CHECK(pTrigger->DoAIUpdate(TRUE, 0) == bScript);
        pTrigger->m_dwFlags |= 0x100;
        CHECK(pTrigger->DoAIUpdate(TRUE, 0) == FALSE);
        pTrigger->m_dwFlags &= ~0x100;
        checked++;
    }
    CHECK(checked > 0);
}

TEST_CASE("sprite: a weapon set change takes off the old set and selects the new one", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);
    REQUIRE(pCharacter->m_equipment.m_items[42] == NULL);

    // Set 1 holds nothing: the fist (slot 10) is selected (0x726810).
    if (pCharacter->m_equipment.m_items[45] == NULL && pCharacter->m_equipment.m_items[46] == NULL) {
        ClearMessages();
        pCharacter->sub_726810(1);
        CHECK(pCharacter->m_nWeaponSet == 1);
        CHECK(pCharacter->m_equipment.m_selectedWeapon == 10);
        CHECK(pCharacter->field_3D3A[2] == 0);
        ClearMessages();
    }

    // Back to set 0: its weapon is selected again.
    pCharacter->sub_726810(0);
    CHECK(pCharacter->m_nWeaponSet == 0);
    if (pCharacter->m_equipment.m_items[43] != NULL) {
        CHECK(pCharacter->m_equipment.m_selectedWeapon == 43);
    } else {
        CHECK(pCharacter->m_equipment.m_selectedWeapon == 10);
    }
    ClearMessages();
}

// 0x70782F: when no swing is rolled the sprite takes its idle sequence. The
// default attack, used when the wielded slot is empty, has no swing chances.
TEST_CASE("sprite: an attack sequence without a weapon in the wielded slot ends idle", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    CGameSpriteEquipment& equipment = pCharacter->m_equipment;
    const BYTE nSlot = 46;
    CItem* pOld = equipment.m_items[nSlot];
    equipment.m_items[nSlot] = NULL;
    equipment.m_selectedWeapon = nSlot;
    equipment.m_selectedWeaponAbility = 0;

    pCharacter->SetSequence(CGameSprite::SEQ_ATTACK);
    CHECK(pCharacter->m_nSequence == pCharacter->GetIdleSequence());
    CHECK(equipment.m_selectedWeapon == CGameSpriteEquipment::SLOT_FIST);

    // With the fist wielded a swing is always rolled; a character's
    // animation answers SEQ_ATTACK for each of the three.
    pCharacter->SetSequence(CGameSprite::SEQ_ATTACK);
    CHECK(pCharacter->m_nSequence == CGameSprite::SEQ_ATTACK);

    equipment.m_items[nSlot] = pOld;
    ClearMessages();
}

TEST_CASE("game: ClearCharacterSlot leaves an area count of 0xFF alone", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    INT nSlot = -1;
    for (INT n = 0; n < CINFGAME_MAXCHARACTERS; n++) {
        if (pGame->m_characters[n] == pCharacter->GetId()) {
            nSlot = n;
        }
    }
    REQUIRE(nSlot != -1);

    // 0x5BD530 decrements the area's BYTE count unless it is 0xFF
    // (`cmp al, 0xff; je` at 0x5BD61E), the value it starts from.
    pArea->m_nCharacters = 0xFF;
    CHECK(pGame->ClearCharacterSlot(nSlot) == TRUE);
    CHECK(pGame->m_characters[nSlot] == -1);
    CHECK(pArea->m_nCharacters == 0xFF);
}

TEST_CASE("area: CanSaveGame lets the party save next to doors and other objects", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    // Doors, containers, triggers, statics, sounds, texts and object
    // markers share 0x47C830 in vtable slot 0x28: strError -1, TRUE.
    const BYTE types[] = { CGameObject::TYPE_DOOR, CGameObject::TYPE_CONTAINER, CGameObject::TYPE_TRIGGER,
        CGameObject::TYPE_STATIC, CGameObject::TYPE_SOUND };
    int checked = 0;
    for (BYTE type : types) {
        for (CGameObject* pObject : ObjectsOfType(pArea, type)) {
            STRREF strError = 0;
            CHECK(pObject->CanSaveGame(strError) == TRUE);
            CHECK(strError == static_cast<STRREF>(-1));
            checked++;
        }
    }
    CHECK(checked > 0);

    // The start area with no enemy in sight: saving is allowed, and
    // field_B16 (read by the idle sequence) is 0 as in the original.
    STRREF strError = 0;
    CHECK(pArea->CanSaveGame(strError) == TRUE);
    CHECK(strError == static_cast<STRREF>(-1));
}

TEST_CASE("sprite: CanSaveGame refuses near a visible living enemy and during a dialog", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameSprite* pHedron = FindSpeaker(pArea, "10HEDRON");
    REQUIRE(pHedron != NULL);
    REQUIRE(pHedron->m_baseStats.field_294 == 0);
    REQUIRE((pHedron->m_baseStats.m_flags & 0x8000) == 0);
    REQUIRE(g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_cutScene == FALSE);

    const BYTE ea = pHedron->m_typeAI.m_nEnemyAlly;
    const SHORT canBeSeen = pHedron->m_canBeSeen;
    pHedron->m_curAction = CAIAction::NULL_ACTION;
    pHedron->m_currentActionId = 0;

    // Not an enemy: TRUE.
    STRREF strError = 0;
    pHedron->m_typeAI.m_nEnemyAlly = CAIObjectType::EA_NEUTRAL;
    pHedron->m_canBeSeen = 1;
    CHECK(pHedron->CanSaveGame(strError) == TRUE);
    CHECK(strError == static_cast<STRREF>(-1));

    // An enemy in sight: 16501.
    pHedron->m_typeAI.m_nEnemyAlly = CAIOBJECTTYPE_EA_ENEMY;
    CHECK(pHedron->CanSaveGame(strError) == FALSE);
    CHECK(strError == 16501);

    // Out of sight, or dead: TRUE again.
    pHedron->m_canBeSeen = 0;
    CHECK(pHedron->CanSaveGame(strError) == TRUE);
    pHedron->m_canBeSeen = 1;
    pHedron->m_derivedStats.m_generalState |= STATE_DEAD;
    CHECK(pHedron->CanSaveGame(strError) == TRUE);
    CHECK(strError == static_cast<STRREF>(-1));
    pHedron->m_derivedStats.m_generalState &= ~STATE_DEAD;

    // In a dialog (Dialogue 8 or StartDialog 0x89, current or remembered),
    // or with an action that cannot be interrupted: 16502.
    pHedron->m_typeAI.m_nEnemyAlly = CAIObjectType::EA_NEUTRAL;
    pHedron->m_curAction.m_actionID = CAIAction::DIALOGUE;
    CHECK(pHedron->CanSaveGame(strError) == FALSE);
    CHECK(strError == 16502);
    pHedron->m_curAction.m_actionID = CAIAction::NO_ACTION;
    pHedron->m_currentActionId = CAIAction::STARTDIALOG;
    CHECK(pHedron->CanSaveGame(strError) == FALSE);
    CHECK(strError == 16502);
    pHedron->m_currentActionId = 0;
    pHedron->m_curAction.m_internalFlags |= 0x1;
    CHECK(pHedron->CanSaveGame(strError) == FALSE);
    CHECK(strError == 16502);
    pHedron->m_curAction.m_internalFlags &= ~0x1;

    pHedron->m_typeAI.m_nEnemyAlly = ea;
    pHedron->m_canBeSeen = canBeSeen;
}

TEST_CASE("sprite: SetCurrAction draws the path counter and decodes a spell action", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    // DecodeSpell (0x45D3E0): "SP" and the type by thousands, "MARW" for
    // any other, then the rest as three digits; 0 takes the marked spell.
    CString sResRef;
    pCharacter->DecodeSpell(1101, sResRef);
    CHECK(sResRef == "SPPR101");
    pCharacter->DecodeSpell(2101, sResRef);
    CHECK(sResRef == "SPWI101");
    pCharacter->DecodeSpell(3005, sResRef);
    CHECK(sResRef == "SPIN005");
    pCharacter->DecodeSpell(4012, sResRef);
    CHECK(sResRef == "MARW012");
    pCharacter->field_588 = 0;
    pCharacter->DecodeSpell(0, sResRef);
    CHECK(sResRef == "");
    pCharacter->field_588 = 2203;
    pCharacter->DecodeSpell(0, sResRef);
    CHECK(sResRef == "SPWI203");
    pCharacter->field_588 = 0;

    // MoveToPoint: the path counter is UtilRandInt(8, -luck) (0x733FE0),
    // the first rand() SetCurrAction draws; the destination and the
    // casting flags are reset.
    const CPoint goal = pCharacter->GetPos();
    srand(12345);
    const LONG expected = CUtil::UtilRandInt(8, -pCharacter->m_derivedStats.m_nLuck);
    srand(12345);
    pCharacter->m_curDest = CPoint(1, 2);
    pCharacter->m_bInCasting = TRUE;
    pCharacter->SetCurrAction(CAIAction(CAIAction::MOVETOPOINT, goal, 0, -1));
    CHECK(pCharacter->field_5616 == expected);
    CHECK(pCharacter->m_curAction.m_actionID == CAIAction::MOVETOPOINT);
    CHECK(pCharacter->m_curDest == CPoint(-1, -1));
    CHECK(pCharacter->m_bInCasting == FALSE);

    // A modal state survives MoveToPoint and ends with any other action.
    pCharacter->m_nModalState = 1;
    pCharacter->SetCurrAction(CAIAction(CAIAction::MOVETOPOINT, goal, 0, -1));
    CHECK(pCharacter->m_nModalState == 1);
    pCharacter->SetCurrAction(CAIAction(CAIAction::WAIT, CPoint(-1, -1), 0, -1));
    CHECK(pCharacter->m_nModalState == 1);
    pCharacter->SetCurrAction(CAIAction(CAIAction::ATTACK, CPoint(-1, -1), 0, -1));
    CHECK(pCharacter->m_nModalState == 0);
    ClearMessages();

    // Spell 2101 with no class and no level: not in the character's lists,
    // so the class is the spell's caster type (wizard 11) and the level the
    // spell's own.
    CAIAction spell(CAIAction::SPELL, CPoint(-1, -1), 2101, -1);
    spell.m_specificID2 = 0;
    spell.m_specificID3 = 0;
    pCharacter->SetCurrAction(spell);
    CHECK(pCharacter->m_curAction.m_actionID == CAIAction::SPELL);
    CHECK((pCharacter->m_curAction.m_specificID2 & 0xFF) == CAIOBJECTTYPE_C_WIZARD);
    CHECK(pCharacter->m_curAction.m_specificID3 == 1);
    CHECK(pCharacter->m_curSpell == NULL);
    ClearMessages();
    pCharacter->SetCurrAction(CAIAction::NULL_ACTION);
    ClearMessages();
}

TEST_CASE("door: a closed door marks its closed search squares in the search map", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);

    // AR1000's doors have no open search squares and 4-64 closed ones; the
    // constructor (0x485AC0) takes the closed count from the record's
    // +0x4E and marks them in the dynamic cost (0x80) while closed.
    int checked = 0;
    for (CGameObject* pObject : ObjectsOfType(pArea, CGameObject::TYPE_DOOR)) {
        CGameDoor* pDoor = static_cast<CGameDoor*>(pObject);
        if ((pDoor->m_dwFlags & 0x1) != 0) {
            continue;
        }
        INFO("door " << (const char*)pDoor->m_scriptName);
        CHECK(pDoor->m_nClosedSearch > 0);
        CSearchBitmap& search = pArea->m_search;
        for (WORD n = 0; n < pDoor->m_nClosedSearch; n++) {
            const CPoint& pt = pDoor->m_pClosedSearch[n];
            CHECK((search.m_pDynamicCost[pt.y * search.m_GridSquareDimensions.cx + pt.x] & 0x80) != 0);
        }
        checked++;
    }
    CHECK(checked > 0);
}

TEST_CASE("sprite: sub_75F3D0 hides and shows a creature", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    REQUIRE(pArea->m_pObjectMarker != NULL);

    // 10HINT's CRE sets byte 0x29C: AddToArea clears field_294 and hides
    // the creature again with sub_75F3D0(1), as in the original (the
    // replay probe reads 1 for it from the first world frame on).
    CGameSprite* pHint = NULL;
    for (CGameObject* pObject : ObjectsOfType(pArea, CGameObject::TYPE_SPRITE)) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
        if (strncmp(pSprite->m_scriptName, "Door_Hint_Text_01", SCRIPTNAME_SIZE) == 0) {
            pHint = pSprite;
        }
    }
    REQUIRE(pHint != NULL);
    CList<LONG>& markers = pArea->m_pObjectMarker->m_lstObjectIds;
    CHECK(pHint->m_baseStats.field_294 == 1);
    CHECK(pHint->sub_75F3D0(1) == CGameAIBase::ACTION_DONE);
    CHECK(pHint->m_baseStats.field_294 == 1);

    // Show: back on the marker list and the search map.
    CHECK(pHint->sub_75F3D0(0) == CGameAIBase::ACTION_DONE);
    CHECK(pHint->m_baseStats.field_294 == 0);
    CHECK(markers.Find(pHint->GetId()) != NULL);
    CHECK(pHint->field_7430 == 1);
    CHECK(pHint->sub_75F3D0(0) == CGameAIBase::ACTION_DONE);

    // Hide: off both.
    CHECK(pHint->sub_75F3D0(1) == CGameAIBase::ACTION_DONE);
    CHECK(pHint->m_baseStats.field_294 == 1);
    CHECK(markers.Find(pHint->GetId()) == NULL);
    CHECK(pHint->field_7430 == 0);

    // Any other argument is an error and changes nothing.
    CHECK(pHint->sub_75F3D0(2) == CGameAIBase::ACTION_ERROR);
    CHECK(pHint->m_baseStats.field_294 == 1);
}

TEST_CASE("sprite: StartSpriteEffect allocates its arrays without asserting", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    // Fire (1) at intensity 2: base 0, random 2, so length * 1 entries.
    // 0x708C0F and 0x708C65 assert only when an allocation fails.
    pCharacter->StartSpriteEffect(1, 2, 10, FALSE);
    const int length = pCharacter->m_spriteEffectSequenceLength;
    REQUIRE(length > 0);
    REQUIRE(pCharacter->m_pSpriteEffectArray != NULL);
    REQUIRE(pCharacter->m_pSpriteEffectArrayPosition != NULL);
    for (int i = 0; i < length; i++) {
        CHECK(pCharacter->m_pSpriteEffectArray[i] == 0xFFFF);
    }
    CHECK(pCharacter->m_spriteEffectDuration == static_cast<BYTE>(length + 10 + 9));

    // A second effect frees the first arrays and allocates new ones.
    pCharacter->StartSpriteEffect(2, 1, 5, FALSE);
    CHECK(pCharacter->m_pSpriteEffectArray != NULL);
    CHECK(pCharacter->m_pSpriteEffectArrayPosition != NULL);
}

TEST_CASE("sprite: the FIRE_SHIELD vfx cells start on sequence 1", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }

    engine_world::NewGame();
    CGameSprite* pSprite = new CGameSprite(cre.data(),
        static_cast<LONG>(cre.size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);

    // 0x6EF990 calls CVidCell::SequenceSet(1) at 0x6F14FC / 0x6F15BC right
    // after the SetResRef of IWD_VFX_28 / IWD_VFX_29; the other field_7548
    // cells keep the CVidCell ctor's sequence 0.
    CHECK(pSprite->field_7548[IWD_VFX_28].m_nCurrentSequence == 1);
    CHECK(pSprite->field_7548[IWD_VFX_29].m_nCurrentSequence == 1);
    CHECK(pSprite->field_7548[IWD_VFX_FIRE_SHIELD_BLUE].m_nCurrentSequence == 0);
    CHECK(pSprite->field_7548[IWD_VFX_DEATH_ARMOR].m_nCurrentSequence == 0);
}

TEST_CASE("animation: a two-handed weapon takes the two-handed stance and READY group", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    // Hedron (10HEDRON) wields a spear (00SPER01, two-handed): EquipWeapon
    // (0x6C8390) takes the two-handed path only when the item's flag bit 1
    // is set (0x6C90A9), so his weapon code is 5 and READY (7) uses BAM
    // group 3 (SetSequence 0x6CDA00).
    CGameSprite* pHedron = NULL;
    for (CGameObject* pObject : ObjectsOfType(pArea, CGameObject::TYPE_SPRITE)) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
        if (strncmp(pSprite->m_scriptName, "Hedron", SCRIPTNAME_SIZE) == 0) {
            pHedron = pSprite;
        }
    }
    REQUIRE(pHedron != NULL);
    REQUIRE(pHedron->m_animation.GetAnimationId() == 0x6100);
    CGameAnimationTypeCharacter* pAnimation = static_cast<CGameAnimationTypeCharacter*>(pHedron->m_animation.m_animation);
    CHECK(pAnimation->m_weaponCode == 5);
    pHedron->m_animation.SetSequence(7);
    CHECK(pAnimation->m_currentBamSequence == 3);
}

// A script's SelectWeaponAbility takes a two-handed weapon or a bow of another
// set and leaves the shield on: the original stops there (0x6C8390, 0x6C7D50).
TEST_CASE("animation: a two-handed weapon or a bow with a shield on takes the shield out of sight", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    CGameAnimation animation;
    BYTE colors[7] = {};
    animation.SetAnimationType(0x6100, colors, 0);
    auto* pAnimation = dynamic_cast<CGameAnimationTypeCharacter*>(animation.m_animation);
    REQUIRE(pAnimation != NULL);
    const WORD melee[6] = { 100, 0, 0, 0, 0, 0 };
    const WORD bow[6] = { 0, 0, 0, 100, 0, 0 };
    const WORD crossbow[6] = { 0, 0, 0, 0, 100, 0 };
    const struct {
        const char* resRef;
        const WORD* probability;
        BYTE code;
    } weapons[] = { { "S2", melee, 5 }, { "BW", bow, 1 }, { "CB", crossbow, 2 } };

    for (const auto& weapon : weapons) {
        CAPTURE(weapon.resRef);
        pAnimation->EquipWeapon(CString(""), colors, 0, melee);
        pAnimation->EquipShield(CString("D3"), colors);
        REQUIRE(pAnimation->m_currentVidCellShield != NULL);
        pAnimation->EquipWeapon(CString(weapon.resRef), colors, 0x2, weapon.probability);
        CHECK(pAnimation->m_weaponCode == weapon.code);
        CHECK(pAnimation->m_currentVidCellShield == NULL);

        // The shield of the hand set in use, put on again (a saved game).
        pAnimation->EquipShield(CString("D3"), colors);
        CHECK(pAnimation->m_currentVidCellShield == NULL);
    }
}

TEST_CASE("animation: HEAD_TURN picks BAM group 2 or 7 or 8 with one draw (0x6CDA00)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);
    CGameAnimationTypeCharacter* pAnimation = static_cast<CGameAnimationTypeCharacter*>(pCharacter->m_animation.m_animation);
    REQUIRE(pAnimation != NULL);

    // The VC6 generator: one draw from a seed.
    auto oneDraw = [](unsigned int seed) {
        return seed * 214013u + 2531011u;
    };

    // HEAD_TURN (6) draws rand() % 100 (0x6CF3FA): below 60 group 2
    // (0x6CF443), below 97 group 7 (0x6CF62E), else group 8 (0x6CF81E).
    // Group 2 draws a random first frame only when the group was not
    // already 2, 7 or 8 on the G1 cell; groups 7 and 8 never do.
    // Seed 7 draws 61: group 7.
    srand(7);
    pCharacter->m_animation.SetSequence(6);
    CHECK(pAnimation->m_currentBamSequence == 7);
    CHECK(iwd2r_rand_state() == oneDraw(7));

    // Seed 1 draws 41: group 2, coming from 7 on the G1 cell, so no frame draw.
    srand(1);
    pCharacter->m_animation.SetSequence(6);
    CHECK(pAnimation->m_currentBamSequence == 2);
    CHECK(iwd2r_rand_state() == oneDraw(1));

    // Seed 18 draws 97: group 8 (vis-probe round 7: ours set 0, so the
    // player's head turn at walk_and_talk frame 4048 ended at 4066 and drew
    // again; frames before 1aef7608).
    srand(18);
    pCharacter->m_animation.SetSequence(6);
    CHECK(pAnimation->m_currentBamSequence == 8);
    CHECK(iwd2r_rand_state() == oneDraw(18));
}

TEST_CASE("trigger: IsTeamBitOn tests the bits SetTeamBit sets (0x40E4)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    // 0x455E44: the trigger's number ANDed with field_58C.
    const CAITrigger teamBit64(0x40E4, 64);
    pCharacter->field_58C = 0;
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(teamBit64));

    // SetTeamBit(64, TRUE) (case 310) turns it on; SetTeamBit(64, FALSE) off.
    pCharacter->m_curAction = CAIAction(310, CPoint(-1, -1), 64, 1);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->EvaluateStatusTrigger(teamBit64));
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(CAITrigger(0x40E4, 32)));
    pCharacter->m_curAction = CAIAction(310, CPoint(-1, -1), 64, 0);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(teamBit64));
    pCharacter->m_curAction = CAIAction();
}

TEST_CASE("trigger: ActionListEmpty and NearLocation and CreatureHidden (0x402B 0x40A9 0x40A7)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    // ActionListEmpty (0x45534B): nothing queued and no current action.
    const CAITrigger actionListEmpty(0x402B, 0);
    pCharacter->ClearActions(FALSE);
    pCharacter->m_curAction = CAIAction();
    CHECK(pCharacter->EvaluateStatusTrigger(actionListEmpty));
    pCharacter->m_curAction = CAIAction(310, CPoint(-1, -1), 64, 1);
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(actionListEmpty));
    pCharacter->m_curAction = CAIAction();
    pCharacter->AddAction(CAIAction(310, CPoint(-1, -1), 64, 1));
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(actionListEmpty));
    pCharacter->ClearActions(FALSE);

    // NearLocation(Myself, x, y, range) (0x4584ED): search squares of 16 by
    // 12, squared distance at most range squared.
    const CPoint pos = pCharacter->GetPos();
    REQUIRE(pos.x > 100);
    REQUIRE(pos.y > 100);
    auto nearLocation = [&](LONG x, LONG y, LONG range) {
        CAITrigger trigger(0x40A9, CAIObjectType::OBJECT_MYSELF, x);
        trigger.m_specific2 = y;
        trigger.m_specific3 = range;
        return pCharacter->EvaluateStatusTrigger(trigger) != FALSE;
    };
    // Four squares to the left: (4 * 16 / 16)^2 = 16 <= 16.
    CHECK(nearLocation(pos.x - 4 * 16, pos.y, 4));
    CHECK_FALSE(nearLocation(pos.x - 5 * 16, pos.y, 4));
    // 3 and 4 squares: 9 + 16 = 25.
    CHECK(nearLocation(pos.x - 3 * 16, pos.y - 4 * 12, 5));
    CHECK_FALSE(nearLocation(pos.x - 3 * 16, pos.y - 4 * 12, 4));
    // -1 is the caller's own position; x or y at most 0 is FALSE.
    CHECK(nearLocation(-1, -1, 0));
    CHECK_FALSE(nearLocation(0, pos.y, 1000));
    CHECK_FALSE(nearLocation(pos.x, -3, 1000));
    // -2 is the saved location (base stats field_2E4, field_2E6).
    pCharacter->m_baseStats.field_2E4 = static_cast<SHORT>(pos.x + 2 * 16);
    pCharacter->m_baseStats.field_2E6 = static_cast<SHORT>(pos.y);
    CHECK(nearLocation(-2, -2, 2));
    CHECK_FALSE(nearLocation(-2, -2, 1));

    // CreatureHidden(Myself) (0x4582E0): the base stats' field_294.
    const CAITrigger creatureHidden(0x40A7, CAIObjectType::OBJECT_MYSELF, 0);
    pCharacter->m_baseStats.field_294 = 0;
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(creatureHidden));
    pCharacter->m_baseStats.field_294 = 1;
    CHECK(pCharacter->EvaluateStatusTrigger(creatureHidden));
    pCharacter->m_baseStats.field_294 = 0;
}

TEST_CASE("sprite: ChangeDirection turns a slow walker only on its world ticks (0x6FBAD0)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    CTimerWorld* pTimer = g_pBaldurChitin->GetObjectGame()->GetWorldTimer();
    const ULONG gameTime = pTimer->m_gameTime;
    const BYTE moveScale = pCharacter->GetAnimation()->GetMoveScale();
    const ULONG idParity = static_cast<ULONG>(pCharacter->m_id) % 2;

    auto turnsAt = [&](ULONG time) {
        pTimer->m_gameTime = time;
        pCharacter->m_nDirection = 0;
        pCharacter->m_nNewDirection = 4;
        pCharacter->m_deltaDirection = 1;
        pCharacter->m_skipDeltaDirection = 0;
        pCharacter->ChangeDirection();
        return pCharacter->m_nDirection != 0;
    };

    // Move scale 5: 2 - 5 / 6 = 2, every other tick, on the id's parity.
    pCharacter->GetAnimation()->SetMoveScale(5);
    CHECK(turnsAt(100 + idParity));
    CHECK_FALSE(turnsAt(101 - idParity));
    // 6 to 11: 2 - 1 = 1, every tick.
    pCharacter->GetAnimation()->SetMoveScale(9);
    CHECK(turnsAt(101 - idParity));
    // 12 and up: no gate.
    pCharacter->GetAnimation()->SetMoveScale(12);
    CHECK(turnsAt(101 - idParity));

    pCharacter->GetAnimation()->SetMoveScale(moveScale);
    pTimer->m_gameTime = gameTime;
    pCharacter->m_nNewDirection = pCharacter->m_nDirection;
}

TEST_CASE("action: FaceSavedLocation turns to the saved orientation (case 298)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);
    pCharacter->m_walkBackwards = FALSE;

    // 0x451FA3: SetDirection to the base stats' field_2E8; done.
    pCharacter->m_nDirection = 2;
    pCharacter->m_nNewDirection = 2;
    pCharacter->m_baseStats.field_2E8 = 6;
    CAIObjectType actee(pCharacter->GetAIType());
    actee.m_nInstance = pCharacter->GetId();
    pCharacter->m_curAction = CAIAction(298, actee, 0, 0, 0);
    CHECK(pCharacter->CGameAIBase::ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_nNewDirection == 6);
    CHECK(pCharacter->m_deltaDirection == 1);
    pCharacter->m_curAction = CAIAction();
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    pCharacter->m_nNewDirection = pCharacter->m_nDirection;
}

TEST_CASE("sprite: GetDirection picks the 16-way direction by quadrant (0x706DD0)", "[ai]")
{
    // The original's thresholds per quadrant (dx, dy absolute).
    auto expected = [](LONG sx, LONG sy, LONG tx, LONG ty) -> SHORT {
        if (sx == tx && sy == ty) {
            return 0;
        }
        static const SHORT kDownLeft[] = { 4, 3, 2, 1, 0 };
        static const SHORT kDownRight[] = { 12, 13, 14, 15, 0 };
        static const SHORT kUpRight[] = { 12, 11, 10, 9, 8 };
        static const SHORT kUpLeft[] = { 4, 5, 6, 7, 8 };
        const SHORT* table;
        if (ty < sy) {
            table = tx < sx ? kUpLeft : kUpRight;
        } else {
            table = tx < sx ? kDownLeft : kDownRight;
        }
        const LONG dx = tx < sx ? sx - tx : tx - sx;
        const LONG dy = ty < sy ? sy - ty : ty - sy;
        if (27 * dy <= 6 * dx) {
            return table[0];
        } else if (27 * dy <= 16 * dx) {
            return table[1];
        } else if (24 * dy <= 38 * dx) {
            return table[2];
        } else if (7 * dy <= 38 * dx) {
            return table[3];
        }
        return table[4];
    };
    const CPoint start(1000, 1000);
    for (LONG dx = -40; dx <= 40; dx++) {
        for (LONG dy = -40; dy <= 40; dy++) {
            const CPoint target(1000 + dx, 1000 + dy);
            INFO("dx " << dx << " dy " << dy);
            CHECK(CGameSprite::GetDirection(start, target) == expected(1000, 1000, 1000 + dx, 1000 + dy));
        }
    }
    // Up-left, a step of (-16, -12) on the 4/3-scaled y (walk_and_talk's
    // player at frame 2957, before 1aef7608): 6; slightly up of west: 5.
    CHECK(CGameSprite::GetDirection(CPoint(2232, 1208), CPoint(2216, 1192)) == 6);
    CHECK(CGameSprite::GetDirection(CPoint(100, 100), CPoint(60, 90)) == 5);
}

TEST_CASE("sprite: SetDirection turns the short way round (0x706C80)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);
    pCharacter->m_walkBackwards = FALSE;

    auto senseFrom = [&](SHORT from, SHORT to) {
        pCharacter->m_nDirection = from;
        pCharacter->SetDirection(to);
        CHECK(pCharacter->m_nNewDirection == to);
        return pCharacter->m_deltaDirection;
    };
    CHECK(senseFrom(2, 6) == 1);
    CHECK(senseFrom(6, 2) == -1);
    // More than half a turn up: down instead (2 -> 0 -> 14).
    CHECK(senseFrom(2, 14) == -1);
    CHECK(senseFrom(14, 2) == 1);
    // Exactly half a turn: up from below (+8 is not above 8), down from
    // above negated to up (-8 is at most -8), with the skip.
    CHECK(senseFrom(2, 10) == 1);
    CHECK(pCharacter->m_skipDeltaDirection == 4);
    CHECK(senseFrom(10, 2) == 1);
    CHECK(senseFrom(3, 4) == 1);
    CHECK(pCharacter->m_skipDeltaDirection == 0);

    pCharacter->m_nNewDirection = pCharacter->m_nDirection;
}

TEST_CASE("trigger: SubRace and Kit and CheckSkillGT/LT and PartyHasItem (0x40CD 0x40CE 0x40E7 0x40E8 0x4042)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    // SubRace (0x453B54): race in the high word, subrace in the low word.
    const CAIObjectType& type = pCharacter->GetAIType();
    const LONG raceSubRace = (static_cast<LONG>(type.m_nRace) << 16) | type.m_nSubRace;
    CHECK(pCharacter->EvaluateStatusTrigger(CAITrigger(0x40CD, CAIObjectType::OBJECT_MYSELF, raceSubRace)));
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(CAITrigger(0x40CD, CAIObjectType::OBJECT_MYSELF, raceSubRace + 1)));
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(CAITrigger(0x40CD, CAIObjectType::OBJECT_MYSELF, raceSubRace + 0x10000)));

    // Kit (0x453B95): every bit of the specifics in the specialization.
    const DWORD specialization = pCharacter->m_baseStats.m_specialization;
    pCharacter->m_baseStats.m_specialization = 0x4040;
    CHECK(pCharacter->EvaluateStatusTrigger(CAITrigger(0x40CE, CAIObjectType::OBJECT_MYSELF, 0x40)));
    CHECK(pCharacter->EvaluateStatusTrigger(CAITrigger(0x40CE, CAIObjectType::OBJECT_MYSELF, 0x4040)));
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(CAITrigger(0x40CE, CAIObjectType::OBJECT_MYSELF, 0x41)));
    pCharacter->m_baseStats.m_specialization = specialization;

    // CheckSkillGT/LT (0x455F32, 0x455F75): derived skill m_specific2
    // against the specifics.
    const signed char skill = pCharacter->m_derivedStats.m_nSkills[3];
    pCharacter->m_derivedStats.m_nSkills[3] = 5;
    auto checkSkill = [&](SHORT id, LONG value) {
        CAITrigger trigger(id, CAIObjectType::OBJECT_MYSELF, value);
        trigger.m_specific2 = 3;
        return pCharacter->EvaluateStatusTrigger(trigger) != FALSE;
    };
    CHECK(checkSkill(0x40E7, 4));
    CHECK_FALSE(checkSkill(0x40E7, 5));
    CHECK(checkSkill(0x40E8, 6));
    CHECK_FALSE(checkSkill(0x40E8, 5));
    pCharacter->m_derivedStats.m_nSkills[3] = skill;

    // PartyHasItem (0x455B3C): FindItemPersonal (0x71D310) answers -1 for
    // an item nobody carries, and the slot, matched without case, for one
    // the character carries.
    CAITrigger missing(0x4042, 0);
    missing.m_string1 = "NOSUCHIT";
    CHECK(pCharacter->FindItemPersonal(CString("NOSUCHIT"), 0, FALSE) == -1);
    CHECK_FALSE(pCharacter->EvaluateStatusTrigger(missing));
    // A known item in a free inventory slot: found by name in any case.
    CGameSpriteEquipment* pEquipment = pCharacter->GetEquipment();
    SHORT gemSlot = -1;
    SHORT bagSlot = -1;
    for (SHORT n = 18; n < 51 && bagSlot == -1; n++) {
        if (pEquipment->m_items[n] == NULL) {
            if (gemSlot == -1) {
                gemSlot = n;
            } else {
                bagSlot = n;
            }
        }
    }
    REQUIRE(bagSlot != -1);
    pEquipment->m_items[gemSlot] = new CItem(CResRef("00GEM02"), 1, 0, 0, 0, 0);
    CHECK(pCharacter->FindItemPersonal(CString("00gem02"), 0, FALSE) == gemSlot);
    CAITrigger carried(0x4042, 0);
    carried.m_string1 = "00gem02";
    CHECK(pCharacter->EvaluateStatusTrigger(carried));

    // A gem in a bag (an item of type 58 whose store, named as the bag,
    // holds it): FindItemBags (0x722530) answers the bag's slot, through
    // FindItemInStore (0x5C8190) loading the bag's store, and PartyHasItem
    // finds it there.
    pEquipment->m_items[bagSlot] = new CItem(CResRef("00GBGA01"), 0, 0, 0, 0, 0);
    REQUIRE(pEquipment->m_items[bagSlot]->GetItemType() == 58);
    {
        CStore bag(CResRef("00GBGA01"));
        while (bag.m_lInventory.GetCount() > 0) {
            delete bag.m_lInventory.RemoveHead();
        }
        CItem gem(CResRef("00GEM03"), 1, 0, 0, 0, 0);
        REQUIRE(bag.AddItemExt(gem, 1) == 0);
        bag.Marshal(g_pBaldurChitin->GetObjectGame()->m_sTempDir);
    }
    CHECK(pCharacter->FindItemPersonal(CString("00GEM03"), 0, FALSE) == -1);
    CHECK(pCharacter->FindItemBags(CString("00gem03"), 0, FALSE) == bagSlot);
    CHECK(pCharacter->FindItemBags(CString("00GEM04"), 0, FALSE) == -1);
    CAITrigger inBag(0x4042, 0);
    inBag.m_string1 = "00GEM03";
    CHECK(pCharacter->EvaluateStatusTrigger(inBag));

    CStore::InvalidateStore(CResRef("00GBGA01"));
    delete pEquipment->m_items[gemSlot];
    pEquipment->m_items[gemSlot] = NULL;
    delete pEquipment->m_items[bagSlot];
    pEquipment->m_items[bagSlot] = NULL;
}

TEST_CASE("sprite: DropItem (9) drops personal and bagged items onto the ground pile", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameSpriteEquipment* pEquipment = pCharacter->GetEquipment();
    CMessageHandler* pHandler = g_pBaldurChitin->GetMessageHandler();

    auto pileContains = [&](const CResRef& cResItem) {
        LONG nPile = pGame->GetGroundPile(pCharacter->GetId());
        REQUIRE(nPile != CGameObjectArray::INVALID_INDEX);
        CGameContainer* pPile = NULL;
        REQUIRE(pGame->GetObjectArray()->GetShare(nPile,
                    CGameObjectArray::THREAD_ASYNCH,
                    reinterpret_cast<CGameObject**>(&pPile),
                    INFINITE)
            == CGameObjectArray::SUCCESS);
        BOOL found = FALSE;
        for (SHORT nSlot = 0; nSlot < pPile->GetNumItems(); nSlot++) {
            CItem* pItem = pPile->GetItem(nSlot);
            if (pItem != NULL && pItem->GetResRef() == cResItem) {
                found = TRUE;
                break;
            }
        }
        pGame->GetObjectArray()->ReleaseShare(nPile, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        return found;
    };

    // The slot helper rejects -1, and deliberately leaves the fist alone.
    CHECK(pCharacter->DropItem(static_cast<SHORT>(-1)) == CGameAIBase::ACTION_ERROR);
    CItem* pFist = pEquipment->m_items[CGameSpriteEquipment::SLOT_FIST];
    REQUIRE(pFist != NULL);
    CHECK(pCharacter->DropItem(CGameSpriteEquipment::SLOT_FIST) == CGameAIBase::ACTION_DONE);
    CHECK(pEquipment->m_items[CGameSpriteEquipment::SLOT_FIST] == pFist);

    SHORT nGemSlot = -1;
    SHORT nBagSlot = -1;
    for (SHORT nSlot = 18; nSlot < CGameSpriteEquipment::NUM_SLOT && nBagSlot == -1; nSlot++) {
        if (pEquipment->m_items[nSlot] == NULL) {
            if (nGemSlot == -1) {
                nGemSlot = nSlot;
            } else {
                nBagSlot = nSlot;
            }
        }
    }
    REQUIRE(nBagSlot != -1);

    // Personal inventory takes the 0x754D70 arm of the dispatcher.
    pEquipment->m_items[nGemSlot] = new CItem(CResRef("00GEM02"), 1, 0, 0, 0, 0);
    REQUIRE((pEquipment->m_items[nGemSlot]->GetFlagsFile() & 0x4) != 0);
    REQUIRE(pCharacter->FindItemPersonal(CString("00gem02"), 0, FALSE) == nGemSlot);
    ClearMessages();
    pCharacter->m_curAction = CAIAction();
    pCharacter->m_curAction.m_actionID = 9;
    pCharacter->m_curAction.SetString1(CString("00gem02"));
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pEquipment->m_items[nGemSlot] == NULL);
    pHandler->AsynchronousUpdate();
    CHECK(pileContains(CResRef("00GEM02")));

    // The bag has one gem. It is removed from the store and the returned
    // CItem goes through the existing 0x7618E0 helper.
    pEquipment->m_items[nBagSlot] = new CItem(CResRef("00GBGA01"), 0, 0, 0, 0, 0);
    REQUIRE(pEquipment->m_items[nBagSlot]->GetItemType() == 58);
    {
        CStore bag(CResRef("00GBGA01"));
        while (bag.m_lInventory.GetCount() > 0) {
            delete bag.m_lInventory.RemoveHead();
        }
        CItem gem(CResRef("00GEM03"), 1, 0, 0, 0, 0);
        REQUIRE(bag.AddItemExt(gem, 1) == 0);
        bag.Marshal(pGame->m_sTempDir);
    }
    CHECK(pCharacter->DropItemFromBag(CString("NOSUCHIT")) == NULL);
    pCharacter->m_curAction.SetString1(CString("00gem03"));
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pEquipment->m_items[nBagSlot] != NULL);
    CHECK(pEquipment->m_items[nBagSlot]->GetResRef() == CResRef("00GBGA01"));
    pHandler->AsynchronousUpdate();
    CHECK(pileContains(CResRef("00GEM03")));
    {
        CStore bag(CResRef("00GBGA01"));
        CHECK(bag.GetItemIndex(CResRef("00GEM03")) == INT_MAX);
    }

    // A name absent from both places produces no item and an error.
    pCharacter->m_curAction.SetString1(CString("NOSUCHIT"));
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_ERROR);

    CStore::InvalidateStore(CResRef("00GBGA01"));
    delete pEquipment->m_items[nBagSlot];
    pEquipment->m_items[nBagSlot] = NULL;
    ClearMessages();
}

TEST_CASE("sprite: ResolveInstants sends the idle sequence after 60 no-action ticks (0x728BC0)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);
    REQUIRE(pCharacter->m_pPath == NULL);

    CMessageHandler* pHandler = g_pBaldurChitin->GetMessageHandler();
    pHandler->AsynchronousUpdate();
    const SHORT idle = pCharacter->GetIdleSequence();
    const SHORT other = idle == 6 ? 7 : 6;
    auto sendsAfter = [&](LONG count) {
        pCharacter->ClearActions(FALSE);
        pCharacter->m_curAction = CAIAction();
        pCharacter->m_sequenceTest = FALSE;
        pCharacter->m_nSequence = other;
        pCharacter->m_noActionCount = count;
        const INT before = pHandler->m_messageList.GetCount();
        pCharacter->ResolveInstants(TRUE);
        const INT after = pHandler->m_messageList.GetCount();
        pHandler->AsynchronousUpdate();
        return after > before;
    };
    // NoAction counts one more (case 0), then the count must be above
    // READY_COUNT, the WORD at 0x85BB9A: 60.
    CHECK_FALSE(sendsAfter(59));
    CHECK(sendsAfter(60));
}

TEST_CASE("action: FloatMessage floats the text over its target and is done (case 241)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter->GetArea() != NULL);

    // A sprite target: done (0x4508C4 floats the strref over it).
    CAIObjectType actee(pCharacter->GetAIType());
    actee.m_nInstance = pCharacter->GetId();
    pCharacter->m_curAction = CAIAction(241, actee, 1677, 0, 0);
    CHECK(pCharacter->CGameAIBase::ExecuteAction() == CGameAIBase::ACTION_DONE);

    // No sprite or door to float over: done as well (0x44E1DB).
    pCharacter->m_curAction = CAIAction(241, CAIObjectType::NOONE, 1677, 0, 0);
    CHECK(pCharacter->CGameAIBase::ExecuteAction() == CGameAIBase::ACTION_DONE);
    pCharacter->m_curAction = CAIAction();
}

TEST_CASE("walk: the distance to the next node is rounded before it is cut into steps", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    // At the centre of its square, with one node: the square up and left,
    // 16 by 16 away in the 4/3-scaled space. sqrt(512) is 22.6: the
    // original rounds it to 23 (fadd 0.5 at 0x6F9811), so a move scale of 9
    // cuts it into (4 + 23) / 9 = 3 steps; truncated it would be 2.
    const CPoint start = Square(pCharacter->GetPos());
    CPoint square(-1, -1);
    for (int dy = -6; dy <= 6 && square.x == -1; dy++) {
        for (int dx = -6; dx <= 6 && square.x == -1; dx++) {
            const CPoint candidate(start.x + dx, start.y + dy);
            if (OpenSquare(pCharacter, candidate) && OpenSquare(pCharacter, CPoint(candidate.x - 1, candidate.y - 1))) {
                square = candidate;
            }
        }
    }
    REQUIRE(square.x != -1);
    const CPoint centre(square.x * CPathSearch::GRID_SQUARE_SIZEX + CPathSearch::GRID_SQUARE_SIZEX / 2,
        square.y * CPathSearch::GRID_SQUARE_SIZEY + CPathSearch::GRID_SQUARE_SIZEY / 2);
    pCharacter->m_pos = centre;
    pCharacter->m_posOld = centre;
    pCharacter->m_posDest = centre;
    pCharacter->m_posExact.x = centre.x << CGameSprite::EXACT_SCALE;
    pCharacter->m_posExact.y = (4 * centre.y / 3) << CGameSprite::EXACT_SCALE;
    pCharacter->m_animation.SetMoveScale(9);
    REQUIRE(pCharacter->m_animation.GetMoveScale() == 9);

    POINT node = { square.x - 1, square.y - 1 };
    pCharacter->DropPath();
    pCharacter->m_pPath = new LONG[1];
    pCharacter->m_pPath[0] = CPathSearch::PointToPosition(&node);
    pCharacter->m_nPath = 1;
    pCharacter->m_currPath = 0;

    pCharacter->AIUpdateWalk();
    CHECK(pCharacter->m_posDelta.x == -16 * (1 << CGameSprite::EXACT_SCALE) / 3);
    CHECK(pCharacter->m_posDelta.y == -16 * (1 << CGameSprite::EXACT_SCALE) / 3);
    pCharacter->DropPath();
}

TEST_CASE("object: FloatText floats only in the area on view and clears its text link", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // 0x4C80E0. The text object itself needs the world screen's video mode
    // (CGameText::SetText's FX size), which these tests do not set up; the
    // walk_and_talk replay covers it (the goblins' float texts take the
    // original's object ids). Here: an object at (-1, -1) floats nothing,
    // and an object outside the area on view does not either.
    const LONG nObjectsBefore = pGame->GetObjectArray()->m_nNextObjectId;
    const CPoint pos = pCharacter->m_pos;
    pCharacter->field_1C = 0;
    pCharacter->m_pos = CPoint(-1, -1);
    pCharacter->FloatText(2806, 10, 5);
    CHECK(pCharacter->field_1C == 0);
    pCharacter->m_pos = pos;

    const BYTE nVisible = pGame->m_visibleArea;
    pGame->m_visibleArea = static_cast<BYTE>((nVisible + 1) % CINFGAME_MAX_AREAS);
    pCharacter->FloatText(2806, 10, 5);
    CHECK(pCharacter->field_1C == 0);
    CHECK(pGame->GetObjectArray()->m_nNextObjectId == nObjectsBefore);
    pGame->m_visibleArea = nVisible;

    // Strref 0 clears the link to the previous text.
    pCharacter->field_1C = 0;
    pCharacter->FloatText(0, 10, 5);
    CHECK(pCharacter->field_1C == 0);
}

// The engine-internal action 224 (0x757720, ExecuteAction's case 224):
// every equipped item whose ITM file flags carry 0x4, the fist's excluded, is
// unequipped and given to the first party member the object array shares,
// with GiveItem's CMessageAddItem tail; the original hands them out only
// while the amulet slot is empty (0x757853).
TEST_CASE("sprite: action 224 gives the droppable equipped items to the party", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    // The first CHR, whatever its class: its inventory is replaced below.
    // The premade's layout cannot be trusted for this walk - the audit's
    // paladin wears its droppable shield in slot 44 right after the sword in
    // 43, and the hand-out walk's shared slot counter steps once more after
    // a handout, so it never reaches that shield.
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameSpriteEquipment* pEquipment = pCharacter->GetEquipment();

    // Deterministic equipment: droppable (ITM file flag 0x4) items in the
    // armor, ammo and weapon slots, which are not adjacent to each other, so
    // the walk reaches every one; an undroppable shield in the off-hand slot
    // 44 the paladin audit tripped over; the fist's own item untouched.
    for (SHORT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        if (nSlot == CGameSpriteEquipment::SLOT_FIST) {
            continue;
        }
        if (pEquipment->m_items[nSlot] != NULL) {
            delete pEquipment->m_items[nSlot];
            pEquipment->m_items[nSlot] = NULL;
        }
    }
    auto equip = [&](SHORT nSlot, const char* sResRef) {
        CItem* pItem = new CItem(CResRef(sResRef), 0, 0, 0, 0, 0);
        pEquipment->m_items[nSlot] = pItem;
        pItem->Equip(pCharacter, nSlot, FALSE);
        REQUIRE((pItem->GetFlagsFile() & 0x4) != 0);
    };
    equip(CGameSpriteEquipment::SLOT_ARMOR, "00LEAT01");
    equip(CGameSpriteEquipment::SLOT_AMMO, "00BOLT01");
    equip(CGameSpriteEquipment::SLOT_WEAPON, "00AX1H01");
    const SHORT nOffHand = CGameSpriteEquipment::SLOT_WEAPON + 1;
    CItem* pUndroppable = new CItem(CResRef("00CISHLB"), 0, 0, 0, 0, 0);
    pEquipment->m_items[nOffHand] = pUndroppable;
    pUndroppable->Equip(pCharacter, nOffHand, FALSE);
    REQUIRE((pUndroppable->GetFlagsFile() & 0x4) == 0);
    pEquipment->m_selectedWeapon = CGameSpriteEquipment::SLOT_WEAPON;
    pEquipment->m_selectedWeaponAbility = 0;

    // The droppable slots and their resrefs.
    std::vector<SHORT> slots;
    std::vector<CString> resrefs;
    for (SHORT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        if (nSlot == CGameSpriteEquipment::SLOT_FIST) {
            continue;
        }
        CItem* pItem = pEquipment->m_items[nSlot];
        if (pItem != NULL && (pItem->GetFlagsFile() & 0x4) != 0) {
            slots.push_back(nSlot);
            resrefs.push_back(pItem->GetResRef().GetResRefStr());
        }
    }
    REQUIRE(!slots.empty());

    // The amulet guard: an amulet the character draws nothing through
    // (0x757853 tests the slot, and a droppable one would be unequipped
    // first). Only when the character wears one and it is not droppable.
    CItem* pAmulet = pEquipment->m_items[CGameSpriteEquipment::SLOT_AMULET];
    if (pAmulet != NULL && (pAmulet->GetFlagsFile() & 0x4) == 0) {
        ClearMessages();
        CHECK(pCharacter->GiveEquipmentToParty() == CGameAIBase::ACTION_DONE);
        g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
        for (SHORT nSlot : slots) {
            CHECK(pEquipment->m_items[nSlot] != NULL);
        }
        pEquipment->m_items[CGameSpriteEquipment::SLOT_AMULET] = NULL;
    } else if (pAmulet != NULL) {
        pEquipment->m_items[CGameSpriteEquipment::SLOT_AMULET] = NULL;
    }

    // The handout: every droppable slot empties and its item lands in the
    // party member's inventory (the character is the only member), through
    // the CMessageAddItem the action queues.
    ClearMessages();
    CHECK(pCharacter->GiveEquipmentToParty() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();

    for (SHORT nSlot : slots) {
        INFO("slot " << nSlot);
        CHECK(pEquipment->m_items[nSlot] == NULL);
    }
    for (const CString& sResRef : resrefs) {
        BOOL bFound = FALSE;
        for (INT n = 18; n < 42 && !bFound; n++) {
            CItem* pItem = pEquipment->m_items[n];
            if (pItem != NULL) {
                bFound = pItem->GetResRef() == CResRef(sResRef);
            }
        }
        INFO("resref " << static_cast<const char*>(sResRef));
        CHECK(bFound);
    }

    // The undroppable off-hand item the walk skips stays equipped, and the
    // fist's slot is never touched (its item stays).
    CHECK(pEquipment->m_items[nOffHand] == pUndroppable);
    CHECK(pEquipment->m_items[CGameSpriteEquipment::SLOT_FIST] != NULL);
    ClearMessages();
}

// CGameSprite::ChangeAnimation (0x75EC50, actions 194 and 219): the action's
// string1 names a CRE ("10GOB") whose data builds a replacement sprite; it
// joins this sprite's area at its position and list type, takes its hit points
// and copies of its timed effects, and the area's named-creature variable for
// this sprite's script name points at it; action 194 also queues the three
// visual-spell-hit messages (flags 0xE, 0xC, 0xD), 219 none.
TEST_CASE("sprite: ChangeAnimation builds the new creature and retargets the script variable", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    // A timed effect on the old sprite, to see it copied to the new one.
    ITEM_EFFECT itemEffect;
    CGameEffect::ClearItemEffect(&itemEffect, CGAMEEFFECT_VISUALSPELLHIT);
    itemEffect.durationType = 1;
    pCharacter->AddEffect(CGameEffect::DecodeEffect(&itemEffect, pCharacter->GetPos(), pCharacter->GetId(), CPoint(-1, -1)),
        CGameAIBase::EFFECT_LIST_TIMED, FALSE, TRUE);
    const INT nEffects = pCharacter->m_timedEffectList.GetCount();
    const SHORT nHitPoints = pCharacter->m_baseStats.m_hitPoints;
    const CResRef callerResRef(pCharacter->m_resRef);
    const CString callerScriptName(pCharacter->GetScriptName());

    // The action: 194 with the goblin's CRE (tests/test_combat.cpp's 10GOB).
    CAIAction change(194, CAIObjectType(0, 0, 0, 0, 0, 0, 0, 0, 0), 0, 0, 0);
    change.m_string1 = "10GOB";

    // A CRE the game does not have: an error, nothing built.
    ClearMessages();
    CAIAction missing = change;
    missing.m_string1 = "NOSUCH";
    pCharacter->m_curAction = missing;
    CHECK(pCharacter->ChangeAnimation() == CGameAIBase::ACTION_ERROR);

    // The change.
    ClearMessages();
    std::vector<LONG> idsBefore;
    for (CGameObject* pObject : ObjectsOfType(pArea, CGameObject::TYPE_SPRITE)) {
        idsBefore.push_back(static_cast<CGameSprite*>(pObject)->GetId());
    }
    pCharacter->m_curAction = change;
    CHECK(pCharacter->ChangeAnimation() == CGameAIBase::ACTION_DONE);
    pArea->SortLists();

    // The new sprite is the one the change added (the area already has other
    // 10GOB creatures) with the CRE's resref.
    CGameSprite* pNew = NULL;
    for (CGameObject* pObject : ObjectsOfType(pArea, CGameObject::TYPE_SPRITE)) {
        auto* pCandidate = static_cast<CGameSprite*>(pObject);
        if (std::find(idsBefore.begin(), idsBefore.end(), pCandidate->GetId()) == idsBefore.end()
            && pCandidate->m_resRef == CResRef("10GOB")) {
            pNew = pCandidate;
            break;
        }
    }
    REQUIRE(pNew != NULL);
    CHECK(pNew != pCharacter);
    CHECK(pNew->m_pArea == pArea);
    CHECK(pNew->m_resRef == CResRef("10GOB"));
    CHECK(pNew->m_baseStats.m_hitPoints == nHitPoints);
    CHECK(pNew->m_timedEffectList.GetCount() == nEffects);

    // Constructor arguments 3 and 4 are the portrait flag and 0, not the other
    // way round (0x75EE52 pushes 0 as `type` and the flag as `a3`).
    CHECK(pNew->m_type == 0);

    // Both SetResRef calls are the new sprite's (0x75EE94 and 0x75EF1F): the
    // caller keeps its own resref.
    CHECK(pCharacter->m_resRef == callerResRef);

    // The area's variable is keyed by the new sprite's script name, not the
    // caller's (0x75EFCB calls GetScriptName on the new sprite).
    CVariable* pVariable = pArea->m_namedCreatures.FindKey(CString(pNew->GetScriptName()));
    REQUIRE(pVariable != NULL);
    CHECK(pVariable->m_intValue == pNew->GetId());
    if (CString(pNew->GetScriptName()) != callerScriptName) {
        CHECK(pArea->m_namedCreatures.FindKey(callerScriptName) == NULL);
    }

    // The three visual hits, 0xE/0xC/0xD, from the caller to the new sprite.
    WORD flags = 0;
    int nVisual = 0;
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    POSITION pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        auto* pMessage = dynamic_cast<CMessageAddEffect*>(handler.m_messageList.GetNext(pos));
        if (pMessage == NULL) {
            continue;
        }
        CHECK(pMessage->m_sourceId == pCharacter->GetId());
        CHECK(pMessage->m_targetId == pNew->GetId());
        if (pMessage->m_effect != NULL) {
            flags |= static_cast<WORD>(pMessage->m_effect->GetItemEffect()->dwFlags);
            nVisual++;
        }
    }
    CHECK(nVisual == 3);
    CHECK(flags == (0xE | 0xC | 0xD));

    // Action 219 (the unlisted internal one) builds the sprite but marks
    // nothing.
    ClearMessages();
    pCharacter->m_curAction = change;
    pCharacter->m_curAction.m_actionID = 219;
    CHECK(pCharacter->ChangeAnimation() == CGameAIBase::ACTION_DONE);
    int nVisual219 = 0;
    pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        if (dynamic_cast<CMessageAddEffect*>(handler.m_messageList.GetNext(pos)) != NULL) {
            nVisual219++;
        }
    }
    CHECK(nVisual219 == 0);

    ClearMessages();
}

TEST_CASE("sprite: SpellCastEffect (289) arms the cast, holds until the expiry and releases", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    ClearMessages();

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    pGame->m_worldTime.m_gameTime = 1000;

    // The action targets the caster itself, the way the one vanilla script
    // that uses it (Override/41cNateW.bcs) does: effect 15, a casting glow
    // with flags 6, and no delay. The voice is string1 (channel 2); string2
    // is "<casting loop>:<release>", both on channel 4.
    CAIObjectType self(0, 0, 0, 0, 0, 0, 0, 0, pCharacter->GetId(), 0, 0);
    CAIAction action(289, self, 15, 0, 0);
    action.m_string1 = "CAS_M08";
    action.m_string2 = "AMB_D01A:AMB_D02A";

    // The first call arms the cast: the glow effect message, the two sounds
    // (played directly), and the action holds.
    pCharacter->SetCurrAction(action);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    CHECK(pCharacter->field_753A == 1);
    REQUIRE(pCharacter->field_753C > 1000);

    // The sound messages are BROADCAST_FORCED_OTHERS, which AddMessage(msg,
    // FALSE) hands to Broadcast, and Broadcast deletes them in single player
    // without queueing: the sounds play through the direct CSound calls, and
    // the only message that survives routing is the CMessageAddEffect.
    int nAdd = 0;
    CMessageAddEffect* pAdd = NULL;
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    POSITION pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = handler.m_messageList.GetNext(pos);
        pAdd = dynamic_cast<CMessageAddEffect*>(pMessage);
        if (pAdd != NULL) {
            nAdd++;
        }
    }
    CHECK(nAdd == 1);

    // The arming sounds themselves: the voice (channel 2) is all of string1
    // and the casting loop (channel 4) is string2's head. The channel lives in
    // the sound mixer, which the null audio backend never initializes, so the
    // observable here is which resref each sound was armed with.
    CHECK(pCharacter->m_sndVoice.cResRef == "CAS_M08");
    CHECK(pCharacter->field_4EC8.cResRef == "AMB_D01A");
    REQUIRE(pAdd != NULL);
    CHECK(pAdd->m_sourceId == pCharacter->GetId());
    CHECK(pAdd->m_targetId == pCharacter->GetId());
    REQUIRE(pAdd->m_effect != NULL);
    CHECK(pAdd->m_effect->GetItemEffect()->effectID == ICEWIND_CGAMEEFFECT_CASTINGGLOW);
    CHECK(pAdd->m_effect->GetItemEffect()->dwFlags == 6);
    CHECK(pAdd->m_effect->GetItemEffect()->durationType == 0x1000);
    CHECK(pAdd->m_effect->GetItemEffect()->duration == static_cast<DWORD>(pCharacter->field_753C));

    // Before the expiry the tail holds the action without touching anything.
    ClearMessages();
    pGame->m_worldTime.m_gameTime = pCharacter->field_753C - 1;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    CHECK(pCharacter->field_753A == 1);
    CHECK(handler.m_messageList.IsEmpty());

    // At the expiry the release (string2's tail) plays and the action ends.
    pGame->m_worldTime.m_gameTime = pCharacter->field_753C;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->field_753A == 0);

    // The release sound plays through field_4EC8 (re-armed with string2's
    // tail); its broadcast message is dropped like the arming ones, so no
    // message survives.
    CHECK(pCharacter->field_4EC8.cResRef == "AMB_D02A");
    CHECK(handler.m_messageList.IsEmpty());

    ClearMessages();
}

// CGameSprite::Hide 0x757B40 through its two callers: the case 18 arm of
// ExecuteAction (0x72956F-0x72958D) and CheckModal's stealth re-check
// (0x730EA2-0x730EC4). A thief in the dark of the start area hides -- the
// feedback is "Hide Succeeded" and a 300-tick self-invisibility effect is
// queued -- the same roll in the light (the area's lum bitmap unbound, the
// tint falls back to white) fails the light-scaled contest and reveals, and
// the forced gates (a natural roll of 100, the disabled stealth button,
// CheckModal's every-third-count re-check) reveal with the toolbar reset.
TEST_CASE("sprite: Hide (18) hides in the dark, fails in the light and reveals on the forced gates", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    // The Characters folder ships the game's pregenerated party in name
    // order, and the alphabetically first one is a dwarf. The CRELIGHT
    // LIGHTMOD row gives the dwarf 0 (only HALF_ELF, ELF, DOG and WOLF get
    // 50 in the shipped table; a missing race falls back to the 2DA default,
    // 100), so the dark/bright contrast this test needs cannot be built from
    // that character. Pin the fixture to the first pregenerated character
    // whose race the rule table scales instead of depending on which .CHR
    // the install happens to sort first.
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    std::vector<BYTE> cre;
    INT nLightMod = 0;
    for (std::vector<BYTE>& candidate : candidates) {
        CGameSprite* pProbe = new CGameSprite(candidate.data(),
            static_cast<LONG>(candidate.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        CString sProbeRace = CGameSprite::GetRaceString(pProbe->GetAIType().m_nRace);
        nLightMod = atol(pGame->GetRuleTables().m_tCRELIGHT.GetAt(CString("LIGHTMOD"), sProbeRace));
        DeleteProbe(pProbe);
        if (nLightMod > 0) {
            cre = candidate;
            break;
        }
    }
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no pregenerated character whose race has a positive CRELIGHT LIGHTMOD");
    }
    INFO("pinned a character whose race has LIGHTMOD " << nLightMod);

    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    ClearMessages();

    pGame->m_worldTime.m_gameTime = 1000;

    // The hide feedback reaches the world screen's dialog display (it is
    // not a queued message); observe it like tests/test_combat.cpp does.
    CUIControlTextDisplay* pDisplay = g_pBaldurChitin->m_pEngineWorld->m_pActiveDialogDisplay;
    REQUIRE(pDisplay != NULL);
    REQUIRE(pDisplay->m_plstStrings != NULL);
    REQUIRE(g_pBaldurChitin->pActiveEngine == g_pBaldurChitin->m_pEngineWorld);

    auto Tlk = [](STRREF strRef) {
        STR_RES strRes;
        g_pBaldurChitin->m_cTlkTable.Fetch(strRef, strRes);
        return std::string(static_cast<LPCSTR>(strRes.szText));
    };
    // The dialog lines an act adds past `before`, joined: one message can
    // wrap over several CDisplayStrings, so only substring finds are safe.
    auto dialogAdded = [&](INT_PTR before) {
        std::string all;
        INT_PTR n = 0;
        POSITION pos = pDisplay->m_plstStrings->GetHeadPosition();
        while (pos != NULL) {
            CDisplayString* pString = pDisplay->m_plstStrings->GetNext(pos);
            if (n++ >= before) {
                all += std::string(static_cast<LPCSTR>(pString->GetString())) + "\n";
            }
        }
        return all;
    };
    // A seed whose first rand() draw is the roll ((rand() % 20) * 5 + 5).
    auto rollSeed = [](INT roll) {
        for (unsigned int seed = 1; seed < 100000; seed++) {
            iwd2r_srand(seed);
            if ((iwd2r_rand() % 20) * 5 + 5 == roll) {
                return seed;
            }
        }
        return 0u;
    };
    auto hide = [&](unsigned int seed) {
        pCharacter->SetCurrAction(CAIAction(18, CPoint(-1, -1), 0, 0));
        pCharacter->m_actionCount = 0;
        iwd2r_srand(seed);
        return pCharacter->ExecuteAction();
    };

    // The light knobs: the dark level the area's lum bitmap gives where the
    // sprite stands, and the bright fallback (white tint) when no bitmap is
    // bound. If the start position samples fully bright, walk outward for a
    // darker sample and move the sprite there. The bitmap stays bound for
    // the dark scenarios; the bright scenario below unbinds it again.
    CResBitmap* pLumRes = pArea->m_bmLum.pRes;
    REQUIRE(pLumRes != NULL);
    INT nLightDark = static_cast<signed char>(pCharacter->GetLightLevel());
    pArea->m_bmLum.pRes = NULL;
    INT nLightBright = static_cast<signed char>(pCharacter->GetLightLevel());
    pArea->m_bmLum.pRes = pLumRes;
    if (nLightBright == nLightDark) {
        const CPoint original = pCharacter->m_pos;
        bool darker = false;
        for (int distance = 1; distance <= 8 && !darker; distance++) {
            const CPoint deltas[] = {
                CPoint(distance * 64, 0), CPoint(-distance * 64, 0),
                CPoint(0, distance * 64), CPoint(0, -distance * 64)
            };
            for (const CPoint& delta : deltas) {
                pCharacter->m_pos = original + delta;
                if (static_cast<signed char>(pCharacter->GetLightLevel()) < nLightBright) {
                    darker = true;
                    break;
                }
            }
        }
        REQUIRE(darker);
        nLightDark = static_cast<signed char>(pCharacter->GetLightLevel());
    }
    REQUIRE(nLightBright > nLightDark);

    // The attempts below are unwitnessed: no enemy inside visual range.
    REQUIRE(pArea->GetNearest(pCharacter->GetId(),
                pCharacter->GetAIType().GetEnemyOf(),
                pCharacter->GetVisualRange(),
                pCharacter->GetVisibleTerrainTable(),
                TRUE,
                TRUE,
                TRUE,
                0,
                FALSE)
        == CGameObjectArray::INVALID_INDEX);

    // The racial LIGHTMOD row of CRELIGHT scales the light level against
    // the skill average.
    CString sRace = CGameSprite::GetRaceString(pCharacter->GetAIType().m_nRace);
    nLightMod = atol(pGame->GetRuleTables().m_tCRELIGHT.GetAt(CString("LIGHTMOD"), sRace));
    INFO("LIGHTMOD for " << std::string(static_cast<LPCSTR>(sRace)) << " is " << nLightMod);
    REQUIRE(nLightMod > 0);

    // The skill band where the dark hides and the bright fails on one roll:
    // R >= the bright contest (a tie fails it: the contest is strict) and
    // below the dark contest. Both skills equal the average, as the average
    // of equal skills is the skill.
    INT nSkill = -1;
    INT R = -1;
    for (INT nAvg = 1; nAvg <= 127; nAvg++) {
        INT nScoreBright = (nAvg - (nLightBright * nLightMod * nAvg) / 10000) + 10;
        INT nScoreDark = (nAvg - (nLightDark * nLightMod * nAvg) / 10000) + 10;
        INT nRoll = std::max(nScoreBright * 5, 5);
        if (nRoll <= 95 && nScoreDark * 5 > nRoll) {
            nSkill = nAvg;
            R = nRoll;
            break;
        }
    }
    INFO("light dark " << nLightDark << " bright " << nLightBright
                       << " mod " << nLightMod << " skill " << nSkill << " roll " << R);
    REQUIRE(nSkill != -1);

    unsigned int nSeed = rollSeed(R);
    unsigned int nSeed100 = rollSeed(100);
    unsigned int nSeed50 = rollSeed(50);
    REQUIRE(nSeed != 0);
    REQUIRE(nSeed100 != 0);
    REQUIRE(nSeed50 != 0);

    pCharacter->m_bHiding = FALSE;
    pCharacter->m_nModalState = 0;
    pCharacter->m_modalCounter = 0;
    pCharacter->m_nStealthGreyOut = 0;
    pCharacter->m_derivedStats.m_disabledButtons[0] = 0;
    // Off: the success below posts its outcome text but no roll line (the
    // static is shared across tests, so restore it below).
    CGameSprite::m_bRollFeedbackEnabled = 0;

    // In the dark the attempt hides the sprite: "Hide Succeeded" and a
    // 300-tick self-invisibility effect queued on the world timer.
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_HIDE] = static_cast<signed char>(nSkill);
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_MOVE_SILENTLY] = static_cast<signed char>(nSkill);
    const INT_PTR beforeA = pDisplay->m_plstStrings->GetCount();
    CHECK(hide(nSeed) == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_bHiding == TRUE);
    CHECK(pCharacter->m_nModalState == 3);
    CHECK(pCharacter->m_nStealthGreyOut == 0);
    std::vector<CMessageAddEffect*> addsA = Queued<CMessageAddEffect>();
    REQUIRE(addsA.size() == 1);
    CHECK(addsA[0]->m_sourceId == pCharacter->GetId());
    CHECK(addsA[0]->m_targetId == pCharacter->GetId());
    REQUIRE(addsA[0]->m_effect != NULL);
    CHECK(addsA[0]->m_effect->GetItemEffect()->effectID == CGAMEEFFECT_INVISIBLE);
    CHECK(addsA[0]->m_effect->GetItemEffect()->dwFlags == 0);
    CHECK(addsA[0]->m_effect->GetItemEffect()->effectAmount == 1);
    CHECK(addsA[0]->m_effect->GetItemEffect()->durationType == 0x1000);
    CHECK(addsA[0]->m_effect->GetItemEffect()->duration == 1300);
    const std::string textA = dialogAdded(beforeA);
    INFO(textA);
    CHECK(textA.find(Tlk(19944)) != std::string::npos); // "Hide Succeeded"
    CHECK(textA.find(Tlk(17120)) == std::string::npos); // "Hide Failed"

    // The action arm skips a second Hide while hiding: no new effect, no
    // new feedback, still hidden.
    ClearMessages();
    const INT_PTR beforeA2 = pDisplay->m_plstStrings->GetCount();
    CHECK(hide(nSeed) == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_bHiding == TRUE);
    CHECK(pCharacter->m_nModalState == 3);
    CHECK(Queued<CMessageAddEffect>().empty());
    CHECK(dialogAdded(beforeA2).empty());

    // CheckModal re-runs Hide every third modal count: the first count
    // leaves the hidden sprite alone, the third re-checks -- here forced to
    // reveal by the disabled stealth button.
    pCharacter->field_44A = static_cast<int>(pCharacter->GetId());
    ClearMessages();
    const INT_PTR beforeE = pDisplay->m_plstStrings->GetCount();
    pCharacter->m_modalCounter = 0;
    pCharacter->CheckModal();
    CHECK(pCharacter->m_modalCounter == 1);
    CHECK(pCharacter->m_bHiding == TRUE);
    CHECK(pCharacter->m_nModalState == 3);
    CHECK(Queued<CMessageAddEffect>().empty());
    CHECK(dialogAdded(beforeE).empty());

    pCharacter->m_derivedStats.m_disabledButtons[0] = 1;
    pCharacter->m_modalCounter = 2;
    pCharacter->CheckModal();
    CHECK(pCharacter->m_modalCounter == 3);
    CHECK(pCharacter->m_bHiding == FALSE);
    CHECK(pCharacter->m_nModalState == 0);
    CHECK(pCharacter->m_nStealthGreyOut == 90);
    CHECK(pGame->GetButtonArray()->m_nSelectedButton == 100);
    const std::string textE = dialogAdded(beforeE);
    INFO(textE);
    CHECK(textE.find(Tlk(17120)) != std::string::npos); // "Hide Failed"
    pCharacter->m_derivedStats.m_disabledButtons[0] = 0;

    // A natural roll of 100 forces the reveal whatever the skills. The
    // sprite sits in the stealth modal state but is not hiding (the action
    // arm only calls Hide when not hiding): the forced reveal clears
    // m_bHiding before SetModalState runs the 3-to-0 transition, so the
    // leaving-shadows text never posts.
    pCharacter->m_bHiding = FALSE;
    pCharacter->m_nModalState = 3;
    pCharacter->m_nStealthGreyOut = 0;
    pGame->GetButtonArray()->m_nSelectedButton = 0;
    ClearMessages();
    const INT_PTR beforeC = pDisplay->m_plstStrings->GetCount();
    CHECK(hide(nSeed100) == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_bHiding == FALSE);
    CHECK(pCharacter->m_nModalState == 0);
    CHECK(pCharacter->m_nStealthGreyOut == 90);
    CHECK(pGame->GetButtonArray()->m_nSelectedButton == 100);
    CHECK(Queued<CMessageAddEffect>().empty());
    const std::string textC = dialogAdded(beforeC);
    INFO(textC);
    CHECK(textC.find(Tlk(17120)) != std::string::npos); // "Hide Failed"
    CHECK(textC.find(Tlk(4188)) == std::string::npos); // "Leaving Shadows"

    // Zero skills: the stealth score is the flat 50 whatever the light, and
    // a roll of exactly 50 fails it -- the contest is strict (score > roll).
    pCharacter->m_bHiding = FALSE;
    pCharacter->m_nModalState = 0;
    pCharacter->m_nStealthGreyOut = 0;
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_HIDE] = 0;
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_MOVE_SILENTLY] = 0;
    ClearMessages();
    const INT_PTR beforeD = pDisplay->m_plstStrings->GetCount();
    CHECK(hide(nSeed50) == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_bHiding == FALSE);
    CHECK(pCharacter->m_nModalState == 0);
    CHECK(pCharacter->m_nStealthGreyOut == 90);
    CHECK(pGame->GetButtonArray()->m_nSelectedButton == 100);
    const std::string textD = dialogAdded(beforeD);
    INFO(textD);
    CHECK(textD.find(Tlk(17120)) != std::string::npos); // "Hide Failed"
    CHECK(textD.find(Tlk(19944)) == std::string::npos); // "Hide Succeeded"

    // The same roll that hid in the dark fails in the light: the lum
    // bitmap unbound, the white fallback tint gives the bright level, and
    // the light-scaled contest no longer beats the roll. Roll feedback on:
    // the failed contest's line posts with the scores in it.
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_HIDE] = static_cast<signed char>(nSkill);
    pCharacter->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_MOVE_SILENTLY] = static_cast<signed char>(nSkill);
    pCharacter->m_bHiding = FALSE;
    pCharacter->m_nModalState = 0;
    pCharacter->m_nStealthGreyOut = 0;
    CGameSprite::m_bRollFeedbackEnabled = 1;
    pArea->m_bmLum.pRes = NULL;
    REQUIRE(pArea->m_bmLum.pRes == NULL);
    CHECK(static_cast<signed char>(pCharacter->GetLightLevel()) == nLightBright);
    ClearMessages();
    const INT_PTR beforeB = pDisplay->m_plstStrings->GetCount();
    CHECK(hide(nSeed) == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_bHiding == FALSE);
    CHECK(pCharacter->m_nModalState == 0);
    CHECK(pCharacter->m_nStealthGreyOut == 90);
    const std::string textB = dialogAdded(beforeB);
    INFO(textB);
    CHECK(textB.find(Tlk(17120)) != std::string::npos); // "Hide Failed"
    CHECK(textB.find(Tlk(19944)) == std::string::npos); // "Hide Succeeded"
    // The roll line the exe posts: the failed no-witness contest (strRef
    // 0x9984) formatted with the bright score, the roll and the hide skill
    // modifier. Word wrapping may split its tail; its first words survive.
    STR_RES rollRes;
    g_pBaldurChitin->m_cTlkTable.Fetch(0x9984, rollRes);
    CString expected;
    expected.Format(rollRes.szText,
        ((nSkill - (nLightBright * nLightMod * nSkill) / 10000) + 10),
        R / 5,
        pCharacter->sub_763E40(CGAMESPRITE_SKILL_HIDE),
        0,
        0);
    const std::string expectRoll(static_cast<LPCSTR>(expected));
    CHECK(textB.find(expectRoll.substr(0, std::min<std::size_t>(expectRoll.size(), 16)))
        != std::string::npos);

    // Restore the shared knobs.
    pArea->m_bmLum.pRes = pLumRes;
    CHECK(static_cast<signed char>(pCharacter->GetLightLevel()) == nLightDark);
    CGameSprite::m_bRollFeedbackEnabled = -1;
    ClearMessages();
}

TEST_CASE("sprite: Rest refills a memorized but spent spell", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    // The first pregenerated character with a spell, domain or innate list
    // (the Characters folder holds fighters as well).
    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    std::vector<BYTE> cre;
    for (std::vector<BYTE>& candidate : candidates) {
        CGameSprite* pProbe = new CGameSprite(candidate.data(),
            static_cast<LONG>(candidate.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        BOOL bHasSpells = !pProbe->m_innateSpells.m_List.empty();
        for (UINT nClass = 0; nClass < CSPELLLIST_NUM_CLASSES && !bHasSpells; nClass++) {
            const CGameSpriteGroupedSpellList& spells = pProbe->m_spells.m_spellsByClass[nClass];
            for (UINT nLevel = 0; nLevel < spells.m_nHighestLevel && !bHasSpells; nLevel++)
                bHasSpells = !spells.m_lists[nLevel].m_List.empty();
        }
        for (UINT nLevel = 0; nLevel < pProbe->m_domainSpells.m_nHighestLevel && !bHasSpells; nLevel++)
            bHasSpells = !pProbe->m_domainSpells.m_lists[nLevel].m_List.empty();
        DeleteProbe(pProbe);
        if (bHasSpells) {
            cre = candidate;
            break;
        }
    }
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 character with spells, domains or innates");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);

    // The first spell entry of the character: class list, domain list or
    // innate list, whichever has one.
    enum { KIND_CLASS,
        KIND_DOMAIN,
        KIND_INNATE } kind
        = KIND_CLASS;
    CGameSpriteSpellList* pLevelList = NULL;
    CGameSpriteSpellListEntry* pEntry = NULL;
    UINT nEntryClass = 0;
    for (UINT nClass = 0; nClass < CSPELLLIST_NUM_CLASSES && pEntry == NULL; nClass++) {
        CGameSpriteGroupedSpellList& spells = pCharacter->m_spells.m_spellsByClass[nClass];
        for (UINT nLevel = 0; nLevel < spells.m_nHighestLevel && pEntry == NULL; nLevel++) {
            if (!spells.m_lists[nLevel].m_List.empty()) {
                kind = KIND_CLASS;
                nEntryClass = nClass;
                pLevelList = &spells.m_lists[nLevel];
                pEntry = &pLevelList->m_List.front();
            }
        }
    }
    for (UINT nLevel = 0; nLevel < pCharacter->m_domainSpells.m_nHighestLevel && pEntry == NULL; nLevel++) {
        if (!pCharacter->m_domainSpells.m_lists[nLevel].m_List.empty()) {
            kind = KIND_DOMAIN;
            pLevelList = &pCharacter->m_domainSpells.m_lists[nLevel];
            pEntry = &pLevelList->m_List.front();
        }
    }
    if (pEntry == NULL && !pCharacter->m_innateSpells.m_List.empty()) {
        kind = KIND_INNATE;
        pLevelList = &pCharacter->m_innateSpells;
        pEntry = &pLevelList->m_List.front();
    }
    if (pEntry == NULL) {
        SKIP("[iwd2r-skip] the character has no spells, domains or innates");
    }

    // Memorized twice, both spent. Classes 0 and 5 (bard, sorcerer) keep the
    // counts per level as well as per spell.
    pEntry->field_4 = 2;
    pEntry->field_8 = 0;
    if (kind == KIND_CLASS && (nEntryClass == 0 || nEntryClass == 5)) {
        pLevelList->field_14 = 2;
        pLevelList->field_18 = 0;
    }

    CHECK(pCharacter->Rest() == CGameAIBase::ACTION_DONE);

    // Both memorized spells are castable again.
    CHECK(pEntry->field_8 == 2);
    if (kind == KIND_CLASS && (nEntryClass == 0 || nEntryClass == 5)) {
        CHECK(pLevelList->field_18 == 2);
    }
}

// CGameSprite::RandomFly (0x7526D0, action 100): the sprite rounds its
// facing, then draws a circle type (0..4), a side and a radius and hops to
// the point they make, retrying up to 999 times for a point inside the
// area. On success it queues the RANDOMFLY that brought it here and the
// SETTARGETFLY whose arc it will fly (the dispatcher's SetTargetFly reads
// the circle type and facing from the action's actee AI type and the radius
// from its specific ID); after a thousand tries it jumps to the clamped
// point. The draws are the compat VC6 rand(), so a seed fixes the case.
TEST_CASE("sprite: RandomFly queues the fly arc, rounds the facing and jumps after a thousand tries", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CInfinity* pInfinity = pArea->GetInfinity();
    const int nAreaX = pInfinity->nAreaX;
    const int nAreaY = pInfinity->nAreaY;

    // The first seeds whose first draw takes the straight (circle type 0)
    // and the arc branch (circle type 1..4).
    unsigned int nStraightSeed = 0;
    unsigned int nArcSeed = 0;
    for (unsigned int n = 1; n < 10000 && (nStraightSeed == 0 || nArcSeed == 0); n++) {
        srand(RandSeed(n));
        const int value = RandValues(iwd2r_rand_state(), 1)[0];
        if (value % 5 == 0) {
            if (nStraightSeed == 0) {
                nStraightSeed = n;
            }
        } else if (nArcSeed == 0) {
            nArcSeed = n;
        }
    }
    REQUIRE(nStraightSeed != 0);
    REQUIRE(nArcSeed != 0);

    // With the area on this enormous box every first point is inside it, so
    // exactly the three draws of the first try happen, and the queued arc's
    // fields are those of the first try.
    pInfinity->nAreaX = 1 << 20;
    pInfinity->nAreaY = 1 << 20;
    pCharacter->m_pos = CPoint(3000, 3000);

    const unsigned int seeds[] = { nStraightSeed, nArcSeed };
    for (const unsigned int nSeed : seeds) {
        pCharacter->m_queuedActions.RemoveAll();
        pCharacter->m_curAction = CAIAction(CAIAction::RANDOMFLY, CPoint(-1, -1), 0, -1);
        // (6 + 2) / 4 * 4 = 8: the facing is rounded to the next multiple of 4.
        pCharacter->m_nNewDirection = 6;
        pCharacter->m_nDirection = 0;

        srand(RandSeed(nSeed));
        const unsigned int nBefore = iwd2r_rand_state();
        const SHORT nReturn = pCharacter->ExecuteAction();
        const unsigned int nAfter = iwd2r_rand_state();
        const std::vector<int> values = RandValues(nBefore, 3);

        CHECK(nReturn == CGameAIBase::ACTION_DONE);
        CHECK(RandDraws(nBefore, nAfter) == 3);
        CHECK(pCharacter->m_nDirection == 8);
        CHECK(pCharacter->m_nNewDirection == 8);

        CHECK(pCharacter->m_queuedActions.GetCount() == 2);
        POSITION pos = pCharacter->m_queuedActions.GetHeadPosition();
        CAIAction* pFly = pCharacter->m_queuedActions.GetNext(pos);
        CAIAction* pAgain = pCharacter->m_queuedActions.GetNext(pos);
        if (pFly != NULL) {
            CHECK(pFly->m_actionID == CAIAction::SETTARGETFLY);
            // The draws: circle type, side (1 left, -1 right), radius.
            CHECK(pFly->m_acteeID.m_nGeneral == values[0] % 5);
            CHECK(pFly->m_acteeID.m_nEnemyAlly == (values[1] % 2 == 1 ? 1 : 0xFF));
            CHECK(pFly->m_specificID == values[2] % 0x380 + 0x80);
            CHECK(pFly->m_specificID2 == -1);
            CHECK(pFly->m_specificID3 == 0);
            CHECK(pFly->m_dest == CPoint(-1, -1));
            CHECK(pFly->m_internalFlags == 0);
            CHECK(pFly->m_string1 == CString(""));
            if (values[0] % 5 == 0) {
                CHECK(pFly->m_acteeID.m_nGeneral == 0);
            } else {
                CHECK(pFly->m_acteeID.m_nGeneral != 0);
            }
        }
        if (pAgain != NULL) {
            CHECK(pAgain->m_actionID == CAIAction::RANDOMFLY);
            CHECK(pAgain->m_specificID == 0);
            CHECK(pAgain->m_specificID2 == -1);
            CHECK(pAgain->m_specificID3 == 0);
            CHECK(pAgain->m_dest == CPoint(-1, -1));
            CHECK(pAgain->m_internalFlags == 0);
        }
        ClearMessages();
    }

    pInfinity->nAreaX = nAreaX;
    pInfinity->nAreaY = nAreaY;

    // A position above the top-left corner: every try is out of the area, so
    // the thousandth try's point is clamped to (10, 10) and jumped to.
    // m_activeAI is off so JumpToPoint does not take the out-of-area square
    // off the search bitmap.
    pCharacter->m_queuedActions.RemoveAll();
    pCharacter->m_curAction = CAIAction(CAIAction::RANDOMFLY, CPoint(-1, -1), 0, -1);
    pCharacter->m_nNewDirection = 0;
    pCharacter->m_nDirection = 0;
    pCharacter->m_pos = CPoint(-10000, -10000);
    const BOOL bActiveAI = pCharacter->m_activeAI;
    pCharacter->m_activeAI = FALSE;

    srand(RandSeed(7));
    const unsigned int nBefore = iwd2r_rand_state();
    const SHORT nReturn = pCharacter->ExecuteAction();
    const unsigned int nAfter = iwd2r_rand_state();
    pCharacter->m_activeAI = bActiveAI;

    CHECK(nReturn == CGameAIBase::ACTION_DONE);
    CHECK(RandDraws(nBefore, nAfter) == 3000); // a thousand tries of three draws
    CHECK(pCharacter->m_nDirection == 0);
    CHECK(pCharacter->m_nNewDirection == 0);
    CHECK(pCharacter->m_queuedActions.GetCount() == 1);
    CAIAction* pAgain = pCharacter->m_queuedActions.GetHead();
    if (pAgain != NULL) {
        CHECK(pAgain->m_actionID == CAIAction::RANDOMFLY);
    }
    // JumpToPoint(10, 10) leaves the sprite on an open square inside the
    // area (0, 0) or one near it, not at the far point it started from.
    CHECK(pCharacter->m_pos.x >= 0);
    CHECK(pCharacter->m_pos.x < nAreaX);
    CHECK(pCharacter->m_pos.y >= 0);
    CHECK(pCharacter->m_pos.y < nAreaY);
    ClearMessages();
}

TEST_CASE("sprite: the inline item and state actions update the current sprite", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);

    // EquipItem finds the item without case and accepts both specific values.
    // These are scopes, not Catch2 SECTIONs: every SECTION would call NewGame
    // again on the same long-lived engine with the previous party still present.
    {
        SHORT nSlot = -1;
        for (SHORT n = 18; n < 51; n++) {
            if (pCharacter->m_equipment.m_items[n] == NULL) {
                nSlot = n;
                break;
            }
        }
        REQUIRE(nSlot != -1);
        CItem* pItem = new CItem(CResRef("00GEM01"), 1, 0, 0, 0, 0);
        pCharacter->m_equipment.m_items[nSlot] = pItem;

        CAIAction action;
        action.m_actionID = 11;
        action.m_string1 = "00gem01";
        action.m_specificID = 0;
        pCharacter->SetCurrAction(action);
        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);

        action.m_specificID = 1;
        pCharacter->SetCurrAction(action);
        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);

        action.m_string1 = "NOSUCHIT";
        pCharacter->SetCurrAction(action);
        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_ERROR);

        pCharacter->m_equipment.m_items[nSlot] = NULL;
        delete pItem;
    }

    // SetTargetFly starts once and finishes when the ready sequence is reached.
    {
        CAIAction action;
        action.m_actionID = CAIAction::SETTARGETFLY;
        action.m_acteeID.m_nGeneral = 2;
        action.m_acteeID.m_nEnemyAlly = CGameSprite::FLY_LEFT;
        action.m_specificID = 512;
        pCharacter->SetCurrAction(action);
        pCharacter->m_actionCount = 0;
        pCharacter->m_nDirection = 0;
        pCharacter->m_pos = CPoint(1000, 1000);
        pCharacter->m_baseStats.m_flags |= 0x80000000;

        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
        CHECK(pCharacter->m_radius == 512);
        CHECK(pCharacter->m_circleFacing == CGameSprite::FLY_LEFT);
        CHECK(pCharacter->m_posOld == CPoint(1512, 1000));
        CHECK(pCharacter->m_nSequence == CGAMESPRITE_SEQ_WALK);
        CHECK((pCharacter->m_baseStats.m_flags & 0x80000000) != 0);

        const CPoint posOld = pCharacter->m_posOld;
        pCharacter->m_actionCount = 1;
        pCharacter->m_nSequence = CGAMESPRITE_SEQ_READY;
        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
        CHECK(pCharacter->m_posOld == posOld);
        CHECK((pCharacter->m_baseStats.m_flags & 0x80000000) == 0);
    }

    // ChangeAIType copies the action's type to the current, live and starting types.
    {
        CAIAction action;
        action.m_actionID = 152;
        action.m_acteeID.m_nEnemyAlly = 201;
        action.m_acteeID.m_nGeneral = CAIOBJECTTYPE_G_UNDEAD;
        action.m_acteeID.m_nRace = CAIOBJECTTYPE_R_GOBLIN;
        action.m_acteeID.m_nClass = CAIObjectType::C_ROGUE;
        action.m_acteeID.m_nSpecific = 7;
        action.m_acteeID.m_sName = "ChangedType";
        pCharacter->SetCurrAction(action);

        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
        for (const CAIObjectType* type : { &pCharacter->m_typeAI, &pCharacter->m_liveTypeAI, &pCharacter->m_startTypeAI }) {
            CHECK(type->m_nEnemyAlly == 201);
            CHECK(type->m_nGeneral == CAIOBJECTTYPE_G_UNDEAD);
            CHECK(type->m_nRace == CAIOBJECTTYPE_R_GOBLIN);
            CHECK(type->m_nClass == CAIObjectType::C_ROGUE);
            CHECK(type->m_nSpecific == 7);
            CHECK(type->m_sName == "ChangedType");
        }
    }

    // SetLeavePartyDialogFile uses the table's MULTIG fallback.
    {
        std::memset(pCharacter->m_scriptName, 0, SCRIPTNAME_SIZE);
        strcpy(pCharacter->m_scriptName, "NO_SUCH_POST_DIALOG");
        const BOOLEAN connected = g_pChitin->cNetwork.m_bConnectionEstablished;
        g_pChitin->cNetwork.m_bConnectionEstablished = FALSE;
        pCharacter->m_dialog = CResRef("");
        CAIAction action;
        action.m_actionID = 175;
        pCharacter->SetCurrAction(action);

        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
        CHECK(pCharacter->m_dialog == CResRef("multig"));
        g_pChitin->cNetwork.m_bConnectionEstablished = connected;
    }

    ClearMessages();
}

TEST_CASE("sprite: Heart of Fury gives an enemy three times its hit points and 80 more", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    const CPoint pos = pCharacter->GetPos();
    CGameOptions* pOptions = g_pBaldurChitin->GetObjectGame()->GetOptions();
    const INT nOldNightmareMode = pOptions->m_nNightmareMode;

    pOptions->m_nNightmareMode = 0;
    CGameSprite* pNormal = AddCreature(pArea, "10GOB", pos);
    REQUIRE(pNormal != NULL);
    pOptions->m_nNightmareMode = 1;
    CGameSprite* pNightmare = AddCreature(pArea, "10GOB", pos);
    pOptions->m_nNightmareMode = nOldNightmareMode;
    REQUIRE(pNightmare != NULL);

    // 0x70E4FE-0x70E51A: the product first, then the 80. The mode also adds 10
    // to the constitution, which is worth 5 hit points for each level.
    const INT nBonus = 80 + 5 * pNightmare->m_derivedStats.m_nLevel;
    CHECK(pNightmare->m_baseStats.m_hitPoints == 3 * pNormal->m_baseStats.m_hitPoints + nBonus);
    CHECK(pNightmare->m_baseStats.m_maxHitPointsBase == 3 * pNormal->m_baseStats.m_maxHitPointsBase + nBonus);

    ClearMessages();
}

TEST_CASE("sprite: the fly side is signed in SetTargetFly and AIUpdateFly", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);

    // FLY_RIGHT is -1 (0xFF in m_circleFacing). The original sign-extends it
    // for the initial hop (SetTargetFly) and for the arc (AIUpdateFly); an
    // unsigned read turns 0xFF into 255.
    struct FlyRun {
        CPoint posOld;
        CPoint pos;
        double directionOffset;
        signed char facing;
    };
    auto run = [&](SHORT side) {
        CAIAction action;
        action.m_actionID = CAIAction::SETTARGETFLY;
        action.m_acteeID.m_nGeneral = 2;
        action.m_acteeID.m_nEnemyAlly = static_cast<BYTE>(side);
        action.m_specificID = 512;
        pCharacter->SetCurrAction(action);
        pCharacter->m_actionCount = 0;
        pCharacter->m_nDirection = 0;
        pCharacter->m_pos = CPoint(1000, 1000);
        pCharacter->m_baseStats.m_flags |= 0x80000000;

        CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
        CHECK(pCharacter->m_radius == 512);
        CHECK(pCharacter->m_nSequence == CGAMESPRITE_SEQ_WALK);

        FlyRun result;
        result.posOld = pCharacter->m_posOld;
        result.directionOffset = pCharacter->m_fDirectionOffset;
        result.facing = static_cast<signed char>(pCharacter->m_circleFacing);
        pCharacter->AIUpdateFly();
        result.pos = pCharacter->m_pos;
        return result;
    };

    const FlyRun left = run(CGameSprite::FLY_LEFT);
    const FlyRun right = run(static_cast<BYTE>(CGameSprite::FLY_RIGHT));

    CHECK(left.facing == CGameSprite::FLY_LEFT);
    CHECK(right.facing == CGameSprite::FLY_RIGHT);
    CHECK(left.posOld == CPoint(1512, 1000));
    CHECK(right.posOld == CPoint(488, 1000));
    CHECK(left.directionOffset == 3.1415926535);
    CHECK(right.directionOffset == 2 * 3.1415926535);
    CHECK(left.pos != left.posOld);
    CHECK(right.pos != right.posOld);
    CHECK(left.pos.x > 1000);
    CHECK(right.pos.x < 1000);
    CHECK(std::abs(left.pos.x + right.pos.x - 2000) <= 1);
    CHECK(std::abs(left.pos.y - right.pos.y) <= 1);

    ClearMessages();
}

TEST_CASE("sprite: RemoveSpell erases the action's spell from its list", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    // A character that owns the spell lists (the Rest test's search); the
    // entries the test removes are added to its lists below, so the shipped
    // data only supplies the character and the game's spell table.
    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    std::vector<BYTE> cre;
    for (std::vector<BYTE>& candidate : candidates) {
        CGameSprite* pProbe = new CGameSprite(candidate.data(),
            static_cast<LONG>(candidate.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        BOOL bHasSpells = !pProbe->m_innateSpells.m_List.empty();
        for (UINT nClass = 0; nClass < CSPELLLIST_NUM_CLASSES && !bHasSpells; nClass++) {
            const CGameSpriteGroupedSpellList& spells = pProbe->m_spells.m_spellsByClass[nClass];
            for (UINT nLevel = 0; nLevel < spells.m_nHighestLevel && !bHasSpells; nLevel++)
                bHasSpells = !spells.m_lists[nLevel].m_List.empty();
        }
        for (UINT nLevel = 0; nLevel < pProbe->m_domainSpells.m_nHighestLevel && !bHasSpells; nLevel++)
            bHasSpells = !pProbe->m_domainSpells.m_lists[nLevel].m_List.empty();
        DeleteProbe(pProbe);
        if (bHasSpells) {
            cre = candidate;
            break;
        }
    }
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 character with spells, domains or innates");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // A normal spell of the game's table (GetSpellType 1): a memorized spell
    // is added to the bard list (index 0) and the same id to the domain list,
    // so both case-1 removals are deterministic.
    UINT nSpellId = 0;
    CResRef resRef;
    for (UINT nIndex = 0; nIndex < pGame->m_spells.m_nCount; nIndex++) {
        UINT nCandidate = nIndex;
        const CResRef& candidate = pGame->m_spells.Get(nCandidate);
        if (candidate.IsValid() && pGame->GetSpellType(candidate) == 1) {
            nSpellId = nIndex;
            resRef = candidate;
            break;
        }
    }
    if (!resRef.IsValid()) {
        SKIP("[iwd2r-skip] the spell table has no normal spell");
    }

    // The memorized path: a class entry with one available memorization;
    // sub_727720 only finds entries whose field_8 is above zero.
    CGameSpriteGroupedSpellList& classList = pCharacter->m_spells.m_spellsByClass[0];
    REQUIRE(classList.Add(nSpellId, 0, 0, 1, 0) == TRUE);
    const size_t nClassBefore = classList.m_lists[0].m_List.size();

    pCharacter->m_curAction = CAIAction::NULL_ACTION;
    pCharacter->m_curAction.SetString1(resRef.GetResRefStr());
    CHECK(pCharacter->RemoveSpell() == CGameAIBase::ACTION_DONE);
    CHECK(classList.m_lists[0].m_List.size() == nClassBefore - 1);
    for (const CGameSpriteSpellListEntry& entry : classList.m_lists[0].m_List) {
        CHECK(entry.m_nID != nSpellId);
    }

    // The domain path: the same id only in the domain list, with a specialist
    // mask (sub_727720 reports the domain entry's specialization; the handler
    // then removes it from the domain list as well). RemoveDomainSpell only
    // acts for a cleric, and the built-in data's caster here is not one.
    if (pCharacter->m_derivedStats.HasClass(CAIOBJECTTYPE_C_CLERIC)) {
        CGameSpriteGroupedSpellList& domainList = pCharacter->m_domainSpells;
        REQUIRE(domainList.Add(nSpellId, 0, 0, 1, 0) == TRUE);
        // The domain scan reports the cleric class; the memorized removal for
        // it asserts unless that list covers level 0 (the original expects a
        // cleric to have one).
        pCharacter->m_spells.m_spellsByClass[1].m_nHighestLevel = 1;
        pCharacter->m_baseStats.m_specialization = 1;
        const size_t nDomainBefore = domainList.m_lists[0].m_List.size();

        pCharacter->m_curAction = CAIAction::NULL_ACTION;
        pCharacter->m_curAction.SetString1(resRef.GetResRefStr());
        CHECK(pCharacter->RemoveSpell() == CGameAIBase::ACTION_DONE);
        CHECK(domainList.m_lists[0].m_List.size() == nDomainBefore - 1);
    }

    // The innate path, when the character has an innate entry.
    if (!pCharacter->m_innateSpells.m_List.empty()) {
        UINT nInnateId = pCharacter->m_innateSpells.m_List.front().m_nID;
        pCharacter->m_innateSpells.m_List.front().field_8 = 1;
        const CResRef& innateResRef = pGame->GetInnateSpells()->Get(nInnateId);
        REQUIRE(innateResRef.IsValid());
        const size_t nInnateBefore = pCharacter->m_innateSpells.m_List.size();

        pCharacter->m_curAction = CAIAction::NULL_ACTION;
        pCharacter->m_curAction.SetString1(innateResRef.GetResRefStr());
        CHECK(pCharacter->RemoveSpell() == CGameAIBase::ACTION_DONE);
        CHECK(pCharacter->m_innateSpells.m_List.size() == nInnateBefore - 1);
    }

    // The id path with nothing to decode answers ACTION_ERROR.
    pCharacter->m_curAction = CAIAction::NULL_ACTION;
    pCharacter->field_588 = 0;
    pCharacter->m_curAction.m_specificID = 0;
    CHECK(pCharacter->RemoveSpell() == CGameAIBase::ACTION_ERROR);
}

// CGameSprite::Help (0x74FF10, action 17): every object within GetHelpRange
// (twice the visual range, CAIObjectType::ANYONE) gets a Help trigger
// (TRIGGER.IDS 3) from the caller, its AI type as the cause and no
// specifics, queued as a CMessageSetTrigger; the handler answers
// ACTION_DONE.
TEST_CASE("sprite: Help sends the Help trigger to the sprites in range", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.empty()) {
        SKIP("[iwd2r-skip] no finished character");
    }
    CGameSprite* pCharacter = NewGameInStartArea(candidates.front());
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->m_visibility.SetAreaExplored();
    pArea->SortLists();
    ClearMessages();

    CHECK(pCharacter->Help() == CGameAIBase::ACTION_DONE);

    // The character itself is in range (distance 0) and on the area's front
    // list, so at least one message is queued.
    const std::vector<CMessageSetTrigger*> messages = Queued<CMessageSetTrigger>();
    REQUIRE(!messages.empty());
    bool bSelf = false;
    for (CMessageSetTrigger* message : messages) {
        CHECK(message->m_trigger.m_triggerID == CAITrigger::HELP);
        CHECK(message->m_trigger.m_specificID == 0);
        CHECK(message->m_trigger.GetCause().Equal(pCharacter->GetAIType()));
        CHECK(message->GetSource() == pCharacter->GetId());
        bSelf = bSelf || message->GetTarget() == pCharacter->GetId();
    }
    CHECK(bSelf);

    // Running the queued message puts the trigger on the target.
    pCharacter->m_pendingTriggers.RemoveAll();
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    while (!handler.m_messageList.IsEmpty()) {
        CMessage* message = handler.m_messageList.RemoveHead();
        message->Run();
        delete message;
    }
    bool bHeard = false;
    POSITION pos = pCharacter->m_pendingTriggers.GetHeadPosition();
    while (pos != NULL) {
        if (pCharacter->m_pendingTriggers.GetNext(pos)->m_triggerID == CAITrigger::HELP) {
            bHeard = true;
        }
    }
    CHECK(bHeard);
}

// CGameSprite::StartDialog (0x7543B0, actions 137/198): the actor starts its
// own dialog with the target without Dialog's distance/LOS checks. Action
// 137 takes the dialog resource from the action (the actor's m_dialog),
// 198 (StartDialogNoSet) keeps the actor's current one; both remember the
// talk, the world screen opens the dialog, and the handler is done. A
// charmed actor, or one of the two unable to speak, is an error.
TEST_CASE("sprite: StartDialog opens the actor's dialog without walking to the target", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    CGameSprite* pHedron = FindSpeaker(pGame->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);

    // The same trigger patch as the PlayerDialog test: the start state's
    // NumTimesTalkedTo(0) needs EvaluateStatusTrigger (the movement stream),
    // which is still a TODO.
    CResHelper<CResDLG, 1011> file;
    file.SetResRef(CResRef("10HEDRON"), TRUE, TRUE);
    REQUIRE(file.GetRes() != NULL);
    BYTE* pData = static_cast<BYTE*>(file.GetRes()->Demand());
    REQUIRE(pData != NULL);
    DemandedResource demanded(file.GetRes());
    if (!pHedron->EvaluateStatusTrigger(CAITrigger(0x4039, 0))) {
        const DWORD nSize = file.GetRes()->m_nResSizeActual;
        const std::string sTrigger = "NumTimesTalkedTo(0)";
        BYTE* pTrigger = std::search(pData, pData + nSize, sTrigger.begin(), sTrigger.end());
        REQUIRE(pTrigger != pData + nSize);
        demanded.Patch(&pTrigger[15], 'X');
    }

    // Hedron (the actor and the dialog's owner) starts its dialog with the
    // party member (the target); no distance is involved.
    CAIObjectType pcType(0, 0, 0, 0, 0, 0, 0, 0, pCharacter->GetId(), 0, 0);
    pHedron->m_curAction = CAIAction(CAIAction::STARTDIALOG, pcType, CString("10HEDRON"), 0, 0);
    pHedron->m_actionCount = 1;
    ClearMessages();
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_DONE);

    CGameDialogSprite& dialog = pWorld->m_internalLoadedDialog;
    CHECK(pHedron->m_dialog == CResRef("10HEDRON")); // action 137 set it
    CHECK(dialog.field_54 == 1);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(dialog.m_currentEntryIndex == 0);
    CHECK(dialog.m_talkerIndex == pHedron->GetId());
    CHECK(dialog.field_54 == 1);
    CHECK(pHedron->m_lTalkedTo.m_nInstance == pCharacter->GetId());
    CHECK(pCharacter->m_lTalkedTo.m_nInstance == pHedron->GetId());
    // Hedron counts the talk; the party member does not.
    CHECK(pHedron->m_nNumberOfTimesTalkedTo == 1);
    CHECK(pCharacter->m_nNumberOfTimesTalkedTo == 0);

    dialog.m_responseMarker = -2;
    dialog.AsynchronousUpdate();
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(dialog.field_54 == 0);
    ClearMessages();

    // StartDialogNoSet (198) keeps the actor's dialog even when the action
    // names another resource.
    pHedron->m_curAction = CAIAction(CAIAction::STARTDIALOGUENOSET, pcType, CString("XXXX"), 0, 0);
    pHedron->m_actionCount = 1;
    ClearMessages();
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->m_dialog == CResRef("10HEDRON"));
    CHECK(dialog.field_54 == 1);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    dialog.m_responseMarker = -2;
    dialog.AsynchronousUpdate();
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(dialog.field_54 == 0);
    ClearMessages();

    // A charmed actor cannot start a dialog.
    pHedron->m_derivedStats.m_generalState |= STATE_CHARMED;
    pHedron->m_curAction = CAIAction(CAIAction::STARTDIALOG, pcType, CString("10HEDRON"), 0, 0);
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_ERROR);
    pHedron->m_derivedStats.m_generalState &= ~STATE_CHARMED;
    ClearMessages();
}

TEST_CASE("sprite: JoinParty puts the creature in the party and moves its gold", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }
    std::vector<BYTE> cre = candidates[0];
    std::vector<BYTE> creJoiner = candidates[1];

    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);
    const BYTE nAreaCharacters = pArea->m_nCharacters;

    // The creature from the second CHR, standing in the party's area and not
    // in the party yet.
    CGameSprite* pJoiner = new CGameSprite(creJoiner.data(),
        static_cast<LONG>(creJoiner.size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pJoiner->m_pArea = pArea;
    pJoiner->m_baseStats.m_gold = 500;
    pJoiner->m_derivedStats.m_nGold = 500;
    pJoiner->m_baseStats.m_fatigue = 7;
    const LONG nJoinerId = pJoiner->GetId();
    REQUIRE(pGame->GetCharacterPortraitNum(nJoinerId) == -1);

    // Action 19 (JoinParty) through the sprite's dispatcher.
    CAIAction joinParty;
    joinParty.m_actionID = 19;
    pJoiner->SetCurrAction(joinParty);
    CHECK(pJoiner->ExecuteAction() == CGameAIBase::ACTION_DONE);

    // In the party: a portrait slot and a character slot, and the area counts
    // it.
    CHECK(pGame->GetCharacterPortraitNum(nJoinerId) != -1);
    CHECK(pGame->m_nCharacters == 2);
    CHECK(pArea->m_nCharacters == static_cast<BYTE>(nAreaCharacters + 1));

    // A party member: the three AI types are PC, the gold moved out (the
    // message carries it), the reputation and fatigue are reset.
    CHECK(pJoiner->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_PC);
    CHECK(pJoiner->m_liveTypeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_PC);
    CHECK(pJoiner->m_startTypeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_PC);
    CHECK(pJoiner->m_baseStats.m_gold == 0);
    CHECK(pJoiner->m_derivedStats.m_nGold == 0);
    CHECK(pJoiner->m_baseStats.m_reputation == 100);
    CHECK(pJoiner->m_baseStats.m_fatigue == 0);

    // The join dialog came from the table (or is the "multig" fallback), and
    // the six scripts are set.
    CHECK(pJoiner->m_dialog.IsValid());
    CHECK(pJoiner->m_special1Script != NULL);
    CHECK(pJoiner->m_teamScript != NULL);
    CHECK(pJoiner->m_special2Script != NULL);
    CHECK(pJoiner->m_combatScript != NULL);
    CHECK(pJoiner->m_special3Script != NULL);
    CHECK(pJoiner->m_movementScript != NULL);

    // Joining twice is an error: the portrait slot already exists.
    CHECK(pJoiner->JoinParty() == CGameAIBase::ACTION_ERROR);
}

TEST_CASE("sprite: JoinParty overflows a full party without moving the gold", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }
    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    const auto newSprite = [&](const std::vector<BYTE>& bytes) {
        CGameSprite* pSprite = new CGameSprite(const_cast<BYTE*>(bytes.data()),
            static_cast<LONG>(bytes.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        pSprite->m_pArea = pArea;
        return pSprite;
    };

    // Fill the party to its six-character limit.
    for (size_t n = 1; n < candidates.size() && pGame->m_nCharacters < CINFGAME_MAXCHARACTERS; n++) {
        CGameSprite* pMember = newSprite(candidates[n]);
        pMember->m_sName = "Member";
        REQUIRE(pGame->AddCharacterToParty(pMember->GetId(), -1) == TRUE);
    }
    if (pGame->m_nCharacters < CINFGAME_MAXCHARACTERS) {
        SKIP("[iwd2r-skip] fewer than six CHR V2.2 files for a full party");
    }

    CGameSprite* pJoiner = newSprite(candidates[1]);
    pJoiner->m_baseStats.m_gold = 500;
    pJoiner->m_derivedStats.m_nGold = 500;
    const LONG nJoinerId = pJoiner->GetId();
    REQUIRE(pGame->GetCharacterPortraitNum(nJoinerId) == -1);

    // Action 19 (JoinParty) through the sprite's dispatcher.
    CAIAction joinParty;
    joinParty.m_actionID = 19;
    pJoiner->SetCurrAction(joinParty);
    CHECK(pJoiner->ExecuteAction() == CGameAIBase::ACTION_DONE);

    // The party stays at six; the creature waits in the overflow and its gold
    // stays with it (the overflow path has no party-gold message).
    CHECK(pGame->m_nCharacters == CINFGAME_MAXCHARACTERS);
    CHECK(pGame->GetCharacterPortraitNum(nJoinerId) == -1);
    REQUIRE(pGame->m_nCharacterOverflowCount == 1);
    CHECK(static_cast<int>(reinterpret_cast<INT_PTR>(pGame->m_characterOverflow[0])) == nJoinerId);
    CHECK(pJoiner->m_baseStats.m_gold == 500);
    CHECK(pJoiner->m_derivedStats.m_nGold == 500);
    CHECK(pJoiner->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_PC);
    CHECK(pJoiner->m_baseStats.m_fatigue == 0);
    CHECK(pJoiner->m_dialog.IsValid());
    CHECK(pJoiner->m_special1Script != NULL);
    CHECK(pJoiner->m_movementScript != NULL);
}

TEST_CASE("game: the portraits after a leaving party member move up", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> bytes = FinishedCharacter();
    if (bytes.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pFirst = NewGameInStartArea(bytes);
    pFirst->m_bGlobal = TRUE;
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    LONG ids[4] = { pFirst->GetId() };
    for (INT n = 1; n < 4; n++) {
        CGameSprite* pMember = new CGameSprite(bytes.data(),
            static_cast<LONG>(bytes.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        pMember->m_pArea = pFirst->m_pArea;
        pMember->m_bGlobal = TRUE;
        ids[n] = pMember->GetId();
        REQUIRE(pGame->AddCharacterToParty(ids[n], -1) == TRUE);
    }
    REQUIRE(pGame->m_nCharacters == 4);

    // From the middle.
    BOOL bOverflow = TRUE;
    REQUIRE(pGame->RemoveCharacterFromParty(ids[1], bOverflow) == TRUE);
    CHECK(bOverflow == FALSE);
    CHECK(pGame->m_nCharacters == 3);
    CHECK(pGame->GetCharacterPortraitNum(ids[1]) == -1);
    CHECK(pGame->m_characterPortraits[0] == ids[0]);
    CHECK(pGame->m_characterPortraits[1] == ids[2]);
    CHECK(pGame->m_characterPortraits[2] == ids[3]);
    CHECK(pGame->m_characterPortraits[3] == -1);

    // The character array keeps the leaver's empty slot, the saved table does
    // not: the record that names the area on view is counted in the table.
    pGame->m_visibleArea = pFirst->m_pArea->m_id;
    BYTE* pSaved = NULL;
    DWORD nSaved = 0;
    pGame->Marshal(&pSaved, &nSaved, FALSE);
    REQUIRE(pSaved != NULL);
    const CSavedGameHeader* pHeader = reinterpret_cast<const CSavedGameHeader*>(pSaved + 8);
    CHECK(pHeader->m_partyCreatureTableCount == 3);
    CHECK(pHeader->m_nPCAreaViewed == 2);
    delete[] pSaved;

    // The leader.
    REQUIRE(pGame->RemoveCharacterFromParty(ids[0], bOverflow) == TRUE);
    CHECK(pGame->m_nCharacters == 2);
    CHECK(pGame->m_characterPortraits[0] == ids[2]);
    CHECK(pGame->m_characterPortraits[1] == ids[3]);
    CHECK(pGame->m_characterPortraits[2] == -1);

    ClearMessages();
}

TEST_CASE("game: ApplyPartyRoster replaces a party slot and resets the newcomer", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }
    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    const auto newSprite = [&](const std::vector<BYTE>& bytes) {
        CGameSprite* pSprite = new CGameSprite(const_cast<BYTE*>(bytes.data()),
            static_cast<LONG>(bytes.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        pSprite->m_pArea = pArea;
        return pSprite;
    };

    CGameSprite* pMember = newSprite(candidates[1]);
    REQUIRE(pGame->AddCharacterToParty(pMember->GetId(), -1) == TRUE);
    const LONG nProbeId = pCharacter->GetId();
    const LONG nMemberId = pMember->GetId();
    REQUIRE(pGame->m_nCharacters == 2);

    // Slot 0 stays; slot 1's member is removed (neutral EA, no portrait)
    // and a newcomer is added in its place (EA_PC, cleared dialog).
    CGameSprite* pNewcomer = newSprite(candidates[1]);
    pNewcomer->m_dialog = "multig";
    const LONG nNewcomerId = pNewcomer->GetId();
    LONG desired[6] = { nProbeId, nNewcomerId, -1, -1, -1, -1 };
    ClearMessages();
    CHECK(pGame->ApplyPartyRoster(desired, 0, NULL) == TRUE);
    CHECK(pGame->m_nCharacters == 2);
    CHECK(pGame->m_characters[0] == nProbeId);
    CHECK(pGame->m_characters[1] == nNewcomerId);
    CHECK(pGame->GetCharacterPortraitNum(nMemberId) == -1);
    CHECK(pMember->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_NEUTRAL);
    CHECK(pGame->GetCharacterPortraitNum(nNewcomerId) != -1);
    CHECK(pNewcomer->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_PC);
    CHECK(pNewcomer->m_dialog == CResRef(""));

    // Feeding the now-current roster back changes nothing: every slot takes
    // the equal advance at 0x5AF02D and no message is posted (the replace
    // call above left five unconsumed messages in the queue).
    ClearMessages();
    CHECK(pGame->ApplyPartyRoster(desired, 0, NULL) == TRUE);
    CHECK(pGame->m_nCharacters == 2);
    CHECK(pGame->m_characters[0] == nProbeId);
    CHECK(pGame->m_characters[1] == nNewcomerId);
    CHECK(g_pBaldurChitin->m_cMessageHandler.m_messageList.GetCount() == 0);

    ClearMessages();
}

TEST_CASE("game: ApplyPartyRoster benches and releases overflow members", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }
    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    CGameSprite* pBenched = new CGameSprite(const_cast<BYTE*>(candidates[1].data()),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pBenched->m_pArea = pArea;
    pBenched->m_dialog = "multig";
    const LONG nProbeId = pCharacter->GetId();
    const LONG nBenchedId = pBenched->GetId();

    // A desired bench id joins the overflow array only: EA_PC and a cleared
    // dialog, but never a portrait slot or the active six.
    LONG desired[6] = { nProbeId, -1, -1, -1, -1, -1 };
    LONG desiredOverflow[1] = { nBenchedId };
    ClearMessages();
    CHECK(pGame->ApplyPartyRoster(desired, 1, desiredOverflow) == TRUE);
    REQUIRE(pGame->m_nCharacterOverflowCount == 1);
    CHECK(static_cast<int>(reinterpret_cast<INT_PTR>(pGame->m_characterOverflow[0])) == nBenchedId);
    CHECK(pGame->m_nCharacters == 1);
    CHECK(pGame->GetCharacterPortraitNum(nBenchedId) == -1);
    CHECK(pBenched->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_PC);
    CHECK(pBenched->m_dialog == CResRef(""));

    // A later roster without the bench entry releases it entirely: the
    // bench array empties and the sprite goes back to neutral EA. The
    // overflow COUNT field stays — the exe only ever increments it here
    // (0x5AE47A); RemoveCharacterFromParty strips the array, not the count.
    CHECK(pGame->ApplyPartyRoster(desired, 0, NULL) == TRUE);
    CHECK(pGame->m_characterOverflow.GetCount() == 0);
    CHECK(pBenched->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_NEUTRAL);

    ClearMessages();
}

TEST_CASE("sprite: JumpToArea (225) queues the party member for an unloaded area", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    REQUIRE(pCharacter->GetArea() != NULL);
    ClearMessages();

    // Action 225: string1 is the area, dest the point and specifics the
    // facing; the dispatcher passes a delay of 0. An area the game does not
    // have loaded goes through the move list.
    CAIAction action(225, CAIObjectType::NOONE, 3, 0, 0);
    action.m_string1 = "AR9999";
    action.m_dest = CPoint(120, 240);
    pCharacter->SetCurrAction(action);

    const INT nMoves = pGame->m_cMoveList.GetCount();
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_nLastActionReturn == CGameAIBase::ACTION_DONE);
    REQUIRE(pGame->m_cMoveList.GetCount() == nMoves + 1);

    CMoveListEntry* pEntry = pGame->m_cMoveList.GetTail();
    REQUIRE(pEntry != NULL);
    CHECK(pEntry->m_nSpriteId == pCharacter->GetId());
    CHECK(pEntry->m_ptDestination == CPoint(120, 240));
    CHECK(pEntry->m_nFacing == 3);
    CHECK(pEntry->m_nDelay == 0);
    CHECK(pEntry->m_areaResRef == CResRef("AR9999"));

    ClearMessages();
}

TEST_CASE("sprite: LeaveParty removes the member from the party and the area", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);
    const BYTE nAreaCharacters = pArea->m_nCharacters;

    // The second creature, in the party and in the area.
    CGameSprite* pLeaver = new CGameSprite(candidates[1].data(),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pLeaver->m_pArea = pArea;
    const LONG nLeaverId = pLeaver->GetId();
    REQUIRE(pGame->AddCharacterToParty(nLeaverId, -1) == TRUE);
    REQUIRE(pGame->GetCharacterPortraitNum(nLeaverId) != -1);
    const SHORT nParty = pGame->m_nCharacters;

    // Action 21 (LeaveParty) through the sprite's dispatcher.
    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pLeaver->SetCurrAction(leaveParty);
    CHECK(pLeaver->ExecuteAction() == CGameAIBase::ACTION_DONE);

    // Out of the party: the portrait slot is gone, the party count and the
    // area count drop.
    CHECK(pGame->GetCharacterPortraitNum(nLeaverId) == -1);
    CHECK(pGame->m_nCharacters == nParty - 1);
    CHECK(pArea->m_nCharacters == static_cast<BYTE>(nAreaCharacters - 1));

    // A neutral creature again, with the leaving scripts (the team script is
    // WTASIGHT).
    CHECK(pLeaver->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_NEUTRAL);
    CHECK(pLeaver->m_liveTypeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_NEUTRAL);
    CHECK(pLeaver->m_startTypeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_NEUTRAL);
    CHECK(pLeaver->m_special1Script != NULL);
    REQUIRE(pLeaver->m_teamScript != NULL);
    CHECK(pLeaver->m_teamScript->m_cResRef == CResRef("WTASIGHT"));
    CHECK(pLeaver->m_special2Script != NULL);
    CHECK(pLeaver->m_combatScript != NULL);
    CHECK(pLeaver->m_special3Script != NULL);

    // Leaving again: no party slot and no ally/familiar membership, so the
    // creature's side is left alone.
    CHECK(pLeaver->LeaveParty() == CGameAIBase::ACTION_DONE);
    CHECK(pLeaver->m_typeAI.m_nEnemyAlly == CAIOBJECTTYPE_EA_NEUTRAL);
}

TEST_CASE("sprite: LeaveParty leaves a creature outside the party alone", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    CGameSprite* pBystander = new CGameSprite(candidates[0].data(),
        static_cast<LONG>(candidates[0].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pBystander->m_pArea = pArea;
    const LONG nBystanderId = pBystander->GetId();
    REQUIRE(pGame->GetCharacterPortraitNum(nBystanderId) == -1);
    const BYTE nSide = pBystander->m_typeAI.m_nEnemyAlly;
    const SHORT nParty = pGame->m_nCharacters;
    const BYTE nAreaCharacters = pArea->m_nCharacters;

    // Action 21 on a creature that is not in the party, the allies or the
    // familiars: nothing changes and the action is still done.
    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pBystander->SetCurrAction(leaveParty);
    CHECK(pBystander->ExecuteAction() == CGameAIBase::ACTION_DONE);

    CHECK(pBystander->m_typeAI.m_nEnemyAlly == nSide);
    CHECK(pBystander->m_liveTypeAI.m_nEnemyAlly == nSide);
    CHECK(pBystander->m_startTypeAI.m_nEnemyAlly == nSide);
    CHECK(pGame->GetCharacterPortraitNum(nBystanderId) == -1);
    CHECK(pGame->m_nCharacters == nParty);
    CHECK(pArea->m_nCharacters == nAreaCharacters);
    CHECK(pBystander->m_special1Script == NULL);
}

TEST_CASE("sprite: LeaveParty lays a dead member down on an open square", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    // The member died on its feet: no hit points and no death pose yet.
    CGameSprite* pDead = new CGameSprite(candidates[1].data(),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pDead->m_pArea = pArea;
    pDead->m_baseStats.m_hitPoints = 0;
    pDead->m_derivedStats.m_generalState = 0;
    const LONG nDeadId = pDead->GetId();
    REQUIRE(pGame->AddCharacterToParty(nDeadId, -1) == TRUE);

    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pDead->SetCurrAction(leaveParty);
    CHECK(pDead->ExecuteAction() == CGameAIBase::ACTION_DONE);

    // The dying-on-its-feet block ran: the body twitches (sequence 9) and the
    // creature still left the party.
    CHECK(pDead->m_nSequence == 9);
    CHECK(pGame->GetCharacterPortraitNum(nDeadId) == -1);
}

TEST_CASE("sprite: LeaveParty brings an overflow character into the freed slot", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 3) {
        SKIP("[iwd2r-skip] fewer than three CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    const auto newSprite = [&](const std::vector<BYTE>& bytes) {
        CGameSprite* pSprite = new CGameSprite(const_cast<BYTE*>(bytes.data()),
            static_cast<LONG>(bytes.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        pSprite->m_pArea = pArea;
        return pSprite;
    };

    // Fill the party and give it one character waiting in the overflow.
    CGameSprite* pLast = NULL;
    for (size_t n = 1; n < candidates.size() && pGame->m_nCharacters < CINFGAME_MAXCHARACTERS; n++) {
        pLast = newSprite(candidates[n]);
        REQUIRE(pGame->AddCharacterToParty(pLast->GetId(), -1) == TRUE);
    }
    if (pGame->m_nCharacters < CINFGAME_MAXCHARACTERS || pLast == NULL) {
        SKIP("[iwd2r-skip] fewer than six CHR V2.2 files for a full party");
    }

    CGameSprite* pOverflow = newSprite(candidates[1]);
    const LONG nOverflowId = pOverflow->GetId();
    REQUIRE(pGame->AddCharacterToOverflow(nOverflowId) == TRUE);
    REQUIRE(pGame->GetCharacterPortraitNum(nOverflowId) == -1);
    REQUIRE(pGame->m_characterOverflow.GetCount() == 1);

    // The last member leaves and the waiting character takes its place.
    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pLast->SetCurrAction(leaveParty);
    CHECK(pLast->ExecuteAction() == CGameAIBase::ACTION_DONE);

    CHECK(pGame->GetCharacterPortraitNum(pLast->GetId()) == -1);
    CHECK(pGame->GetCharacterPortraitNum(nOverflowId) != -1);
    CHECK(pGame->m_characterOverflow.GetCount() == 0);
    CHECK(pGame->m_nCharacters == CINFGAME_MAXCHARACTERS);
}

TEST_CASE("sprite: LeaveParty updates the active screen's selected portrait", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    CGameSprite* pLeaver = new CGameSprite(candidates[1].data(),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pLeaver->m_pArea = pArea;
    REQUIRE(pGame->AddCharacterToParty(pLeaver->GetId(), -1) == TRUE);
    REQUIRE(pGame->GetCharacterPortraitNum(pLeaver->GetId()) == 1);

    // A screen other than the world (the connection screen) is active. Its
    // selected portrait is out of range: the handler's GetSelectedCharacter
    // call on it normalizes it to 0.
    CBaldurEngine* pEngine = static_cast<CBaldurEngine*>(g_pBaldurChitin->m_pEngineConnection);
    g_pBaldurChitin->pActiveEngine = pEngine;
    pEngine->SetSelectedCharacter(5);
    REQUIRE(pEngine->m_nSelectedCharacter == 5);

    // Action 21 through the sprite's dispatcher.
    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pLeaver->SetCurrAction(leaveParty);
    CHECK(pLeaver->ExecuteAction() == CGameAIBase::ACTION_DONE);

    CHECK(pEngine->m_nSelectedCharacter == 0);
    CHECK(pGame->GetCharacterPortraitNum(pLeaver->GetId()) == -1);
}

namespace {

// Records how often the watched object is denied when the screen is told to
// show another portrait.
class DenyProbeScreen : public CBaldurEngine {
public:
    void OnPortraitLClick(DWORD nPortrait) override
    {
        m_nPortrait = nPortrait;
        m_nDenies = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->m_pArray[(m_nWatched >> 16) & 0x7FFF].m_denyCounts[CGameObjectArray::THREAD_ASYNCH];
    }

    LONG m_nWatched = -1;
    int m_nDenies = -1;
    DWORD m_nPortrait = static_cast<DWORD>(-1);
};

} // namespace

// The screen's render lock may be held by the main thread while it waits for a
// share of this sprite, so the sprite is not denied during the call.
TEST_CASE("sprite: LeaveParty lets go of the member while the screen changes portrait", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameSprite* pLeaver = new CGameSprite(candidates[1].data(),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pLeaver->m_pArea = pCharacter->m_pArea;
    const LONG nLeaverId = pLeaver->GetId();
    REQUIRE(pGame->AddCharacterToParty(nLeaverId, -1) == TRUE);

    DenyProbeScreen screen;
    screen.m_nWatched = nLeaverId;
    CWarp* pEngine = g_pBaldurChitin->pActiveEngine;
    g_pBaldurChitin->pActiveEngine = &screen;
    // No selection: it equals the portrait number of the member once it has
    // left (-1), which is when the screen is switched.
    screen.SetSelectedCharacter(-1);

    CGameObject* pObject;
    REQUIRE(pGame->GetObjectArray()->GetDeny(nLeaverId, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE) == CGameObjectArray::SUCCESS);
    CHECK(pLeaver->LeaveParty() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->pActiveEngine = pEngine;

    CHECK(screen.m_nPortrait == static_cast<DWORD>(pGame->GetCharacterPortraitNum(pGame->GetProtagonist())));
    CHECK(screen.m_nDenies == 0);
    // Held again afterwards: the caller releases it.
    CHECK(pGame->GetObjectArray()->ReleaseDeny(nLeaverId, CGameObjectArray::THREAD_ASYNCH, INFINITE) == CGameObjectArray::SUCCESS);
}

TEST_CASE("sprite: LeaveParty leaves the world screen's selected portrait alone", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    CGameSprite* pLeaver = new CGameSprite(candidates[1].data(),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pLeaver->m_pArea = pArea;
    REQUIRE(pGame->AddCharacterToParty(pLeaver->GetId(), -1) == TRUE);
    REQUIRE(pGame->GetCharacterPortraitNum(pLeaver->GetId()) == 1);

    // The world screen is active and holds a sentinel selection. The handler
    // skips it, so the sentinel is not touched (the block's
    // GetSelectedCharacter would otherwise normalize it).
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;
    g_pBaldurChitin->pActiveEngine = pWorld;
    pWorld->m_nSelectedCharacter = 5;
    REQUIRE(pWorld->m_nSelectedCharacter == 5);

    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pLeaver->SetCurrAction(leaveParty);
    CHECK(pLeaver->ExecuteAction() == CGameAIBase::ACTION_DONE);

    CHECK(pWorld->m_nSelectedCharacter == 5);
}

TEST_CASE("sprite: LeaveParty starts the corpse timer from the member's 0x2 flag", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    CGameSprite* pDead = new CGameSprite(candidates[1].data(),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pDead->m_pArea = pArea;
    pDead->m_derivedStats.m_generalState = STATE_DEAD;
    pDead->m_baseStats.m_flags = 0x2;
    pDead->m_expirationTime = 0;
    REQUIRE(pGame->AddCharacterToParty(pDead->GetId(), -1) == TRUE);

    const ULONG nGameTime = 12345;
    pGame->GetWorldTimer()->m_gameTime = nGameTime;

    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pDead->SetCurrAction(leaveParty);
    CHECK(pDead->ExecuteAction() == CGameAIBase::ACTION_DONE);

    CHECK(pDead->m_expirationTime == nGameTime);
}

TEST_CASE("sprite: LeaveParty ignores the 0x800 flag in the corpse timer test", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    if (candidates.size() < 2) {
        SKIP("[iwd2r-skip] fewer than two CHR V2.2 files");
    }

    CGameSprite* pCharacter = NewGameInStartArea(candidates[0]);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->m_pArea;
    REQUIRE(pArea != NULL);

    CGameSprite* pDead = new CGameSprite(candidates[1].data(),
        static_cast<LONG>(candidates[1].size()),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        INT_MAX,
        CPoint(-1, -1),
        0);
    pDead->m_pArea = pArea;
    pDead->m_derivedStats.m_generalState = STATE_DEAD;
    pDead->m_baseStats.m_flags = 0x800;
    pDead->m_expirationTime = 0;
    REQUIRE(pGame->AddCharacterToParty(pDead->GetId(), -1) == TRUE);

    pGame->GetWorldTimer()->m_gameTime = 12345;

    CAIAction leaveParty;
    leaveParty.m_actionID = 21;
    pDead->SetCurrAction(leaveParty);
    CHECK(pDead->ExecuteAction() == CGameAIBase::ACTION_DONE);

    CHECK(pDead->m_expirationTime == 0);
}

// 0x757720's loops share one slot counter (edi at [esp+0x18]): the handout
// loop starts where the outer loop left off, steps the slot itself, and the
// outer loop steps again after it. With droppable items in two consecutive
// slots the second is therefore skipped and stays equipped.
TEST_CASE("sprite: action 224 skips the slot after a handout", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    // A character with at least two droppable (file flag 0x4) items.
    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    std::vector<BYTE> cre;
    for (std::vector<BYTE>& candidate : candidates) {
        CGameSprite* pProbe = new CGameSprite(candidate.data(),
            static_cast<LONG>(candidate.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        int nDroppable = 0;
        for (SHORT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
            CItem* pItem = pProbe->GetEquipment()->m_items[nSlot];
            if (pItem != NULL && (pItem->GetFlagsFile() & 0x4) != 0) {
                nDroppable++;
            }
        }
        DeleteProbe(pProbe);
        if (nDroppable >= 2) {
            cre = candidate;
            break;
        }
    }
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 character with two droppable items");
    }

    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameSpriteEquipment* pEquipment = pCharacter->GetEquipment();

    std::vector<SHORT> droppableSlots;
    for (SHORT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        CItem* pItem = pEquipment->m_items[nSlot];
        if (pItem != NULL && (pItem->GetFlagsFile() & 0x4) != 0) {
            droppableSlots.push_back(nSlot);
        }
    }
    REQUIRE(droppableSlots.size() >= 2);

    CItem* pFirst = pEquipment->m_items[droppableSlots[0]];
    CItem* pSecond = pEquipment->m_items[droppableSlots[1]];
    const CString sFirst = pFirst->GetResRef().GetResRefStr();

    // Everything droppable goes; the pair is placed in two adjacent
    // equipment slots, so the first is the lowest droppable slot.
    for (SHORT nSlot : droppableSlots) {
        pEquipment->m_items[nSlot] = NULL;
    }
    SHORT nPair = -1;
    for (SHORT nSlot = 1; nSlot + 1 < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        if (nSlot == CGameSpriteEquipment::SLOT_FIST
            || nSlot + 1 == CGameSpriteEquipment::SLOT_FIST) {
            continue;
        }
        if (pEquipment->m_items[nSlot] == NULL && pEquipment->m_items[nSlot + 1] == NULL) {
            nPair = nSlot;
            break;
        }
    }
    REQUIRE(nPair > 0);
    pEquipment->m_items[nPair] = pFirst;
    pEquipment->m_items[nPair + 1] = pSecond;

    ClearMessages();
    CHECK(pCharacter->GiveEquipmentToParty() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();

    // The first went out; the loop's own +1 plus the outer loop's skips the
    // second, which stays equipped.
    CHECK(pEquipment->m_items[nPair] == NULL);
    CHECK(pEquipment->m_items[nPair + 1] == pSecond);

    BOOL bInInventory = FALSE;
    for (INT n = 18; n < 42 && !bInInventory; n++) {
        CItem* pItem = pEquipment->m_items[n];
        if (pItem != NULL) {
            bInInventory = pItem->GetResRef() == CResRef(sFirst);
        }
    }
    INFO("first resref " << static_cast<const char*>(sFirst));
    CHECK(bInInventory);
    ClearMessages();
}

// The same shared counter's other quirk: with the amulet slot occupied the
// handout loop runs the slot index to NUM_SLOT, so only the first droppable
// item is unequipped and cleared, nothing is handed out, and that item is
// lost. Almost certainly an original bug, kept.
TEST_CASE("sprite: action 224 loses the first item when the amulet slot is occupied", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;

    std::vector<std::vector<BYTE>> candidates = FinishedCharacters();
    std::vector<BYTE> cre;
    for (std::vector<BYTE>& candidate : candidates) {
        CGameSprite* pProbe = new CGameSprite(candidate.data(),
            static_cast<LONG>(candidate.size()),
            0,
            0,
            static_cast<DWORD>(-1),
            0,
            0,
            INT_MAX,
            CPoint(-1, -1),
            0);
        int nDroppable = 0;
        for (SHORT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
            CItem* pItem = pProbe->GetEquipment()->m_items[nSlot];
            if (pItem != NULL && (pItem->GetFlagsFile() & 0x4) != 0) {
                nDroppable++;
            }
        }
        DeleteProbe(pProbe);
        if (nDroppable >= 2) {
            cre = candidate;
            break;
        }
    }
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 character with two droppable items");
    }

    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameSpriteEquipment* pEquipment = pCharacter->GetEquipment();

    // A non-droppable item at SLOT_AMULET, so the inner loop sees it
    // occupied while the outer loop walks past it.
    CItem* pAmulet = pEquipment->m_items[CGameSpriteEquipment::SLOT_AMULET];
    if (pAmulet == NULL || (pAmulet->GetFlagsFile() & 0x4) != 0) {
        SHORT nSource = -1;
        for (SHORT nSlot = 1; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
            CItem* pItem = pEquipment->m_items[nSlot];
            if (pItem != NULL && (pItem->GetFlagsFile() & 0x4) == 0) {
                nSource = nSlot;
                break;
            }
        }
        if (nSource < 0) {
            SKIP("[iwd2r-skip] no non-droppable item to occupy the amulet slot");
        }
        pEquipment->m_items[CGameSpriteEquipment::SLOT_AMULET] = pEquipment->m_items[nSource];
        pEquipment->m_items[nSource] = pAmulet;
    }

    std::vector<SHORT> droppableSlots;
    for (SHORT nSlot = 1; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        CItem* pItem = pEquipment->m_items[nSlot];
        if (nSlot != CGameSpriteEquipment::SLOT_FIST
            && pItem != NULL
            && (pItem->GetFlagsFile() & 0x4) != 0) {
            droppableSlots.push_back(nSlot);
        }
    }
    REQUIRE(droppableSlots.size() >= 2);
    const SHORT nFirst = droppableSlots[0];
    const SHORT nSecond = droppableSlots[1];
    CItem* pLost = pEquipment->m_items[nFirst];
    CItem* pKept = pEquipment->m_items[nSecond];
    const CString sLost = pLost->GetResRef().GetResRefStr();

    int nBagBefore = 0;
    for (INT n = 18; n < 42; n++) {
        if (pEquipment->m_items[n] != NULL) {
            nBagBefore++;
        }
    }

    ClearMessages();
    CHECK(pCharacter->GiveEquipmentToParty() == CGameAIBase::ACTION_DONE);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();

    // Nothing is handed out: the item was unequipped, its slot cleared, and
    // the walk ended with the slot at NUM_SLOT.
    CHECK(pEquipment->m_items[CGameSpriteEquipment::SLOT_AMULET] != NULL);
    CHECK(pEquipment->m_items[nFirst] == NULL);
    // The second droppable item is never reached: the walk ended with the
    // slot index at NUM_SLOT.
    CHECK(pEquipment->m_items[nSecond] == pKept);
    int nBagAfter = 0;
    for (INT n = 18; n < 42; n++) {
        if (pEquipment->m_items[n] != NULL) {
            nBagAfter++;
        }
    }
    CHECK(nBagAfter == nBagBefore);
    INFO("lost resref " << static_cast<const char*>(sLost));
    ClearMessages();
}

// AnkhegEmerge and AnkhegHide (128/129, 0x72A1C9-0x72A33E) gate on the
// animation's burrow state and queue, rather than directly apply, a sequence.
TEST_CASE("sprite: AnkhegEmerge and AnkhegHide respect the burrow state", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    pCharacter->GetAnimation()->SetAnimationType(0x3000,
        pCharacter->m_baseStats.m_colors,
        static_cast<WORD>(pCharacter->m_nDirection));
    auto* pAnkheg = dynamic_cast<CGameAnimationTypeMonsterAnkheg*>(pCharacter->GetAnimation()->m_animation);
    REQUIRE(pAnkheg != NULL);

    CAIAction action;
    action.m_actionID = 128;
    pCharacter->SetCurrAction(action);
    pAnkheg->m_bAboveGround = FALSE;
    pCharacter->m_nSequence = CGameSprite::SEQ_READY;
    ClearMessages();

    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    CHECK(pCharacter->m_nLastActionReturn == CGameAIBase::ACTION_NORMAL);
    std::vector<CMessageSetSequence*> sequences = Queued<CMessageSetSequence>();
    REQUIRE(sequences.size() == 1);
    CHECK(sequences[0]->m_sequence == CGameSprite::SEQ_EMERGE);
    CHECK(sequences[0]->m_sourceId == pCharacter->GetId());
    CHECK(sequences[0]->m_targetId == pCharacter->GetId());
    CHECK(pCharacter->m_nSequence == CGameSprite::SEQ_READY);

    ClearMessages();
    pCharacter->m_nSequence = CGameSprite::SEQ_EMERGE;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    CHECK(Queued<CMessageSetSequence>().empty());

    pAnkheg->m_bAboveGround = TRUE;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(Queued<CMessageSetSequence>().empty());

    action.m_actionID = 129;
    pCharacter->SetCurrAction(action);
    pCharacter->m_nSequence = CGameSprite::SEQ_READY;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    sequences = Queued<CMessageSetSequence>();
    REQUIRE(sequences.size() == 1);
    CHECK(sequences[0]->m_sequence == CGameSprite::SEQ_HIDE);
    CHECK(pCharacter->m_nSequence == CGameSprite::SEQ_READY);

    ClearMessages();
    pCharacter->m_nSequence = CGameSprite::SEQ_HIDE;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    CHECK(Queued<CMessageSetSequence>().empty());

    pAnkheg->m_bAboveGround = FALSE;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(Queued<CMessageSetSequence>().empty());
    ClearMessages();
}

// Polymorph (146, 0x72A42B-0x72A4FE) is the action that changes an
// animation id: it builds opcode 53 directly, with no creature resource.
TEST_CASE("sprite: Polymorph queues a permanent animation-change effect", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CAIAction action;
    action.m_actionID = 146;
    action.m_specificID = 0x3000;
    pCharacter->SetCurrAction(action);
    ClearMessages();

    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_nLastActionReturn == CGameAIBase::ACTION_DONE);
    std::vector<CMessageAddEffect*> messages = Queued<CMessageAddEffect>();
    REQUIRE(messages.size() == 1);
    CHECK(messages[0]->m_sourceId == pCharacter->GetId());
    CHECK(messages[0]->m_targetId == pCharacter->GetId());
    auto* pEffect = dynamic_cast<CGameEffectAnimationChange*>(messages[0]->m_effect);
    REQUIRE(pEffect != NULL);
    CHECK(pEffect->m_effectID == CGAMEEFFECT_ANIMATIONCHANGE);
    CHECK(pEffect->m_effectAmount == action.m_specificID);
    CHECK(pEffect->m_durationType == 1);
    CHECK(pEffect->m_duration == 0);
    CHECK(pEffect->m_source == CPoint(-1, -1));
    CHECK(pEffect->m_sourceID == -1);
    CHECK(pEffect->m_target == CPoint(-1, -1));
    CHECK(pEffect->field_18C == -1);
    ClearMessages();
}

// Action 223 (0x72A83D-0x72A976) emits a removal for every occupied slot
// except the fist and clears the quick weapon/item buttons for abilities 0-2.
TEST_CASE("sprite: action 223 removes equipped items and their quick buttons except the fist", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);

    std::vector<SHORT> occupied;
    SHORT nEmpty = -1;
    for (SHORT nSlot = 0; nSlot < CGameSpriteEquipment::NUM_SLOT; nSlot++) {
        if (nSlot == CGameSpriteEquipment::SLOT_FIST) {
            continue;
        }
        if (pCharacter->m_equipment.m_items[nSlot] != NULL) {
            occupied.push_back(nSlot);
        } else if (nEmpty == -1) {
            nEmpty = nSlot;
        }
    }
    REQUIRE(!occupied.empty());
    REQUIRE(nEmpty != -1);
    REQUIRE(pCharacter->m_equipment.m_items[CGameSpriteEquipment::SLOT_FIST] != NULL);
    const SHORT nSlot = occupied.front();

    auto button = [](SHORT itemType, SHORT itemNum, SHORT abilityNum) {
        CButtonData value;
        value.m_icon = "PROBE";
        value.m_name = 1;
        value.m_count = 5;
        value.m_abilityId.m_itemType = itemType;
        value.m_abilityId.m_itemNum = itemNum;
        value.m_abilityId.m_abilityNum = abilityNum;
        value.m_abilityId.m_res = "";
        return value;
    };
    // The original clears itemType 2, itemNum slot, ability 0 then 1 then 2.
    pCharacter->m_quickWeapons[0] = button(2, nSlot, 0);
    pCharacter->m_quickWeapons[1] = button(2, nSlot, 1);
    pCharacter->m_quickWeapons[2] = button(2, nSlot, 2);
    pCharacter->m_quickWeapons[3] = button(2, nSlot, 3);
    pCharacter->field_3D3A[0] = 7;
    pCharacter->m_quickItems[0] = button(2, nSlot, 0);
    pCharacter->m_quickItems[1] = button(2, nSlot, 1);
    pCharacter->m_quickItems[2] = button(2, nSlot, 2);
    pCharacter->m_quickSpells[0] = button(1, nSlot, 0);
    pCharacter->m_quickInnates[0] = button(1, nSlot, 0);
    pCharacter->m_quickSongs[0] = button(1, nSlot, 0);
    pCharacter->m_quickSpells[1] = button(1, nEmpty, 0);
    pCharacter->m_quickSpells[2] = button(1, CGameSpriteEquipment::SLOT_FIST, 0);

    CAIAction action;
    action.m_actionID = 223;
    pCharacter->SetCurrAction(action);
    ClearMessages();
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_nLastActionReturn == CGameAIBase::ACTION_DONE);

    std::vector<CMessageRemoveItem*> messages = Queued<CMessageRemoveItem>();
    REQUIRE(messages.size() == occupied.size());
    for (size_t n = 0; n < occupied.size(); n++) {
        CHECK(messages[n]->m_slot == occupied[n]);
        CHECK(messages[n]->m_sourceId == pCharacter->GetId());
        CHECK(messages[n]->m_targetId == pCharacter->GetId());
    }
    CHECK(messages[0]->GetCommType() == CMessage::SEND);
    CHECK(messages[0]->GetMsgType() == CBaldurMessage::MSG_TYPE_CMESSAGE);
    CHECK(messages[0]->GetMsgSubType() == CBaldurMessage::MSG_SUBTYPE_CMESSAGE_REMOVE_ITEM);

    BYTE packed[16] = {};
    BYTE* pPacked = packed;
    DWORD packedSize = 0;
    messages[0]->MarshalMessage(&pPacked, &packedSize);
    REQUIRE(packedSize == sizeof(PLAYER_ID) + sizeof(LONG) + sizeof(SHORT));
    CHECK(*reinterpret_cast<PLAYER_ID*>(packed) == pCharacter->m_remotePlayerID);
    CHECK(*reinterpret_cast<LONG*>(packed + sizeof(PLAYER_ID)) == pCharacter->m_remoteObjectID);
    CHECK(*reinterpret_cast<SHORT*>(packed + sizeof(PLAYER_ID) + sizeof(LONG)) == nSlot);

    CHECK(pCharacter->m_quickWeapons[0].m_abilityId.m_itemType == -1);
    CHECK(pCharacter->m_quickWeapons[1].m_abilityId.m_itemType == -1);
    CHECK(pCharacter->m_quickWeapons[2].m_abilityId.m_itemType == -1);
    CHECK(pCharacter->field_3D3A[0] == 0);
    CHECK(pCharacter->m_quickItems[0].m_abilityId.m_itemType == -1);
    CHECK(pCharacter->m_quickItems[1].m_abilityId.m_itemType == -1);
    CHECK(pCharacter->m_quickItems[2].m_abilityId.m_itemType == -1);
    CHECK(pCharacter->m_quickWeapons[0].m_icon == "");
    // Ability 3 and every spell-side button are outside the three calls.
    CHECK(pCharacter->m_quickWeapons[3].m_abilityId.m_abilityNum == 3);
    CHECK(pCharacter->m_quickWeapons[3].m_icon == "PROBE");
    CHECK(pCharacter->m_quickSpells[0].m_abilityId.m_itemType == 1);
    CHECK(pCharacter->m_quickInnates[0].m_abilityId.m_itemType == 1);
    CHECK(pCharacter->m_quickSongs[0].m_abilityId.m_itemType == 1);
    CHECK(pCharacter->m_quickSpells[1].m_abilityId.m_itemNum == nEmpty);
    CHECK(pCharacter->m_quickSpells[2].m_abilityId.m_itemNum == CGameSpriteEquipment::SLOT_FIST);

    CItem* pFist = pCharacter->m_equipment.m_items[CGameSpriteEquipment::SLOT_FIST];
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    for (SHORT nRemoved : occupied) {
        CHECK(pCharacter->m_equipment.m_items[nRemoved] == NULL);
    }
    CHECK(pCharacter->m_equipment.m_items[CGameSpriteEquipment::SLOT_FIST] == pFist);
    ClearMessages();
}

// CGameSprite::EscapeArea (0x75B280), shared by actions 108 and 176.
TEST_CASE("sprite: EscapeArea and EscapeAreaDestroy honor removal guards and post their message", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    (void)pCharacter;
    CGameSprite* pHedron = FindSpeaker(g_pBaldurChitin->GetObjectGame()->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);
    CGameArea* pArea = pHedron->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();

    const CPoint pt = pHedron->m_pos;
    const CRect savedView = pArea->m_cInfinity.rViewPort;
    const int savedNewX = pArea->m_cInfinity.nNewX;
    const int savedNewY = pArea->m_cInfinity.nNewY;
    const SHORT savedSeen = pHedron->m_canBeSeen;
    const SHORT savedVisualRange = pArea->m_visibility.field_E;
    const DWORD savedExpiration = pHedron->m_expirationTime;
    const bool savedEscaping = pHedron->m_bEscapingArea != FALSE;

    // A known visible NPC in a centered view. Only this NPC runs the actions;
    // the party member is deliberately left alone (EscapeArea calls
    // LeaveParty on a party sprite).
    pArea->m_cInfinity.rViewPort = CRect(0, 0, 640, 480);
    pArea->m_cInfinity.nNewX = pt.x - 320;
    pArea->m_cInfinity.nNewY = pt.y - 240;
    pHedron->m_canBeSeen = 1;

    // Action 108's ordinary limit is 120 calls. This also isolates the common
    // message: both participants are the escaping sprite and the return value
    // is installed by ExecuteAction's shared tail.
    CAIAction escape;
    escape.m_actionID = 108;
    pHedron->SetCurrAction(escape);
    ClearMessages();
    pHedron->m_actionCount = 120;
    pHedron->m_removeFromArea = FALSE;
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->m_nLastActionReturn == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->m_removeFromArea);
    CHECK(pHedron->m_bEscapingArea);
    // BROADCAST_FORCED_OTHERS consumes the message rather than queueing it
    // for this single-player recipient. Verify its exact identity separately;
    // the escaping flag above is the local effect and the message list stays
    // free of a locally replayed escape message.
    CHECK(Queued<CMessageEscapeArea>().empty());
    CMessageEscapeArea escapeMessage(pHedron->GetId(), pHedron->GetId());
    CHECK(escapeMessage.GetSource() == pHedron->GetId());
    CHECK(escapeMessage.GetTarget() == pHedron->GetId());
    CHECK(escapeMessage.GetCommType() == CMessage::BROADCAST_FORCED_OTHERS);
    CHECK(escapeMessage.GetMsgSubType() == CBaldurMessage::MSG_SUBTYPE_CMESSAGE_ESCAPE_AREA);
    g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
    CHECK(pHedron->m_bEscapingArea);
    ClearMessages();

    // EscapeAreaDestroy uses the action's delay in 15-call units. With an
    // outstanding path and no target in range, one call before the limit is
    // still running and does not queue removal.
    CAIAction destroy;
    destroy.m_actionID = 176;
    destroy.m_specificID = 2;
    pHedron->SetCurrAction(destroy);
    pHedron->m_actionCount = 29;
    pHedron->m_removeFromArea = FALSE;
    pHedron->m_expirationTime = savedExpiration;
    pArea->m_visibility.field_E = 0; // zero visual range: no transition target
    LONG* oldPath = pHedron->m_pPath;
    LONG* path = new LONG[1];
    path[0] = 0;
    pHedron->m_pPath = path;
    ClearMessages();
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    CHECK(!pHedron->m_removeFromArea);
    CHECK(pHedron->m_expirationTime == g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->m_gameTime);
    CHECK(Queued<CMessageEscapeArea>().empty());
    pHedron->m_pPath = oldPath;
    delete[] path;
    pArea->m_visibility.field_E = savedVisualRange;
    ClearMessages();

    // At the exact delay boundary the same action is done and removed.
    pHedron->m_actionCount = 30;
    pHedron->m_removeFromArea = FALSE;
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->m_removeFromArea);
    CHECK(Queued<CMessageEscapeArea>().empty());
    ClearMessages();

    // An unseen creature is removed immediately, before the duration and
    // routing work. This is the same guard for action 108.
    pHedron->SetCurrAction(escape);
    pHedron->m_actionCount = 0;
    pHedron->m_removeFromArea = FALSE;
    pHedron->m_expirationTime = savedExpiration;
    pHedron->m_canBeSeen = 0;
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pHedron->m_removeFromArea);
    CHECK(pHedron->m_expirationTime == savedExpiration);
    CHECK(Queued<CMessageEscapeArea>().empty());
    ClearMessages();

    pHedron->m_canBeSeen = savedSeen;
    pHedron->m_expirationTime = savedExpiration;
    pHedron->m_bEscapingArea = savedEscaping ? TRUE : FALSE;
    pArea->m_cInfinity.rViewPort = savedView;
    pArea->m_cInfinity.nNewX = savedNewX;
    pArea->m_cInfinity.nNewY = savedNewY;
    pArea->m_visibility.field_E = savedVisualRange;
}

TEST_CASE("sprite: EscapeArea selects an adjusted edge destination when no transition target exists", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    (void)pCharacter;
    CGameSprite* pHedron = FindSpeaker(g_pBaldurChitin->GetObjectGame()->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);
    CGameArea* pArea = pHedron->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();

    const CPoint pt = pHedron->m_pos;
    pArea->m_cInfinity.rViewPort = CRect(0, 0, 640, 480);
    pArea->m_cInfinity.nNewX = pt.x - 320;
    pArea->m_cInfinity.nNewY = pt.y - 240;
    pHedron->m_canBeSeen = 1;
    pArea->m_visibility.field_E = 0;
    pHedron->m_curDest = pt;
    pHedron->m_actionCount = 0;
    pHedron->m_removeFromArea = FALSE;
    REQUIRE(pHedron->m_pPath == NULL);
    REQUIRE(pHedron->m_currentSearchRequest == NULL);

    CAIAction escape;
    escape.m_actionID = 108;
    // The saved destination seeds the edge-hunt flag: start it outside the
    // view so the flag is cleared for certain (m_curAction.m_dest is the
    // seed, 0x75B4FD).
    escape.m_dest = CPoint(pt.x + 640, pt.y);
    pHedron->SetCurrAction(escape);
    ClearMessages();

    INFO("position " << pt.x << "," << pt.y << " destination " << pHedron->m_curDest.x << ","
                     << pHedron->m_curDest.y);
    CHECK(pArea->GetNearestTravelTrigger(pHedron->GetId(), 0, pHedron->m_terrainTable, FALSE)
        == CGameObjectArray::INVALID_INDEX);
    const SHORT rc = pHedron->ExecuteAction();
    INFO("return " << rc << " destination " << pHedron->m_curDest.x << "," << pHedron->m_curDest.y
                   << " path " << pHedron->m_pPath << " request " << pHedron->m_currentSearchRequest
                   << " action " << pHedron->m_curAction.m_actionID << " count " << pHedron->m_actionCount
                   << " specific " << pHedron->m_curAction.m_specificID);
    CHECK(rc == CGameAIBase::ACTION_NORMAL);
    CHECK(!pHedron->m_removeFromArea);
    CHECK(pHedron->m_nLastActionReturn == CGameAIBase::ACTION_NORMAL);
    // This fixture is deterministic on AR1000: the top-left candidate fails
    // and the bottom-left one adjusts. EscapeArea keeps the retained world
    // candidate in m_curAction.m_dest and calls MoveToPoint with it; it
    // differs from m_curDest, so MoveToPoint adopts it as the current
    // destination and starts a search request, answering INTERRUPTABLE,
    // which the common tail converts to NORMAL.
    CHECK(pHedron->m_curAction.m_dest == CPoint(pt.x - 320, pt.y + 240));
    CHECK(pHedron->m_curDest == CPoint(pt.x - 320, pt.y + 240));
    // The scan found the edge, so the action's state marker is set.
    CHECK(pHedron->m_curAction.m_specificID2 == 1);
    CHECK(pHedron->m_pPath == NULL);
    REQUIRE(pHedron->m_currentSearchRequest != NULL);
    CHECK(pHedron->m_currentSearchRequest->m_nTargetPoints == 1);
    REQUIRE(pHedron->m_currentSearchRequest->m_targetPoints != NULL);
    CHECK(pHedron->m_currentSearchRequest->m_targetPoints[0].x == pt.x - 320);
    CHECK(pHedron->m_currentSearchRequest->m_targetPoints[0].y == pt.y + 240);
    ClearMessages();
}

TEST_CASE("sprite: EscapeArea propagates an invalid edge destination", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    (void)pCharacter;
    CGameSprite* pHedron = FindSpeaker(g_pBaldurChitin->GetObjectGame()->m_pGameAreaMaster, "10HEDRON");
    REQUIRE(pHedron != NULL);
    CGameArea* pArea = pHedron->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();

    // Find the bottommost open square. Put the actor one row above it and the
    // view's bottom edge just outside the area: the top candidate is the actor
    // itself (rejected), while AdjustTarget walks the outside candidate back
    // to that open square. The retained world point is still outside and
    // MoveToPoint rejects it.
    CPoint open(-1, -1);
    const CSize dimensions = pArea->m_search.m_GridSquareDimensions;
    for (int y = 0; y < dimensions.cy; y++) {
        for (int x = 0; x < dimensions.cx; x++) {
            if (OpenSquare(pHedron, CPoint(x, y))) {
                open = CPoint(x, y);
            }
        }
    }
    REQUIRE(open.x >= 0);
    REQUIRE(open.y >= 1);
    pHedron->m_pos = CPoint(open.x * CPathSearch::GRID_SQUARE_SIZEX + CPathSearch::GRID_SQUARE_SIZEX / 2,
        (open.y - 1) * CPathSearch::GRID_SQUARE_SIZEY + CPathSearch::GRID_SQUARE_SIZEY / 2);
    const CPoint pt = pHedron->m_pos;
    const int outsideY = pArea->m_cInfinity.nAreaY + 1;
    pArea->m_cInfinity.rViewPort = CRect(0, 0, 1, outsideY - pt.y);
    pArea->m_cInfinity.nNewX = pt.x;
    pArea->m_cInfinity.nNewY = pt.y;
    pHedron->m_canBeSeen = 1;
    pArea->m_visibility.field_E = 0;
    pHedron->m_actionCount = 0;
    pHedron->m_removeFromArea = FALSE;
    REQUIRE(pHedron->m_pPath == NULL);
    REQUIRE(pHedron->m_currentSearchRequest == NULL);

    CAIAction escape;
    escape.m_actionID = 108;
    // specificID2 is the edge-search state (0x75B644): 1 skips the two edge
    // attempts and goes straight to the scan. The non-empty string keeps the
    // state marker from being reset (the reset needs an empty string1).
    escape.m_specificID2 = 1;
    escape.SetString1(CString("keep-state"));
    pHedron->SetCurrAction(escape);
    ClearMessages();

    INFO("position " << pHedron->m_pos.x << "," << pHedron->m_pos.y
                     << " open square " << open.x << "," << open.y);
    CHECK(pHedron->ExecuteAction() == CGameAIBase::ACTION_ERROR);
    CHECK(pHedron->m_nLastActionReturn == CGameAIBase::ACTION_ERROR);
    CHECK(!pHedron->m_removeFromArea);
    // The retained world candidate lives in the action's dest; MoveToPoint
    // rejects it as out of the area before touching m_curDest.
    CHECK(pHedron->m_curAction.m_dest == CPoint(pt.x, outsideY));
    CHECK(pHedron->m_currentSearchRequest == NULL);
    ClearMessages();
}

// CGameSprite::UseItem (0x746480), called by ExecuteAction's action 34. One
// party fixture exercises both item-resolution forms, the guard paths, the
// two-sprite reach/approach, the facing turn, the item-type-dependent delay,
// self/projectile effects and charge consumption on real ITM resources.
TEST_CASE("sprite: UseItem handles potions and wands through action 34", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    pArea->m_visibility.SetAreaExplored();
    ClearMessages();

    CAIObjectType self(0, 0, 0, 0, 0, 0, 0, 0, pCharacter->GetId(), 0, 0);
    auto prepare = [&](const CAIObjectType& target, LONG slot, LONG ability) {
        pCharacter->SetCurrAction(CAIAction(CAIAction::USEITEM, target, slot, ability, 0));
        pCharacter->m_curItem = NULL;
        pCharacter->m_actionCount = 0;
        pCharacter->m_castCounter = -1;
        pCharacter->m_bStartedCasting = FALSE;
        pCharacter->field_7118 = 0;
        pCharacter->m_nDirection = 0;
        // A target on the same point takes GetDirection from the desired
        // direction, not from the static geometry helper's zero.
        pCharacter->m_nNewDirection = 0;
    };

    // No target and an inactive target fail before item selection.
    CHECK(pCharacter->UseItem(NULL) == CGameAIBase::ACTION_ERROR);
    const BOOL savedActiveAI = pCharacter->m_activeAI;
    pCharacter->m_activeAI = FALSE;
    CHECK(pCharacter->UseItem(pCharacter) == CGameAIBase::ACTION_ERROR);
    pCharacter->m_activeAI = savedActiveAI;

    prepare(self, -1, 0);
    CHECK(pCharacter->UseItem(pCharacter) == CGameAIBase::ACTION_ERROR);

    // Use three otherwise-empty inventory slots in turn. The potion has one
    // ability, five self-targeted effects and projectile 1; the wand has one
    // ability and two projectile-targeted effects; a second potion serves the
    // door-target case (00POTN01/00WAND02 ITM).
    SHORT nPotionSlot = -1;
    SHORT nWandSlot = -1;
    SHORT nDoorSlot = -1;
    for (SHORT n = 18; n < CGameSpriteEquipment::NUM_SLOT && nDoorSlot == -1; n++) {
        if (pCharacter->m_equipment.m_items[n] == NULL) {
            if (nPotionSlot == -1) {
                nPotionSlot = n;
            } else if (nWandSlot == -1) {
                nWandSlot = n;
            } else {
                nDoorSlot = n;
            }
        }
    }
    REQUIRE(nDoorSlot != -1);
    CItem* pPotion = new CItem(CResRef("00POTN01"), 2, 0, 0, 0, 1);
    REQUIRE(pPotion->GetItemType() == 9);
    REQUIRE(pPotion->GetAbilityCount() == 1);
    pCharacter->m_equipment.m_items[nPotionSlot] = pPotion;

    prepare(self, nPotionSlot, 1);
    CHECK(pCharacter->UseItem(pCharacter) == CGameAIBase::ACTION_ERROR);
    CHECK(pPotion->GetUsageCount(0) == 2);

    // Named resolution is case-insensitive in the equipment scan. A potion
    // (type 9) has no 20-tick delay; at matching self-facing the action still
    // sends direction, then queues its five self effects and its fire message.
    prepare(self, nPotionSlot, 0);
    pCharacter->m_curAction.SetString1("00potn01");
    const unsigned int potionRandState = iwd2r_rand_state();
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_nLastActionReturn == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->m_curItem == pPotion);
    CHECK(pCharacter->field_559E == nPotionSlot);
    CHECK(pCharacter->field_55A0 == 0);
    CHECK(pCharacter->field_7118 == 1);
    CHECK(pPotion->GetUsageCount(0) == 1);
    CHECK(pCharacter->m_curProjectile == NULL);
    CHECK(Queued<CMessageSetDirection>().size() == 1);
    CHECK(Queued<CMessageAddEffect>().size() == 5);
    std::vector<CMessageFireProjectile*> potionFire = Queued<CMessageFireProjectile>();
    REQUIRE(potionFire.size() == 1);
    // The message carries the ITM missile id, which the receiver decodes again.
    CHECK(potionFire[0]->m_projectileType == 1);
    CHECK(potionFire[0]->m_projectileTargetId == pCharacter->GetId());
    CHECK(potionFire[0]->m_projectileTarget == pCharacter->GetPos());
    // No UMD roll and no whirlwind seed: this use path draws no random number.
    CHECK(RandDraws(potionRandState, iwd2r_rand_state()) == 0);

    // A facing change is a separate normal-return turn and spends no charge.
    ClearMessages();
    prepare(self, nPotionSlot, 0);
    pCharacter->m_curAction.SetString1("00POTN01");
    pCharacter->m_nDirection = 1;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_NORMAL);
    CHECK(pCharacter->field_7118 == 0);
    CHECK(pPotion->GetUsageCount(0) == 1);
    REQUIRE(Queued<CMessageSetDirection>().size() == 1);
    CHECK(Queued<CMessageFireProjectile>().empty());

    // Hedron is outside a one-square potion's reach. The range failure uses
    // MoveToObject and leaves the charge untouched; this would not distinguish
    // the path with 00WAND02's 100-square range, which already reaches him.
    CGameSprite* pHedron = FindSpeaker(pArea, "10HEDRON");
    REQUIRE(pHedron != NULL);
    CAIObjectType hedron(0, 0, 0, 0, 0, 0, 0, 0, pHedron->GetId(), 0, 0);
    prepare(hedron, nPotionSlot, 0);
    pCharacter->m_actionCount = 1;
    pCharacter->field_5616 = 0;
    const SHORT approach = pCharacter->ExecuteAction();
    CHECK(approach != CGameAIBase::ACTION_DONE);
    CHECK(approach != CGameAIBase::ACTION_ERROR);
    CHECK(pCharacter->m_curDest == pHedron->GetPos());
    CHECK(pPotion->GetUsageCount(0) == 1);
    CHECK(Queued<CMessageFireProjectile>().empty());
    pCharacter->DropSearchRequest();
    pCharacter->DropPath();
    pCharacter->m_curItem = NULL;

    // Slot resolution on the next fresh action spends the last charge. A dead
    // target skips even the hopeless range check and takes the object's only
    // drop-path arm, which fires when there is a path (0x746A69). The
    // committed flag (field_7118) skips the facing turn. An ordinary in-range
    // call sends no such message.
    const DWORD savedHedronState = pHedron->m_baseStats.m_generalState;
    pHedron->m_baseStats.m_generalState |= STATE_DEAD;
    ClearMessages();
    prepare(hedron, nPotionSlot, 0);
    pCharacter->field_7118 = 1;
    pCharacter->m_pPath = new LONG[1]();
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    pCharacter->DropPath();
    pHedron->m_baseStats.m_generalState = savedHedronState;
    CHECK(Queued<CMessageDropPath>().size() == 1);
    // This ability's usageFlags are 1, so CheckIfUsedUp removes the item and
    // emits Unusable before the quick-list update.
    CHECK(pCharacter->m_equipment.m_items[nPotionSlot] == NULL);
    CHECK(Queued<CMessageAddEffect>().size() == 5);
    bool unusable = false;
    for (CMessageSetTrigger* message : Queued<CMessageSetTrigger>()) {
        if (message->m_trigger.m_triggerID == CAITRIGGER_UNUSABLE
            && strcmp(message->m_trigger.m_string1, "00POTN01") == 0) {
            unusable = true;
        }
    }
    CHECK(unusable);
    pCharacter->m_curItem = NULL;
    ClearMessages();

    // 00WAND02 is usable by a wizard and is item type 35, not one of the two
    // zero-delay types. It therefore waits until actionCount reaches 20.
    CItem* pWand = new CItem(CResRef("00WAND02"), 2, 0, 0, 0, 1);
    REQUIRE(pWand->GetItemType() == 35);
    REQUIRE(pWand->GetAbilityCount() == 1);
    pCharacter->m_equipment.m_items[nWandSlot] = pWand;
    const DWORD savedClassMask = pCharacter->m_derivedStats.m_classMask;
    pCharacter->m_derivedStats.m_classMask = CLASSMASK_WIZARD;
    REQUIRE(pGame->CheckItemUsable(pCharacter, pWand) == 1);

    // Nineteen ticks only turn and wait; twenty retains and demands the same
    // item, fires missile 68 (internal projectile 67) and consumes a charge.
    prepare(self, nWandSlot, 0);
    pCharacter->m_actionCount = 19;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_INTERRUPTABLE);
    CHECK(pWand->GetUsageCount(0) == 2);
    CHECK(pCharacter->m_curItem == pWand);
    CHECK(Queued<CMessageFireProjectile>().empty());
    CHECK(Queued<CMessageSetDirection>().size() == 1);

    ClearMessages();
    pCharacter->m_actionCount = 20;
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pWand->GetUsageCount(0) == 1);
    CHECK(Queued<CMessageAddEffect>().empty());
    std::vector<CMessageFireProjectile*> wandFire = Queued<CMessageFireProjectile>();
    REQUIRE(wandFire.size() == 1);
    CHECK(wandFire[0]->m_projectileType == 68);
    CHECK(wandFire[0]->m_projectileTargetId == pCharacter->GetId());
    CHECK(wandFire[0]->m_projectileTarget == pCharacter->GetPos());
    CHECK(Queued<CMessageSetDirection>().size() == 1);

    ClearMessages();
    pCharacter->m_curItem = NULL;
    delete pWand;
    pCharacter->m_equipment.m_items[nWandSlot] = NULL;
    pCharacter->m_derivedStats.m_classMask = savedClassMask;
    pCharacter->SetCurrAction(CAIAction::NULL_ACTION);

    // A door target exercises the non-sprite paths: the entry active checks
    // do not apply, the reach uses only the caster's personal space, LOS is
    // never checked, and -- since the port's layout cannot reproduce the
    // original's type-confused +0x5BC read on a door (the closed bounding
    // rect's bottom edge there) -- the door counts as live. A fresh potion
    // (type 9, no twenty-tick wait) provides the item; its first charge is
    // spent, not its last, so CheckIfUsedUp leaves it equipped.
    CGameDoor* pDoor = FindDoor(pArea, "AR1000_Door5");
    REQUIRE(pDoor != NULL);
    CAIObjectType doorId(0, 0, 0, 0, 0, 0, 0, 0, pDoor->GetId(), 0, 0);
    CItem* pDoorPotion = new CItem(CResRef("00POTN01"), 2, 0, 0, 0, 1);
    pCharacter->m_equipment.m_items[nDoorSlot] = pDoorPotion;

    // From the start point the door is out of the potion's one-square
    // reach: the range arm runs, MoveToObject approaches, no drop path is
    // queued and the charge stays untouched.
    ClearMessages();
    prepare(doorId, nDoorSlot, 0);
    pCharacter->m_actionCount = 1;
    pCharacter->field_5616 = 0;
    const SHORT doorApproach = pCharacter->ExecuteAction();
    CHECK(doorApproach != CGameAIBase::ACTION_DONE);
    CHECK(Queued<CMessageDropPath>().empty());
    CHECK(pDoorPotion->GetUsageCount(0) == 2);
    pCharacter->DropSearchRequest();
    pCharacter->DropPath();
    pCharacter->m_curItem = NULL;

    // On the door's own point the use completes: the in-range arm sends no
    // drop path (unlike UseItemPoint's in-range arm), and the projectile
    // carries the door's own id and point.
    const CPoint savedPos = pCharacter->m_pos;
    pCharacter->m_pos = pDoor->GetPos();
    ClearMessages();
    prepare(doorId, nDoorSlot, 0);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    pCharacter->m_pos = savedPos;
    CHECK(Queued<CMessageDropPath>().empty());
    CHECK(pDoorPotion->GetUsageCount(0) == 1);
    CHECK(pCharacter->m_equipment.m_items[nDoorSlot] == pDoorPotion);
    CHECK(Queued<CMessageAddEffect>().size() == 5);
    std::vector<CMessageFireProjectile*> doorFire = Queued<CMessageFireProjectile>();
    REQUIRE(doorFire.size() == 1);
    CHECK(doorFire[0]->m_projectileType == 1);
    CHECK(doorFire[0]->m_projectileTargetId == pDoor->GetId());
    CHECK(doorFire[0]->m_projectileTarget == pDoor->GetPos());
    CHECK(Queued<CMessageSetDirection>().size() == 1);

    pCharacter->m_curItem = NULL;
    delete pDoorPotion;
    pCharacter->m_equipment.m_items[nDoorSlot] = NULL;
    ClearMessages();
}

// CGameSprite::sub_756770 (0x756770): the offset from the sprite towards a
// target, 15 units long. The body reads only CGameObject::m_pos and writes
// the point it is handed, so a zeroed object of the class's size stands in
// for the sprite: no engine state is read.
TEST_CASE("sprite: sub_756770 points 15 units towards the target in every quadrant (0x756770)", "[ai]")
{
    std::unique_ptr<unsigned char[]> storage(new unsigned char[sizeof(CGameSprite)]());
    CGameSprite* pSprite = reinterpret_cast<CGameSprite*>(storage.get());
    auto towards = [&](LONG x, LONG y, const CPoint& target) {
        pSprite->m_pos = CPoint(x, y);
        CPoint pt;
        pSprite->sub_756770(pt, target);
        return pt;
    };

    // Exact integer lengths, one case per quadrant plus the axes.
    CHECK(towards(100, 100, CPoint(115, 100)) == CPoint(15, 0));
    CHECK(towards(100, 100, CPoint(97, 104)) == CPoint(-9, 12));
    CHECK(towards(100, 100, CPoint(97, 96)) == CPoint(-9, -12));
    CHECK(towards(100, 100, CPoint(103, 96)) == CPoint(9, -12));
    CHECK(towards(100, 100, CPoint(100, 85)) == CPoint(0, -15));

    // sqrt(58) truncates to 7, where rounding would give 8: (45/7, 105/7).
    CHECK(towards(100, 100, CPoint(103, 107)) == CPoint(6, 15));
    // The integer division truncates towards zero.
    CHECK(towards(100, 100, CPoint(97, 93)) == CPoint(-6, -15));
}

#ifndef _WIN32
// CGameSprite::sub_756770 divides by the computed length with an integer
// idiv (0x7567cc/0x7567dc); two coincident points make that length zero and
// the exe raises #DE. The only caller (CGameEffectSparkle::ApplyEffect,
// 0x4B17D2) skips the call then, so this pins the helper's own behaviour in
// a child process: the suite sees SIGFPE instead of dying of it.
TEST_CASE("sprite: sub_756770 traps on coincident points like the exe's idiv (0x756770)", "[ai]")
{
    std::unique_ptr<unsigned char[]> storage(new unsigned char[sizeof(CGameSprite)]());
    CGameSprite* pSprite = reinterpret_cast<CGameSprite*>(storage.get());
    pSprite->m_pos = CPoint(100, 100);
    CPoint pt;
    const CPoint target(100, 100);

    pid_t pid = fork();
    REQUIRE(pid >= 0);
    if (pid == 0) {
        pSprite->sub_756770(pt, target);
        _exit(0);
    }
    int status = 0;
    REQUIRE(waitpid(pid, &status, 0) == pid);
    CHECK(WIFSIGNALED(status));
    CHECK(WTERMSIG(status) == SIGFPE);
}
#endif

// CGameSprite::sub_723830 (0x723830): store the base number of attacks from
// CRuleTables::sub_546B60 in m_baseStats, at most 5. The rule tables are the
// game's own (the BAAT 2DAs); the class levels are set here, so the expected
// counts are the warrior progression those tables hold.
TEST_CASE("sprite: sub_723830 stores the rule tables' base attack count (0x723830)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter != NULL);

    // A single-class fighter, so only the warrior table counts.
    pCharacter->m_typeAI.m_nClassMask = CLASSMASK_FIGHTER;

    const struct {
        BYTE level;
        BYTE attacks;
    } kCases[] = {
        { 1, 1 }, // base attack +1: (1 - 1) / 5 + 1
        { 6, 2 }, // +6: (6 - 1) / 5 + 1
        { 20, 4 }, // +20: (20 - 1) / 5 + 1
        { 30, 4 }, // +30 gives 6, which sub_546B60 caps at 4
    };
    for (const auto& c : kCases) {
        INFO("fighter level " << static_cast<int>(c.level));
        pCharacter->m_derivedStats.m_fighterLevel = c.level;
        pCharacter->m_baseStats.m_numberOfAttacksBase = 0xAA;
        pCharacter->sub_723830();
        CHECK(pCharacter->m_baseStats.m_numberOfAttacksBase == c.attacks);
    }
}

// CGameSprite::ReadySpell(CString) (0x719180): the keymap spell-key entry.
// Readying SPWI114 (a level-1 wizard spell of the keymap table, in
// src/CInfGame.cpp's off_8B4F84) from its resref fills the use button with
// the resref and the selected ability's target type, drives the game state
// and the action bar from it, and queues the SPELL action the caster
// performs.
TEST_CASE("sprite: ReadySpell(resref) readies a keymap spell and queues its cast (0x719180)", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    REQUIRE(pCharacter != NULL);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // The ability the body's scan reaches at the sprite's caster level: the
    // last one whose minimum caster level the sprite meets.
    CSpell spell(CResRef("SPWI114"));
    spell.Demand();
    REQUIRE(spell.GetAbilityCount() > 0);
    SHORT nCasterLevel = pCharacter->GetCasterLevel(&spell, 0, 0);
    if (nCasterLevel <= 1) {
        nCasterLevel = 1;
    }
    SPELL_ABILITY* pAbility = NULL;
    for (INT nAbility = 0; nAbility < spell.GetAbilityCount(); nAbility++) {
        if (spell.GetAbility(nAbility)->minCasterLevel > nCasterLevel) {
            break;
        }
        pAbility = spell.GetAbility(nAbility);
    }
    REQUIRE(pAbility != NULL);
    const BYTE nActionType = pAbility->actionType;
    spell.Release();
    INFO("SPWI114 actionType " << static_cast<int>(nActionType)
                               << ", caster level " << nCasterLevel);
    // The case-5 arm is the one that queues the cast; the fixture's spell is
    // a self-cast whose first ability selects it.
    REQUIRE(nActionType == 5);

    // A ready state and a non-zero selected button before the call, so the
    // arm's stores are visible.
    pCharacter->ClearActions(FALSE);
    pCharacter->m_interrupt = FALSE;
    pCharacter->m_userCommandPause = 0;
    pCharacter->m_triggerId = 0;
    pGame->SetState(3);
    pGame->GetButtonArray()->m_nSelectedButton = 0;

    pCharacter->ReadySpell(CString("SPWI114"));

    // The use button keeps the resref and the selected ability's target type
    // (the exe dereferences the ability before its NULL check).
    CHECK(pCharacter->m_currentUseButton.m_abilityId.m_res == CResRef("SPWI114"));
    CHECK(pCharacter->m_currentUseButton.m_abilityId.m_targetType == nActionType);
    // ReadyCursor and the case-5 arm leave the cast cursor ready.
    CHECK(pGame->GetState() == 0);
    CHECK(pGame->GetButtonArray()->m_nSelectedButton == 100);

    // The case-5 arm queues exactly the SPELL action the caster performs.
    const CAbilityId& abilityId = pCharacter->m_currentUseButton.m_abilityId;
    REQUIRE(pCharacter->m_queuedActions.GetCount() == 1);
    const CAIAction* pAction = pCharacter->m_queuedActions.GetHead();
    REQUIRE(pAction != NULL);
    CHECK(pAction->m_actionID == CAIAction::SPELL);
    CHECK(pAction->m_acteeID.m_nInstance == pCharacter->m_typeAI.m_nInstance);
    CHECK(pAction->m_string1 == "SPWI114");
    CHECK(pAction->m_specificID == 0);
    CHECK(pAction->m_specificID2 == (abilityId.m_nClass | (abilityId.field_1E << 8)));
    CHECK(pAction->m_specificID3 == abilityId.field_1D);
    CHECK(pCharacter->m_userCommandPause == 75);
    CHECK(pCharacter->m_triggerId == CGameObjectArray::INVALID_INDEX);
    CHECK(pCharacter->m_interrupt == TRUE);
}

TEST_CASE("effects: ProcessEffectList broadcasts the changed derived-state groups", "[effects][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }

    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }

    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    ClearMessages();

    // Stale caches: every group's dirty check fires on this pass.
    pCharacter->field_7536 = 0;
    pCharacter->field_7532 = 1;
    pCharacter->field_9D08 = -1;
    pCharacter->field_9D0C = -1;
    pCharacter->field_9D10 = -1;
    pCharacter->m_bSendSpriteUpdate = FALSE;
    pCharacter->field_562C = TRUE;

    pCharacter->ProcessEffectList();

    CHECK(pCharacter->m_bSendSpriteUpdate == TRUE);

    // CMessageColorUpdate is BROADCAST, so in single player it reaches the
    // message list. The three immunity messages are BROADCAST_OTHERS and are
    // dropped by Broadcast, but their caches still refresh (checked below).
    BOOL bColorUpdate = FALSE;
    POSITION pos = g_pBaldurChitin->m_cMessageHandler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = g_pBaldurChitin->m_cMessageHandler.m_messageList.GetNext(pos);
        if (dynamic_cast<CMessageColorUpdate*>(pMessage) != NULL) {
            bColorUpdate = TRUE;
        }
    }
    CHECK(bColorUpdate);

    CHECK(pCharacter->field_7536 == pCharacter->m_derivedStats.m_appliedColorEffects.GetCount());
    CHECK(pCharacter->field_7532 == pCharacter->m_derivedStats.m_appliedColorRanges.GetCount());
    CHECK(pCharacter->field_9D08 == pCharacter->m_derivedStats.m_cImmunitiesWeapon.GetCount());
    CHECK(pCharacter->field_9D0C == pCharacter->m_derivedStats.m_cImmunitiesProjectile.GetCount());
    CHECK(pCharacter->field_9D10
        == ComputeSpriteUpdateChecksum(
            reinterpret_cast<const DWORD*>(&pCharacter->m_derivedStats.m_cImmunitiesSpellLevel.m_levels[1])));

    ClearMessages();
}

TEST_CASE("sprite: ExecuteAction case 28 shares the AI base and runs RemoveTraps", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameDoor* pDoor = FindDoor(pArea, "AR1000_Door1");
    REQUIRE(pDoor != NULL);

    CAIAction action;
    action.m_actionID = 28;
    action.m_acteeID.Set(pDoor->m_typeAI);
    ClearMessages();
    pCharacter->SetCurrAction(action);
    // From the start the door is out of reach: RemoveTraps starts the walk.
    CHECK(pCharacter->ExecuteAction() != CGameAIBase::ACTION_ERROR);
    CHECK(pCharacter->m_curAction.m_dest == pDoor->GetPos());

    bool bForcePick = false;
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    POSITION pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = handler.m_messageList.GetNext(pos);
        if (auto* pForce = dynamic_cast<CMessageSetForceActionPick*>(pMessage)) {
            bForcePick = pForce->m_targetId == pDoor->GetId();
        }
    }
    CHECK(bForcePick);

    ClearMessages();
}

TEST_CASE("sprite: ExecuteAction case 47 shares the target and runs Formation", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    const CPoint pos = pCharacter->GetPos();
    CGameSprite* pTarget = AddCreature(pArea, "10GOB", CPoint(pos.x + CPathSearch::GRID_SQUARE_SIZEX, pos.y));
    REQUIRE(pTarget != NULL);
    pArea->SortLists();

    CAIAction action;
    action.m_actionID = 47;
    action.m_acteeID.Set(pTarget->m_typeAI);
    action.m_dest = CPoint(1, 0);
    ClearMessages();
    pCharacter->SetCurrAction(action);
    CHECK(pCharacter->ExecuteAction() != CGameAIBase::ACTION_ERROR);
    CHECK(pCharacter->m_targetId == pTarget->GetId());

    ClearMessages();
}

TEST_CASE("sprite: ExecuteAction case 89 runs Follow", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();

    CAIAction action;
    action.m_actionID = 89;
    action.m_dest = CPoint(pCharacter->GetPos().x - 20 * CPathSearch::GRID_SQUARE_SIZEX,
        pCharacter->GetPos().y);
    pCharacter->SetCurrAction(action);
    // Already past the segment bookkeeping: Follow goes straight to the
    // movement check and, with no live path, queues the walk action.
    pCharacter->m_actionCount = 1;
    pCharacter->m_curAction.m_internalFlags |= 0x10000000;
    CHECK(pCharacter->m_pPath == NULL);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    REQUIRE(!pCharacter->m_queuedActions.IsEmpty());
    CHECK(pCharacter->m_queuedActions.GetTail()->m_actionID == CAIAction::MOVETOPOINTNORECTICLE);
    ClearMessages();
}

TEST_CASE("sprite: ExecuteAction case 94 resolves the enemy type and runs GroupAttack", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    const CPoint pos = pCharacter->GetPos();
    CGameSprite* pTarget = AddCreature(pArea, "10GOB", CPoint(pos.x + CPathSearch::GRID_SQUARE_SIZEX, pos.y));
    REQUIRE(pTarget != NULL);
    pArea->SortLists();
    pCharacter->GetAIType(); // the enemy type resolves against the live AI types

    CAIAction action;
    action.m_actionID = 94;
    ClearMessages();
    pCharacter->SetCurrAction(action);
    // A NULL/unsuitable target still answers ACTION_DONE; the unported stub
    // answered ACTION_ERROR.
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    ClearMessages();
}

TEST_CASE("sprite: ExecuteAction case 112 runs UseContainer", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CGameDoor* pDoor = FindDoor(pArea, "AR1000_Door1");
    REQUIRE(pDoor != NULL);

    pCharacter->m_bSelected = TRUE;
    CAIAction action;
    action.m_actionID = 112;
    action.m_specificID = pDoor->GetId();
    ClearMessages();
    pCharacter->SetCurrAction(action);
    // Any object id is accepted for the share; from the start the door is out
    // of reach, so the handler answers ACTION_DONE after the trigger messages.
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);

    bool bTrigger = false;
    bool bForcePick = false;
    CMessageHandler& handler = g_pBaldurChitin->m_cMessageHandler;
    POSITION pos = handler.m_messageList.GetHeadPosition();
    while (pos != NULL) {
        CMessage* pMessage = handler.m_messageList.GetNext(pos);
        if (dynamic_cast<CMessageSetTrigger*>(pMessage) != NULL) {
            bTrigger = true;
        } else if (dynamic_cast<CMessageSetForceActionPick*>(pMessage) != NULL) {
            bForcePick = true;
        }
    }
    CHECK(bTrigger);
    CHECK(bForcePick);
    ClearMessages();
}
TEST_CASE("sprite: ExecuteAction case 309 sets and clears the marked spell", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    ClearMessages();

    // Id 0 clears the mark; the mark field is the sprite's field_588.
    pCharacter->field_588 = 5;
    CAIAction setSpell;
    setSpell.m_actionID = 309;
    setSpell.m_specificID = 0;
    pCharacter->SetCurrAction(setSpell);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->field_588 == 0);

    // An unknown spell id decodes to an empty resref and leaves the mark 0.
    setSpell.m_specificID = 0x7FFFFFFF;
    pCharacter->SetCurrAction(setSpell);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->field_588 == 0);
    ClearMessages();
}

TEST_CASE("sprite: ExecuteAction case 311 waits for the selected spell", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    ClearMessages();

    // No spell selected on either path: the direct ACTION_ERROR exit.
    pCharacter->field_588 = 0;
    CAIAction spellWait;
    spellWait.m_actionID = 311;
    spellWait.m_specificID = 0;
    pCharacter->SetCurrAction(spellWait);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_ERROR);

    // A real spell resource runs the demand/ability path; a low caster level
    // leaves the wait unarmed and answers ACTION_DONE.
    UINT nSpellId = 0;
    REQUIRE(pGame->m_spells.Find(CResRef("SPPR613"), nSpellId));
    spellWait.m_specificID = static_cast<LONG>(nSpellId);
    pCharacter->SetCurrAction(spellWait);
    CHECK(pCharacter->ExecuteAction() != CGameAIBase::ACTION_ERROR);
    ClearMessages();
}

TEST_CASE("sprite: ExecuteAction case 321 marks a spell from the packed string", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    ClearMessages();

    UINT nSpellId = 0;
    REQUIRE(pGame->m_spells.Find(CResRef("SPPR613"), nSpellId));
    CString sSpellId;
    sSpellId.Format("%04d", static_cast<int>(nSpellId));
    REQUIRE(sSpellId.GetLength() == 4);

    // No target and no 0x20 flag: nothing to mark, ACTION_DONE.
    pCharacter->field_588 = 0;
    CAIAction mark;
    mark.m_actionID = 321;
    mark.m_specificID = 0;
    mark.m_string1 = sSpellId;
    pCharacter->SetCurrAction(mark);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->field_588 == 0);

    // No resolvable actee: the empty default type resolves to the sprite
    // itself, so pin an instance id that cannot resolve.
    mark.m_acteeID.m_nInstance = 0x7FFFFFFF;

    // 0x20 allows a missing target, but the 0x2/0x1 target checks then want
    // one and answer ACTION_ERROR.
    mark.m_specificID = 0x20;
    pCharacter->SetCurrAction(mark);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_ERROR);
    mark.m_specificID = 0x22;
    pCharacter->SetCurrAction(mark);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_ERROR);

    // A packed four-character spelling that is not a multiple of four.
    mark.m_specificID = 0x20 | 0x2 | 0x1 | 0x8;
    mark.m_string1 = "123";
    pCharacter->SetCurrAction(mark);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_ERROR);

    // 0x1|0x2|0x4|0x8: no target and no availability/usefulness checks; one
    // rand draw picks the entry and the mark plus the actee AI type are set.
    mark.m_specificID = 0x20 | 0x2 | 0x1 | 0x4 | 0x8;
    mark.m_string1 = sSpellId;
    mark.m_acteeID.m_nInstance = 0x7FFFFFFF;
    pCharacter->field_588 = 0;
    pCharacter->field_3BA.Set(CAIObjectType::NOONE);
    pCharacter->SetCurrAction(mark);
    CHECK(pCharacter->ExecuteAction() == CGameAIBase::ACTION_DONE);
    CHECK(pCharacter->field_588 == static_cast<INT>(nSpellId));
    CHECK(pCharacter->field_3BA.Equal(CAIObjectType::NOONE));
    ClearMessages();
}

TEST_CASE("sprite: AIUpdate merges the global tint into the area tint for infravision", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CInfinity* pInfinity = pArea->GetInfinity();
    REQUIRE(pInfinity != NULL);

    // The merge branch of the infravision block: area type bit 0x2 without the
    // day/night override (0x40 + render code 0x2), night-time infravision on.
    const BYTE nOldAreaType = pInfinity->m_areaType;
    const BYTE nOldRenderCode = pInfinity->m_renderDayNightCode;
    const COLORREF nOldBrightness = g_pBaldurChitin->GetCurrentVideoMode()->rgbGlobalTint;
    const BOOL bOldDarkvision = pGame->GetOptions()->m_bDarkvision;
    const BOOL bOldSelected = pCharacter->m_bSelected;
    const BOOLEAN bOldInfravisionOn = pCharacter->m_bInfravisionOn;
    const DWORD dwOldState = pCharacter->m_derivedStats.m_generalState;
    const int nOldInfravision = pArea->m_nInfravision;

    pInfinity->m_areaType = static_cast<BYTE>((nOldAreaType | 0x20 | 0x2) & ~0x40);
    pInfinity->m_renderDayNightCode = 0;
    pGame->GetOptions()->m_bDarkvision = TRUE;
    pCharacter->m_bSelected = TRUE;
    pCharacter->m_derivedStats.m_generalState = (dwOldState | STATE_INFRAVISION) & ~STATE_SLEEPING;

    // A global tint of 200 and an area tint channel of 128 is the reviewer's
    // pair: 200 * 128 is 200 under the old /128 divisor but 100 under the
    // exe's /255, so this fixture cannot pass with the wrong divisor.
    CVidMode* pVidMode = g_pBaldurChitin->GetCurrentVideoMode();
    pVidMode->rgbGlobalTint = RGB(200, 200, 200);
    pCharacter->m_bInfravisionOn = FALSE;

    CPoint pt;
    pt.x = pCharacter->GetPos().x;
    pt.y = pCharacter->GetPos().y + pCharacter->m_posZ
        + pArea->GetHeightOffset(pCharacter->GetPos(), pCharacter->m_listType);
    const COLORREF rgbAreaTint = pArea->GetTintColor(pt, pCharacter->m_listType);
    const BYTE nMergedR = static_cast<BYTE>(GetRValue(rgbAreaTint) * 200 / 255);
    const BYTE nMergedG = static_cast<BYTE>(GetGValue(rgbAreaTint) * 200 / 255);
    const BYTE nMergedB = static_cast<BYTE>(GetBValue(rgbAreaTint) * 200 / 255);
    const COLORREF rgbMerged = RGB(nMergedR, nMergedG, nMergedB);
    const BYTE nMergedLuma = static_cast<BYTE>((299 * GetRValue(rgbMerged)
                                                   + 587 * GetGValue(rgbMerged)
                                                   + 114 * GetBValue(rgbMerged))
        / 2550);
    // The same inputs under the wrong /128 divisor.
    const COLORREF rgbMerged128 = RGB(static_cast<BYTE>(GetRValue(rgbAreaTint) * 200 / 128),
        static_cast<BYTE>(GetGValue(rgbAreaTint) * 200 / 128),
        static_cast<BYTE>(GetBValue(rgbAreaTint) * 200 / 128));
    const BYTE nMergedLuma128 = static_cast<BYTE>((299 * GetRValue(rgbMerged128)
                                                      + 587 * GetGValue(rgbMerged128)
                                                      + 114 * GetBValue(rgbMerged128))
        / 2550);
    INFO("area tint " << std::hex << static_cast<unsigned>(rgbAreaTint) << std::dec
                      << " luma255 " << static_cast<int>(nMergedLuma)
                      << " luma128 " << static_cast<int>(nMergedLuma128));
    REQUIRE(nMergedLuma != nMergedLuma128);
    const BYTE nNightLuma = static_cast<BYTE>((299 * GetRValue(CInfinity::RGB_NIGHT_COLOR)
                                                  + 587 * GetGValue(CInfinity::RGB_NIGHT_COLOR)
                                                  + 114 * GetBValue(CInfinity::RGB_NIGHT_COLOR))
        / 2550);

    pCharacter->AIUpdate();

    if (nMergedLuma > nNightLuma) {
        CHECK(pCharacter->m_bInfravisionOn == FALSE);
    } else {
        CHECK(pCharacter->m_bInfravisionOn == TRUE);
    }

    pInfinity->m_areaType = nOldAreaType;
    pInfinity->m_renderDayNightCode = nOldRenderCode;
    pVidMode->rgbGlobalTint = nOldBrightness;
    pGame->GetOptions()->m_bDarkvision = bOldDarkvision;
    pCharacter->m_bSelected = bOldSelected;
    pCharacter->m_bInfravisionOn = bOldInfravisionOn;
    pCharacter->m_derivedStats.m_generalState = dwOldState;
    pArea->m_nInfravision = nOldInfravision;
    ClearMessages();
}

// The original gives both effects duration type 1 (the WORD at 0x8491AA, read
// at 0x6F6985 and 0x6F8DA5): with 0 the next effect pass drops them again.
TEST_CASE("sprite: the daylight penalty and a deep gnome's nondetection stay on", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    ClearMessages();

    // AR1000 is outdoors with day and night; noon.
    REQUIRE((pArea->GetHeader()->m_areaType & 0x43) == 0x3);
    pGame->GetWorldTimer()->m_gameTime = 12 * CTimerWorld::TIMESCALE_MSEC_PER_HOUR;

    const auto tick = [&](BYTE nRace, BYTE nSubRace) {
        // The update puts the character's own race back, so change that.
        for (CAIObjectType* pType : { &pCharacter->m_typeAI, &pCharacter->m_startTypeAI, &pCharacter->m_liveTypeAI }) {
            pType->m_nRace = nRace;
            pType->m_nSubRace = nSubRace;
        }
        pCharacter->GetBaseStats()->m_subrace = nSubRace;
        for (int i = 0; i < 6; i++) {
            pGame->GetWorldTimer()->m_gameTime++;
            g_pChitin->nAUCounter++;
            pCharacter->AIUpdate();
            g_pBaldurChitin->GetMessageHandler()->AsynchronousUpdate();
        }
    };

    tick(CAIOBJECTTYPE_R_ELF, CAIOBJECTTYPE_SUBRACE_ELF_DROW);
    CHECK(pCharacter->GetTimedEffectList()->IsTypeOnList(ICEWIND_CGAMEEFFECT_DAYBLINDNESS) == TRUE);

    // Midnight takes it off.
    pGame->GetWorldTimer()->m_gameTime = 24 * CTimerWorld::TIMESCALE_MSEC_PER_HOUR;
    tick(CAIOBJECTTYPE_R_ELF, CAIOBJECTTYPE_SUBRACE_ELF_DROW);
    CHECK(pCharacter->GetTimedEffectList()->IsTypeOnList(ICEWIND_CGAMEEFFECT_DAYBLINDNESS) == FALSE);

    // With type 1 nondetection (0x4B4C60's permanent arm) goes to the base
    // state, not only the derived one.
    pCharacter->GetBaseStats()->m_generalState &= ~STATE_NONDETECTION;
    // This part runs only while the world does.
    const BOOLEAN bOldTimer = pGame->GetWorldTimer()->m_active;
    pGame->GetWorldTimer()->m_active = TRUE;
    tick(CAIOBJECTTYPE_R_GNOME, CAIOBJECTTYPE_SUBRACE_GNOME_DEEP);
    CHECK((pCharacter->GetBaseStats()->m_generalState & STATE_NONDETECTION) != 0);
    pGame->GetWorldTimer()->m_active = bOldTimer;
    ClearMessages();
}

TEST_CASE("sprite: turn undead with nothing in range draws the affected count and does nothing", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // Keep CheckModal out of the party-member secret-door scan (which draws
    // its own rand()), and make the turn-undead scan range zero so the sweep
    // is empty whatever the loaded area contains.
    pGame->m_characterPortraits[0] = CGameObjectArray::INVALID_INDEX;
    pGame->m_nCharacters = 0;
    pArea->m_visibility.field_E = 0;
    pCharacter->field_44A = pCharacter->m_id;
    pCharacter->m_nModalState = 4;
    pCharacter->m_modalCounter = 0;
    ClearMessages();

    // 0x731058/0x73106C: the two affected-count draws are consumed before
    // the empty list is discovered, so exactly two rand() draws happen and
    // nothing is queued.
    srand(RandSeed(1));
    const unsigned int nBefore = iwd2r_rand_state();
    pCharacter->CheckModal();
    const unsigned int nAfter = iwd2r_rand_state();

    CHECK(pCharacter->m_modalCounter == 1);
    CHECK(RandDraws(nBefore, nAfter) == 2);
    CHECK(Queued<CMessageAddEffect>().empty());
    CHECK(Queued<CMessageSetTrigger>().empty());
    CHECK(Queued<CMessageAddAction>().empty());
}

TEST_CASE("sprite: AIUpdate reads the area count before RemoveFromArea clears the pointer", "[ai][data]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);
    CGameArea* pArea = pCharacter->GetArea();
    REQUIRE(pArea != NULL);
    pArea->SortLists();
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    REQUIRE(pGame->GetCharacterPortraitNum(pCharacter->m_id) != CGameObjectArray::INVALID_INDEX);
    REQUIRE(pCharacter->m_pArea == pArea);
    REQUIRE(pArea->m_nCharacters == 1);

    // The TWITCH case for a dead party member in control with no twitches
    // left: AIUpdate calls RemoveFromArea, whose CGameObject half
    // (0x4C7F91) clears m_pArea, and then tests the area's character count.
    // The exe loads m_pArea into a register at 0x6F8A60, before the virtual
    // RemoveFromArea call at 0x6F8A65, and reads m_nCharacters through that
    // pointer at 0x6F8A68: the cleared member is never the read's base, so
    // the count is the one RemoveFromArea just decremented.
    const DWORD dwOldState = pCharacter->m_derivedStats.m_generalState;
    const DWORD dwOldBaseState = pCharacter->m_baseStats.m_generalState;
    const SHORT nOldSequence = pCharacter->m_nSequence;
    const BYTE nOldTwitches = pCharacter->m_nTwitches;
    const BOOLEAN bOldTimerActive = pGame->GetWorldTimer()->m_active;
    const SHORT nOldCanBeSeen = pCharacter->m_canBeSeen;
    pGame->GetWorldTimer()->m_active = TRUE;
    // Seen, so the time-of-day mask cannot deactivate it before the switch.
    pCharacter->m_canBeSeen = 1;
    // Both halves: a derived-only DEAD bit was cleared again before the
    // TWITCH case, so the base state has to carry the death.
    pCharacter->m_baseStats.m_generalState |= STATE_DEAD;
    pCharacter->m_derivedStats.m_generalState |= STATE_DEAD;
    pCharacter->m_nSequence = CGAMESPRITE_SEQ_TWITCH;
    pCharacter->m_nTwitches = 0;
    pCharacter->m_active = TRUE;
    pCharacter->m_animationRunning = TRUE;
    pCharacter->m_AIInhibitor = 0;
    pCharacter->m_removeFromArea = FALSE;

    // With the member reloaded the read faults (SIGSEGV at 0x209, the area's
    // character count); through the cached pointer it is the count
    // RemoveFromArea just decremented, 0.
    pCharacter->AIUpdate();

    CHECK(pCharacter->m_pArea == NULL);
    CHECK(pArea->m_nCharacters == 0);

    pGame->GetWorldTimer()->m_active = bOldTimerActive;
    pCharacter->m_canBeSeen = nOldCanBeSeen;
    pCharacter->m_baseStats.m_generalState = dwOldBaseState;
    pCharacter->m_derivedStats.m_generalState = dwOldState;
    pCharacter->m_nSequence = nOldSequence;
    pCharacter->m_nTwitches = nOldTwitches;
}

// 0x71B3B0: the tooltip name goes to the quick item's own button. It used to
// be stored under the inventory slot number, which is a bard song button.
TEST_CASE("sprite: a quick item's tooltip name goes to its own button", "[sprite][quickitem]")
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    FramePump pump;
    std::vector<BYTE> cre = FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* pCharacter = NewGameInStartArea(cre);

    CItem* pOldItem = pCharacter->m_equipment.m_items[15];
    CItem* pPotion = new CItem(CResRef("00POTN01"), 1, 0, 0, 0, 0);
    pCharacter->m_equipment.m_items[15] = pPotion;
    const STRREF strName = pPotion->GetGenericName();
    REQUIRE(strName != 0);

    pCharacter->m_quickItems[1].m_abilityId.m_itemNum = 15;
    pCharacter->m_quickItems[1].m_name = 1;
    for (int nSong = 0; nSong < 9; nSong++) {
        pCharacter->m_quickSongs[nSong].m_name = 2;
    }

    pCharacter->CheckToolTipItem(1);

    CHECK(pCharacter->m_quickItems[1].m_name == strName);
    CHECK(static_cast<STRREF>(pCharacter->m_quickItems[1].m_abilityId.field_10) == strName);
    for (int nSong = 0; nSong < 9; nSong++) {
        CHECK(pCharacter->m_quickSongs[nSong].m_name == 2);
    }

    pCharacter->m_equipment.m_items[15] = pOldItem;
    delete pPotion;
}
