#include "PortraitStatus.h"

#include "CBaldurChitin.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CScreenStore.h"
#include "CSpell.h"
#include "CUIControlFactory.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CWarp.h"
#include "platform/active_effects.h"
#include "platform/cards.h"
#include "platform/classic_look.h"
#include "platform/player_options.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <map>

namespace portrait_status {

namespace {

    using Clock = std::chrono::steady_clock;

    // So that a mouse that only passes brings nothing up.
    constexpr auto kRests = std::chrono::milliseconds(250);

    // The portrait under the mouse, or -1, and where it is in the frame.
    int Pointed(CUIManager* pManager, CRect& rPortrait)
    {
        const CPoint pt = g_pBaldurChitin->m_ptPointer;
        POSITION pos = pManager->m_lPanels.GetHeadPosition();
        while (pos != NULL) {
            CUIPanel* pPanel = pManager->m_lPanels.GetNext(pos);
            if (!pPanel->m_bActive) {
                continue;
            }
            POSITION posControl = pPanel->m_lControls.GetHeadPosition();
            while (posControl != NULL) {
                CUIControlBase* pControl = pPanel->m_lControls.GetNext(posControl);
                if (!pControl->m_bActive
                    || (dynamic_cast<CUIControlPortraitBase*>(pControl) == NULL && dynamic_cast<CUIControlPortraitStore*>(pControl) == NULL)) {
                    continue;
                }
                rPortrait = CRect(pPanel->m_ptOrigin + pControl->m_ptOrigin, pControl->m_size);
                if (rPortrait.PtInRect(pt)) {
                    return static_cast<int>(pControl->m_nID);
                }
            }
        }
        return -1;
    }

    std::string Fetch(STRREF strRef)
    {
        STR_RES strRes;
        if (strRef == static_cast<STRREF>(-1) || !g_pBaldurChitin->GetTlkTable().Fetch(strRef, strRes)) {
            return std::string();
        }
        return std::string(static_cast<const char*>(strRes.szText));
    }

    // The name of the spell, or else the item, an effect came from.
    std::string SourceName(const std::string& sSource)
    {
        static std::map<std::string, std::string> names;
        const auto known = names.find(sSource);
        if (known != names.end()) {
            return known->second;
        }
        std::string sName;
        CSpell cSpell { CResRef(sSource.c_str()) };
        if (cSpell.Demand()) {
            sName = Fetch(cSpell.GetGenericName());
            cSpell.Release();
        } else {
            CItem cItem { CResRef(sSource.c_str()), 0, 0, 0, 0, 0 };
            if (cItem.Demand()) {
                sName = Fetch(cItem.GetIdentifiedName());
                cItem.Release();
            }
        }
        return names[sSource] = sName;
    }

    void Collect(CGameEffectList* pList, ULONG nTime, std::vector<platform::active_effects::Effect>& effects)
    {
        POSITION pos = pList->GetHeadPosition();
        while (pos != NULL) {
            const CGameEffect* pEffect = pList->GetNext(pos);
            if (pEffect->m_done) {
                continue;
            }
            platform::active_effects::Effect effect;
            switch (pEffect->m_durationType) {
            case 1: // for good
            case 2: // while an item is worn
                break;
            case 0x1000: // until m_duration
                if (pEffect->m_duration <= nTime) {
                    continue;
                }
                effect.left = static_cast<long>(pEffect->m_duration - nTime);
                break;
            default: // not begun
                continue;
            }
            effect.opcode = static_cast<int>(pEffect->m_effectID);
            effect.icon = static_cast<int>(pEffect->m_dwFlags);
            // What is worn says itself what it does; only the icon tells here.
            if (effect.left >= 0 || pEffect->m_durationType == 1)
                effect.source = static_cast<const char*>(pEffect->m_sourceRes.GetResRefStr());
            effects.push_back(effect);
        }
    }

