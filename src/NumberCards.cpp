#include "NumberCards.h"

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenCharacter.h"
#include "CScreenInventory.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "NumberDetails.h"
#include "StatParts.h"
#include "platform/cards.h"
#include "platform/classic_look.h"
#include "platform/player_options.h"

#include <chrono>
#include <utility>
#include <vector>

namespace number_cards {

namespace {

    using Clock = std::chrono::steady_clock;
    namespace cards = platform::cards;
    using number_details::Number;
    using number_details::Part;

    enum class About {
        Nothing,
        ArmorClass,
        HitPoints,
        Weapons,
    };

    struct Spot {
        DWORD nFirst; // the controls that stand for the number
        DWORD nLast;
        About about;
    };

    // Panel 2 of both screens.
    constexpr Spot kInventory[] = {
        { 0x10000038, 0x10000038, About::ArmorClass },
        { 0x10000039, 0x1000003A, About::HitPoints },
        { 101, 108, About::Weapons },
    };
    constexpr Spot kCharacter[] = {
        { 0x10000028, 0x10000028, About::ArmorClass },
        { 0x10000029, 0x1000002A, About::HitPoints },
    };

    template <size_t N>
    About Under(CUIPanel* pPanel, const Spot (&spots)[N], int weaponSet, CRect& rAbout)
    {
        for (const Spot& spot : spots) {
            CRect all(0, 0, 0, 0);
            for (DWORD nID = spot.nFirst; nID <= spot.nLast; nID++) {
                CUIControlBase* pControl = pPanel->GetControl(nID);
                // Of the weapons only those in hand have numbers.
                if (pControl == NULL || (spot.about == About::Weapons && static_cast<int>(nID - 101) / 2 != weaponSet)) {
                    continue;
                }
                const CRect r(pPanel->m_ptOrigin + pControl->m_ptOrigin, pControl->m_size);
                all = all.IsRectEmpty() ? r : all | r;
            }
            if (!all.IsRectEmpty() && all.PtInRect(g_pBaldurChitin->m_ptPointer)) {
                rAbout = all;
                return spot.about;
            }
        }
        return About::Nothing;
    }

    void Put(const Number& number, cards::Card* card)
    {
        const auto color = [](const Part& part, bool first) { return first || part.low == 0 || part.low != part.high ? cards::kPlain : (part.low < 0 ? cards::kBad : cards::kPlain); };
        const auto line = [&](std::string text, std::string value, uint32_t textColor, uint32_t valueColor, bool rule) {
            cards::Line l;
            l.text = std::move(text);
            l.value = std::move(value);
            l.color = textColor;
            l.valueColor = valueColor;
            l.rule = rule;
            card->lines.push_back(std::move(l));
        };
        line(number.title, number.value, cards::kTitle, cards::kTitle, !card->lines.empty());
        for (const Part& part : number.parts) {
            line(part.name, part.value, cards::kPlain, color(part, &part == &number.parts.front()), false);
        }
        if (!number.alsoTitle.empty()) {
            line(number.alsoTitle, number.alsoValue, cards::kTitle, cards::kTitle, true);
            for (const Part& part : number.also) {
                line(part.name, part.value, cards::kPlain, color(part, false), false);
            }
        }
        if (!number.note.empty()) {
            line(number.note, "", cards::kFaint, cards::kFaint, false);
        }
    }

    // As the engine's own look at the keyboard, made just before, found it.
    // Looking again would take a new press away from it.
    bool TabHeld(CBaldurEngine* pEngine)
    {
        const CKeyInfo* pKeys = pEngine->GetVirtualKeys();
        for (SHORT nKey = 0; nKey < pEngine->GetNumVirtualKeys(); nKey++) {
            if (pKeys[nKey].m_keyCode == VK_TAB) {
                return pKeys[nKey].m_repeatCount > 0;
            }
        }
        return false;
    }

    void Show(CUIManager* pManager)
    {
        static About shown = About::Nothing;
        static LONG nShownFor = CGameObjectArray::INVALID_INDEX;
        static Clock::time_point made;
        static cards::Card card;

        CBaldurEngine* pInventory = g_pBaldurChitin->m_pEngineInventory;
        CBaldurEngine* pCharacter = g_pBaldurChitin->m_pEngineCharacter;
        CBaldurEngine* pEngine = g_pBaldurChitin->GetActiveEngine();
        if ((pEngine != pInventory && pEngine != pCharacter) || pManager != &pEngine->m_cUIManager || !TabHeld(pEngine)) {
            shown = About::Nothing;
            return;
        }
        CUIPanel* pPanel = pManager->GetPanel(2);
        if (pPanel == NULL || !pPanel->m_bActive || !pPanel->m_bEnabled) {
            return;
        }
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        const LONG nCharacterId = pGame->GetCharacterId(static_cast<SHORT>(pEngine->GetSelectedCharacter()));
        if (nCharacterId == CGameObjectArray::INVALID_INDEX) {
            return;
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
            return;
        }
        CRect rAbout;
        const About about = pEngine == pInventory
            ? Under(pPanel, kInventory, pSprite->m_nWeaponSet, rAbout)
            : Under(pPanel, kCharacter, 0, rAbout);
        if (about != About::Nothing && (about != shown || nCharacterId != nShownFor || Clock::now() - made > std::chrono::milliseconds(300))) {
            made = Clock::now();
            shown = about;
            nShownFor = nCharacterId;
            card = cards::Card();
            if (about == About::ArmorClass) {
                Put(number_details::ArmorClass(*pSprite), &card);
            } else if (about == About::HitPoints) {
                Put(number_details::HitPoints(*pSprite), &card);
            } else {
                const std::vector<Number> attacks = number_details::Attacks(*pSprite);
                const std::vector<Number> damages = number_details::Damages(*pSprite);
                for (size_t i = 0; i < attacks.size(); i++) {
                    Put(attacks[i], &card);
                    if (i < damages.size()) {
                        Put(damages[i], &card);
                    }
                }
            }
        }
        pGame->GetObjectArray()->ReleaseShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        if (about != About::Nothing && !card.lines.empty()) {
            card.about = rAbout;
            if (!platform::classic_look::Drawn()) {
                pManager->ClearTooltip(); // the card names the number, and Tab asks for both
            }
            cards::Show(cards::Place::Hover, card);
        }
    }

    // The party's numbers are made again, so that their parts are known.
    void Recount()
    {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        for (SHORT n = 0; n < pGame->GetNumCharacters(); n++) {
            const LONG nCharacterId = pGame->GetCharacterId(n);
            CGameSprite* pSprite;
            BYTE rc;
            do {
                rc = pGame->GetObjectArray()->GetDeny(nCharacterId,
                    CGameObjectArray::THREAD_ASYNCH,
                    reinterpret_cast<CGameObject**>(&pSprite),
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
            if (rc == CGameObjectArray::SUCCESS) {
                pSprite->sub_4531B0();
                pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            }
        }
    }

}

void Update(CUIManager* pManager)
{
    const bool on = platform::player_options::On(platform::player_options::Option::NumberDetails);
    if (on != stat_parts::Tracking()) {
        stat_parts::Track(on);
        if (on) {
            Recount();
        }
    }
    if (on) {
        Show(pManager);
    }
}

}
