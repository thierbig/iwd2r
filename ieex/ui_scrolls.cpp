// The green overlay of IWD2EE on a scroll whose spell the shown character can
// write into the spellbook (IEex_Gui_Patch.lua:1156, IEexHelper's
// IEex_Helper_PostItemSlotRenderHook). Drawn over the item in the inventory,
// the stores, the container panel and the quickloot strip.
#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CDerivedStats.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CResItem.h"
#include "CRuleTables.h"
#include "CSpell.h"
#include "CVidCell.h"

namespace iwd2ee {
namespace {

    constexpr WORD kScroll = 11;
    // A scroll's second ability writes the spell; its first one casts it.
    constexpr int kWriteAbility = 1;
    constexpr DWORD kMageSchools = 0x7FC0;
    // As many spells of a level as the spellbook has room for with IWD2EE.
    constexpr size_t kMostKnownSpells = 24;
    const char* const kTintBam = "B3TINTG";
    constexpr int kResBam = 1000;

    bool g_tintScrolls = false;

    // The spell the scroll teaches, "" when it teaches none.
    CResRef SpellOf(CItem* pItem)
    {
        CResRef cSpell("");
        if (pItem->GetItemType() != kScroll || pItem->GetAbilityCount() <= kWriteAbility) {
            return cSpell;
        }
        CResItem* pRes = pItem->pRes;
        if (pRes != NULL && pRes->Demand() != NULL) {
            const ITEM_EFFECT* pEffect = pRes->GetAbilityEffect(kWriteAbility, 0);
            if (pEffect != NULL && pEffect->effectID == CGAMEEFFECT_LEARNSPELL) {
                cSpell = CResRef(pEffect->res);
            }
            pRes->Release();
        }
        return cSpell;
    }

    bool CanLearn(CGameSprite* pSprite, CItem* pItem)
    {
        CDerivedStats& stats = *pSprite->GetDerivedStats();
        if ((stats.m_classMask & CLASSMASK_WIZARD) == 0
            || (pItem->GetNotUsableBy2() & stats.m_nSpecialization & kMageSchools) != 0) {
            return false;
        }

        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        const CResRef cSpell = SpellOf(pItem);
        UINT nID = 0;
        if (cSpell == "" || !pGame->m_spells.Find(cSpell, nID)) {
            return false;
        }

        const BYTE nClass = CAIOBJECTTYPE_C_WIZARD;
        const UINT nLevel = static_cast<UINT>(pGame->GetSpellLevel(cSpell, nClass, 0));
        if (nLevel >= CSPELLLIST_MAX_LEVELS
            || pGame->GetRuleTables().GetIntModMaxAllowedSpellLevel(stats) <= static_cast<INT>(nLevel)) {
            return false;
        }

        CGameSpriteSpellList* pKnown = pSprite->GetSpellsAtLevel(nClass, nLevel);
        UINT nIndex = 0;
        return pKnown != NULL && pKnown->m_List.size() < kMostKnownSpells && !pKnown->Find(nID, nIndex);
    }

} // namespace

void SetTintScrolls(bool enabled)
{
    g_tintScrolls = enabled && g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(CResRef(kTintBam), kResBam, FALSE) != NULL;
}

void TintLearnableScroll(CGameSprite* pSprite, CItem* pItem, INT x, INT y, const CRect& rClip, BOOL bDoubleSize)
{
    if (g_tintScrolls && CanLearn(pSprite, pItem)) {
        CVidCell tint(CResRef(kTintBam), bDoubleSize);
        tint.Render(0, x, y, rClip, NULL, 0, 2, 0xC0);
    }
}

} // namespace iwd2ee
