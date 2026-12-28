// Lists that are walked while what the walk calls takes nodes, or the whole
// list, away. The memory-checking build (IWD2R_SANITIZE) sees the freed
// memory; the plain build sees what the tests CHECK.

#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CAIAction.h"
#include "CAICondition.h"
#include "CAIResponse.h"
#include "CAIScript.h"
#include "CAITrigger.h"
#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenLoad.h"
#include "CScreenMap.h"
#include "CScreenSave.h"
#include "CScreenStore.h"
#include "CStore.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVisualEffect.h"
#include "engine_world.h"

#include <atomic>
#include <chrono>
#include <climits>
#include <string>
#include <thread>
#include <vector>

namespace {

CGameSprite* MakeSprite()
{
    CCreatureFile file;
    file.SetResRef(CResRef("CHARBASE"), TRUE, TRUE);
    BYTE* pData = file.GetData();
    REQUIRE(pData != NULL);
    std::vector<BYTE> bytes(pData, pData + file.GetDataSize());
    file.Release();
    return new CGameSprite(bytes.data(), static_cast<LONG>(bytes.size()), 0, 0, static_cast<DWORD>(-1), 0, 0, INT_MAX,
        CPoint(-1, -1), 0);
}

#define REQUIRE_ENGINE()                                        \
    do {                                                        \
        if (engine_world::DataDir() == nullptr) {               \
            SKIP("[iwd2r-skip] IWD2_DATA unset");               \
        }                                                       \
        std::string error;                                      \
        const bool bStarted = engine_world::StartEngine(error); \
        INFO(error);                                            \
        REQUIRE(bStarted);                                      \
    } while (0)

// A block without triggers, so it always holds.
void AddBlock(CAIScript* pScript, std::initializer_list<CAIAction> actions)
{
    CAIResponse response;
    response.m_weight = 100;
    for (const CAIAction& action : actions) {
        response.Add(action);
    }
    CAIResponseSet set;
    set.Add(response);
    pScript->Add(CAICondition(), set);
}

CGameEffect* MakeSetScript(SHORT nLevel)
{
    ITEM_EFFECT effect;
    memset(&effect, 0, sizeof(effect));
    effect.effectID = CGAMEEFFECT_SETAISCRIPT;
    effect.dwFlags = nLevel;
    effect.durationType = 1;
    effect.probabilityUpper = 100;
    return CGameEffect::DecodeEffect(&effect, CPoint(-1, -1), -1, CPoint(-1, -1));
}

const SHORT ENEMY = 10;

class Control : public CUIControlBase {
public:
    using CUIControlBase::CUIControlBase;
    void InvalidateRect() override { }
    BOOL Render(BOOL) override { return FALSE; }
};

}

TEST_CASE("walks: a script whose instant action takes the script away is read to its end", "[walks][data]")
{
    REQUIRE_ENGINE();
    REQUIRE(g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_lSCRINST.Find(ENEMY) != NULL);
    CGameSprite* pSprite = MakeSprite();
    CTypedPtrList<CPtrList, CAITrigger*> triggers;

    // Enemy() ends the creature's script effects, and the end of such an
    // effect gives its level an empty script.
    const SHORT nLevel = 4;
    CAIScript* pScript = new CAIScript();
    AddBlock(pScript, { CAIAction(ENEMY, 0), CAIAction(CAIAction::CONTINUE, 0) });
    AddBlock(pScript, { CAIAction(61, 7) });
    pSprite->SetScript(nLevel, pScript);
    pSprite->m_timedEffectList.AddTail(MakeSetScript(nLevel));

    CAIResponse* pResponse = pScript->FindKeeping(triggers, pSprite);
    CHECK(pSprite->m_combatScript != pScript);
    CHECK(pSprite->m_combatScript->m_caList.IsEmpty());
    REQUIRE(pResponse != NULL);
    CHECK(pResponse->m_responseSetNum == 2);
    CHECK(pResponse->InList(61));
    delete pResponse;

    delete pSprite;
}

