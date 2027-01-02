#include "render/follow_camera.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenWorld.h"
#include "platform/follow_camera.h"
#include "platform/replay.h"

#include <atomic>
#include <cmath>

extern CBaldurChitin* g_pBaldurChitin;

namespace render::follow_camera {

namespace follow = platform::follow_camera;

namespace {

    std::atomic<bool> g_byHand { false };
    follow::Glide g_glide;

    // Where the characters the view follows are, and whether one walks.
    struct Walkers {
        int count = 0;
        double x = 0;
        double y = 0;
        bool walking = false;
    };

    // The selected ones, or with selected false all that can be ordered about.
    Walkers Find(CInfGame* pGame, const CGameArea* pArea, bool selected)
    {
        Walkers found;
        for (SHORT n = 0; n < pGame->GetNumCharacters(); n++) {
            const LONG id = pGame->GetCharacterId(n);
            CGameObject* pObject = NULL;
            if (id == CGameObjectArray::INVALID_INDEX
                || pGame->GetObjectArray()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE) != CGameObjectArray::SUCCESS) {
                continue;
            }
            if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE && pObject->GetArea() == pArea) {
                CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
                if (pSprite->Orderable(FALSE) && (!selected || pSprite->m_bSelected)) {
                    found.count++;
                    found.x += pSprite->GetPos().x;
                    found.y += pSprite->GetPos().y;
                    found.walking |= pSprite->m_nSequence == CGameSprite::SEQ_WALK;
                }
            }
            pGame->GetObjectArray()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        }
        return found;
    }

}

void ByHand() { g_byHand = true; }

void Update(const CScreenWorld& world)
{
    const bool byHand = g_byHand.exchange(false);
    if (!follow::On() || platform::replay::Active()) {
        g_glide.Rest();
        return;
    }
    CInfGame* const pGame = g_pBaldurChitin->GetObjectGame();
    CGameArea* const pArea = pGame->GetVisibleArea();
    if (pArea == NULL) {
        g_glide.Rest();
        return;
    }
    // 9 is the pointer at an edge where the map ends.
    const auto scrolls = [](int nState) { return nState != 0 && nState != 9; };
    if (byHand || scrolls(pArea->m_nScrollState) || scrolls(pArea->m_nKeyScrollState)) {
        g_glide.ByHand();
    }
    if (!pGame->GetWorldTimer()->m_active) {
        return;
    }
    if ((pGame->GetGameSave()->m_mode & 0x1) == 0
        || pGame->GetGameSave()->m_cutScene
        || world.m_scrollLockId != CGameObjectArray::INVALID_INDEX
        || pArea->GetBattleSongCounter() > 0) {
        g_glide.Rest();
        return;
    }

    Walkers walkers = Find(pGame, pArea, true);
    if (walkers.count == 0) {
        walkers = Find(pGame, pArea, false);
    }
    if (walkers.count == 0) {
        g_glide.Rest();
        return;
    }
    CInfinity* const pView = pArea->GetInfinity();
    const CRect rView = pView->GetClearView();
    INT x = 0;
    INT y = 0;
    pView->GetViewPosition(x, y);
    const follow::Point to { walkers.x / walkers.count - rView.Width() / 2.0, walkers.y / walkers.count - rView.Height() / 2.0 };
    follow::Point next;
    if (g_glide.Step(walkers.walking, { static_cast<double>(x), static_cast<double>(y) }, to, &next)) {
        // As the view follows a creature in a scene (CScreenWorld::AsynchronousUpdate).
        pView->m_ptScrollDest.x = static_cast<LONG>(std::lround(next.x));
        pView->m_ptScrollDest.y = static_cast<LONG>(std::lround(next.y));
        pView->m_autoScrollSpeed = 0;
    }
}

}
