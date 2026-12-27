// IWD2EE's choice of how many levels a level-up takes (IEex_Key_State.lua:849,
// IEex_LevelUp_ExtraFeatListener). IEex lowers the creature's experience while
// the class panel is up; here the engine's own level count is cut to the
// choice instead, and the experience that is left offers the next level-up.
#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CDerivedStats.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CRuleTables.h"

#include "ui_logic.h"

namespace iwd2ee {
namespace {

    // Read once at start; the choice is the game thread's.
    bool g_chooseLevels = false;
    ui::LevelChoice g_choice;

} // namespace

void SetChooseLevels(bool enabled)
{
    g_chooseLevels = enabled;
}

void ResetLevelChoice()
{
    g_choice.Reset();
}

void OnLevelUpClassClick(BYTE nClass, CGameSprite* pSprite)
{
    CDerivedStats next;
    next = *pSprite->GetDerivedStats();
    const INT nLevel = next.m_nLevel;
    g_pBaldurChitin->GetObjectGame()->GetRuleTables().GetNextLevel(nClass, next, pSprite);
    g_choice.Click(nClass, next.m_nLevel - nLevel);
}

INT LevelsTaken(INT nAvailable)
{
    return g_chooseLevels ? g_choice.Take(nAvailable) : nAvailable;
}

void TakeChosenLevels(BYTE nClass, const CDerivedStats& oldStats, CDerivedStats& stats)
{
    const INT nAvailable = stats.m_nLevel - oldStats.m_nLevel;
    const INT nTaken = LevelsTaken(nAvailable);
    NoteLevelUp(nClass, nTaken);
    if (nTaken < nAvailable) {
        stats.SetClassLevel(nClass, static_cast<INT>(stats.GetClassLevel(nClass)) - (nAvailable - nTaken));
    }
}

} // namespace iwd2ee