TEST_CASE("walks: a script that takes a later one away does not leave it to be read", "[walks][data]")
{
    REQUIRE_ENGINE();
    CGameSprite* pSprite = MakeSprite();

    CAIScript* pFirst = new CAIScript();
    AddBlock(pFirst, { CAIAction(ENEMY, 0), CAIAction(CAIAction::CONTINUE, 0) });
    CAIScript* pLater = new CAIScript();
    AddBlock(pLater, { CAIAction(CAIAction::NO_ACTION, 0), CAIAction(CAIAction::CONTINUE, 0) });
    pSprite->SetScript(1, pFirst);
    pSprite->SetScript(4, pLater);
    pSprite->m_timedEffectList.AddTail(MakeSetScript(4));

    pSprite->m_nLastActionReturn = CGameAIBase::ACTION_DONE;
    pSprite->ProcessPendingTriggers();
    CHECK(pSprite->m_special1Script == pFirst);
    CHECK(pSprite->m_combatScript != pLater);
    CHECK(pSprite->m_typeAI.m_nEnemyAlly == CAIObjectType::EA_ENEMY);

    delete pSprite;
}

TEST_CASE("walks: a lasting effect that acts while the world stands still lets go of its list first", "[walks][data]")
{
    REQUIRE_ENGINE();
    CGameSprite* pSprite = MakeSprite();
    CTimerWorld* pTimer = g_pBaldurChitin->GetObjectGame()->GetWorldTimer();
    const auto bActive = pTimer->m_active;
    const auto nGameTime = pTimer->m_gameTime;
    pTimer->m_active = FALSE;
    pTimer->m_gameTime = 10000;
    pSprite->m_bAllowEffectListCall = TRUE;

    // Opcode 434 twice with a spell whose effects last (EFFBBR's fatigue), as a
    // rest or a journey made in pause finds them (CompressTime). What they add
    // runs the effect list at once while the time is stopped, and that makes
    // the derived stats anew and this list with them.
    CTypedPtrList<CPtrList, CPersistantEffect*>& list = pSprite->m_derivedStats.m_cRegeneratedPersistantEffectList;
    for (int n = 0; n < 2; n++) {
        CPersistantEffect84C4C4* pEffect = new CPersistantEffect84C4C4("EFFBBR", 100, 10000, 0);
        pEffect->m_sourceID = pSprite->m_id;
        pEffect->field_29[0] = 0;
        list.AddTail(pEffect);
    }
    pTimer->m_gameTime = 10050;

    pSprite->HandlePersistantEffects(50);
    CHECK(pSprite->m_bAllowEffectListCall == TRUE);
    CHECK(pSprite->field_72A2 == 0);
    // Both acted: twice the three effects of the spell.
    CHECK(pSprite->m_timedEffectList.GetCount() == 6);
    CHECK(list.IsEmpty());

    pTimer->m_active = bActive;
    pTimer->m_gameTime = nGameTime;
    delete pSprite;
}

TEST_CASE("walks: a visual effect drops two marked animations in one pass", "[walks][data]")
{
    REQUIRE_ENGINE();
    CGameObjectArray* pArray = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    CVisualEffect* pEffect = new CVisualEffect();
    LONG ids[3];
    for (LONG& id : ids) {
        CVEFVidCell* pCell = new CVEFVidCell();
        REQUIRE(pArray->Add(&id, pCell, INFINITE) == CGameObjectArray::SUCCESS);
        pCell->m_id = id;
        pCell->m_bltFlagsExtra = 0;
        pEffect->m_activeAnimations.AddTail(id);
    }
    pEffect->SetAllDelete();
    pEffect->AIUpdate();
    CHECK(pEffect->m_activeAnimations.IsEmpty());

    for (LONG id : ids) {
        pArray->Delete(id, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE);
    }
    delete pEffect;
}