    // What is active on the character in that place of the party.
    std::vector<platform::active_effects::Row> About(int nPortrait)
    {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        const LONG nCharacterId = pGame->GetCharacterId(static_cast<SHORT>(nPortrait));
        if (nCharacterId == CGameObjectArray::INVALID_INDEX) {
            return {};
        }
        CGameSprite* pSprite;
        BYTE rc;
        do {
            rc = pGame->GetObjectArray()->GetShare(nCharacterId,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pSprite),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
        if (rc != CGameObjectArray::SUCCESS) {
            return {};
        }

        const ULONG nTime = pGame->GetWorldTimer()->m_gameTime;
        std::vector<platform::active_effects::Effect> effects;
        Collect(pSprite->GetEquipedEffectList(), nTime, effects);
        Collect(pSprite->GetTimedEffectList(), nTime, effects);

        CTypedPtrList<CPtrList, int*> portraitIcons;
        pSprite->m_portraitIcons.CopyTo(portraitIcons);
        std::vector<int> icons;
        POSITION pos = portraitIcons.GetHeadPosition();
        while (pos != NULL) {
            icons.push_back(static_cast<int>(reinterpret_cast<INT_PTR>(portraitIcons.GetNext(pos))));
        }

        pGame->GetObjectArray()->ReleaseShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        const auto state = [&](int nIcon) {
            CString sDescription;
            pGame->GetRuleTables().GetCharacterStateDescription(nIcon, sDescription);
            return std::string(static_cast<const char*>(sDescription));
        };
        return platform::active_effects::Rows(effects, icons, SourceName, state);
    }

    constexpr int kParty = 6;
    std::atomic<int> g_more[kParty] {}; // spells without an icon

    void Count()
    {
        static Clock::time_point last;
        if (Clock::now() - last < std::chrono::milliseconds(500)) {
            return;
        }
        last = Clock::now();
        const bool on = platform::player_options::On(platform::player_options::Option::PortraitStatus) && !platform::classic_look::Shown();
        for (int nPortrait = 0; nPortrait < kParty; nPortrait++) {
            int nMore = 0;
            if (on) {
                const auto rows = About(nPortrait);
                nMore = static_cast<int>(std::count_if(rows.begin(), rows.end(), [](const auto& row) { return !row.icon; }));
            }
            if (g_more[nPortrait].exchange(nMore) != nMore) {
                g_pBaldurChitin->GetObjectGame()->UpdatePortrait(static_cast<SHORT>(nPortrait), 1);
            }
        }
    }

}

void Update(CUIManager* pManager)
{
    static int nShown = -1; // the portrait the mouse is on
    static Clock::time_point since;
    Count();
    if (!platform::player_options::On(platform::player_options::Option::PortraitStatus)) {
        return;
    }
    CRect rPortrait;
    const int nPortrait = Pointed(pManager, rPortrait);
    if (nPortrait != nShown) {
        nShown = nPortrait;
        since = Clock::now();
        platform::cards::Hide(platform::cards::Place::Hover);
    }
    if (nPortrait < 0 || Clock::now() - since < kRests) {
        return;
    }
    platform::cards::Card card;
    card.about = rPortrait;
    for (const auto& row : About(nPortrait)) {
        platform::cards::Line line;
        line.text = row.name;
        line.value = row.left;
        line.valueColor = platform::cards::kTitle;
        card.lines.push_back(line);
    }
    platform::cards::Show(platform::cards::Place::Hover, card);
}

void DrawMore(CGameSprite* pSprite, const CPoint& pt, const CRect& rClip, BOOL bDoubleSize)
{
    const SHORT nPortrait = g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(pSprite->GetId());
    const int nMore = nPortrait >= 0 && nPortrait < kParty ? g_more[nPortrait].load() : 0;
    if (nMore == 0) {
        return;
    }
    CVidFont font;
    font.SetResRef(CResRef("NUMFONT"), bDoubleSize, TRUE);
    font.SequenceSet(0);
    if (font.GetRes()->Demand() != NULL) {
        CString sMore;
        sMore.Format("%d", nMore);
        const INT nScale = bDoubleSize ? 2 : 1;
        font.SetColor(RGB(255, 255, 255), RGB(0, 0, 0), TRUE);
        font.TextOut(sMore, pt.x + 7 * nScale, pt.y - nScale, rClip, CVIDINF_SURFACE_BACK);
        // The font has no plus.
        CVidMode* pVidMode = g_pBaldurChitin->GetCurrentVideoMode();
        for (const INT nShade : { nScale, 0 }) {
            const COLORREF rgbColor = nShade != 0 ? RGB(0, 0, 0) : RGB(255, 255, 255);
            const INT x = pt.x + 3 * nScale + nShade;
            const INT y = pt.y - 6 * nScale + nShade;
            for (INT i = 0; i < nScale; i++) {
                pVidMode->DrawLine(x - 2 * nScale, y + i, x + 3 * nScale - 1, y + i, CVIDINF_SURFACE_BACK, rClip, rgbColor);
                pVidMode->DrawLine(x + i, y - 2 * nScale, x + i, y + 3 * nScale - 1, CVIDINF_SURFACE_BACK, rClip, rgbColor);
            }
        }
        font.GetRes()->Release();
    }
}

}