TEST_CASE("walks: a map note's flag is not taken from the panel while it is drawn", "[walks][data]")
{
    REQUIRE_ENGINE();
    CUIManager* pManager = g_pBaldurChitin->m_pEngineMap->GetManager();
    UI_PANELHEADER panelInfo = {};
    CUIPanel panel(pManager, &panelInfo);
    UI_CONTROL controlInfo = {};
    controlInfo.nID = 4711;
    panel.m_lControls.AddTail(new Control(&panel, &controlInfo, 0));

    // As CUIManager::Render holds it on the main thread while it walks the
    // panel's controls; the game thread deletes the note.
    std::atomic<bool> bRemoved { false };
    CSingleLock lock(&(pManager->field_36), TRUE);
    std::thread game([&] {
        panel.RemoveControl(4711);
        bRemoved = true;
    });
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    CHECK_FALSE(bRemoved);
    lock.Unlock();
    game.join();
    CHECK(panel.GetControl(4711) == NULL);
}

TEST_CASE("walks: the store's lines are not made anew while they are drawn", "[walks][data]")
{
    REQUIRE_ENGINE();
    CScreenStore* pScreen = g_pBaldurChitin->m_pEngineStore;
    CStore* pOldStore = pScreen->m_pStore;
    CStore* pOldBag = pScreen->m_pBag;
    pScreen->m_pStore = new CStore();
    pScreen->m_pBag = new CStore();

    void (*const steps[])(CScreenStore*) = {
        [](CScreenStore* p) { p->UpdateGroupItems(); },
        [](CScreenStore* p) { p->UpdateStoreItems(); },
        [](CScreenStore* p) { p->DestroyGroupItems(FALSE); },
        [](CScreenStore* p) { p->DestroyStoreItems(FALSE); },
    };
    for (auto step : steps) {
        pScreen->m_lGroupItems.AddTail(new CScreenStoreItem());
        pScreen->m_lStoreItems.AddTail(new CScreenStoreItem());
        const INT nLines = pScreen->m_lGroupItems.GetCount() + pScreen->m_lStoreItems.GetCount();

        // The main thread draws under the manager's lock, a click on a
        // portrait or a bag comes on the game thread.
        std::atomic<bool> bDone { false };
        CSingleLock lock(&(pScreen->GetManager()->field_36), TRUE);
        std::thread game([&] {
            step(pScreen);
            bDone = true;
        });
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
        CHECK_FALSE(bDone);
        CHECK(pScreen->m_lGroupItems.GetCount() + pScreen->m_lStoreItems.GetCount() == nLines);
        lock.Unlock();
        game.join();
        CHECK(pScreen->m_lGroupItems.GetCount() + pScreen->m_lStoreItems.GetCount() < nLines);
    }

    pScreen->DestroyGroupItems(FALSE);
    pScreen->DestroyStoreItems(FALSE);
    delete pScreen->m_pBag;
    delete pScreen->m_pStore;
    pScreen->m_pStore = pOldStore;
    pScreen->m_pBag = pOldBag;
}

template <class Screen, class Slot>
static void CheckSlotsAreFreedUnderTheLock(Screen* pScreen)
{
    REQUIRE(pScreen->m_nNumGameSlots == 0);
    pScreen->m_aGameSlots.SetSize(1);
    pScreen->m_aGameSlots[0] = new Slot();
    pScreen->m_nNumGameSlots = 1;

    std::atomic<bool> bDone { false };
    CSingleLock lock(&(pScreen->GetManager()->field_36), TRUE);
    std::thread game([&] {
        pScreen->FreeGameSlots();
        bDone = true;
    });
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    CHECK_FALSE(bDone);
    CHECK(pScreen->m_nNumGameSlots == 1);
    lock.Unlock();
    game.join();
    CHECK(pScreen->m_nNumGameSlots == 0);
    pScreen->m_aGameSlots.SetSize(0);
}

TEST_CASE("walks: the saves' pictures are not freed while they are drawn", "[walks][data]")
{
    REQUIRE_ENGINE();
    CheckSlotsAreFreedUnderTheLock<CScreenLoad, CScreenLoadGameSlot>(g_pBaldurChitin->m_pEngineLoad);
    CheckSlotsAreFreedUnderTheLock<CScreenSave, CScreenSaveGameSlot>(g_pBaldurChitin->m_pEngineSave);
}
