// What a level-up gives beside the levels: a wizard's new spells, a bard's or
// sorcerer's exchanged ones, and more skill points from an effect.
//
// The rules, the panel and its texts are IEex's (IEex_Key_State.lua:862-1230,
// IEex_Gui_State.lua:2379-2611, 3452-3618 and 4246-4417, by the IWD2EE team;
// docs/THIRD_PARTY.md); no code is copied. How many and how often is what the
// installer wrote into IEex_WEIDU.LUA. A quick button of an exchanged spell
// keeps the old one's name in IEex; here it gets the new one's. Enter is Done,
// which stops the game there.
#include <algorithm>
#include <functional>
#include <string>
#include <vector>

#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CDerivedStats.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CScreenCharacter.h"
#include "CSpell.h"
#include "CUIControlButton3State.h"
#include "CUIControlLabel.h"
#include "CUIControlScrollBar.h"
#include "CUIControlTextDisplay.h"
#include "CUIManager.h"
#include "CUIPanel.h"

#include "ui_logic.h"

namespace iwd2ee {
namespace {

    constexpr DWORD kRecordPanel = 2;
    constexpr DWORD kPanel = 58;
    constexpr DWORD kSpellCount = 30; // controls 0 to 29
    constexpr DWORD kTextControl = 30;
    constexpr DWORD kScrollControl = 31;
    constexpr DWORD kResetControl = 32;
    constexpr DWORD kTitleControl = 33;
    constexpr DWORD kLeftControl = 34; // how many are left to take
    constexpr DWORD kDoneControl = 35;
    constexpr DWORD kPreviousControl = 36;
    constexpr DWORD kNextControl = 37;
    constexpr STRREF kDone = 11973;
    constexpr int kLevels = 9;
    constexpr int kMostKnown = 24; // of one level, in a wizard's book

    // The installer's choices and the texts, read once at start.
    struct Rules {
        int nWizardSpells = 0; // for each level
        ui::ExchangeRule bard;
        ui::ExchangeRule sorcerer;
        bool bFreeOrders = false;
        STRREF strReset = 0;
        STRREF strFull = 0;
        STRREF strLearn = 0;
        STRREF strExchangeOne = 0;
        STRREF strExchange = 0;
        STRREF strLearnTitles[kLevels] = {};
        STRREF strExchangeTitles[kLevels] = {};
    };
    Rules& TheRules()
    {
        static Rules* const pRules = new Rules;
        return *pRules;
    }

    struct Exchange {
        UINT nOld;
        UINT nNew;
    };
    // The panel's state, the game thread's.
    struct Choice {
        BYTE nClass = 0;
        int nLeft = 0;
        int nHighest = 0; // spell level
        int nLevel = 1; // the one shown
        std::vector<UINT> known[kLevels];
        std::vector<UINT> open[kLevels];
        std::vector<UINT> learned[kLevels];
        std::vector<Exchange> exchanged[kLevels];
        // A known spell is chosen and its replacement is next.
        bool bPicking = false;
        UINT nToExchange = 0;
    };
    Choice& TheChoice()
    {
        static Choice* const pChoice = new Choice;
        return *pChoice;
    }

    // The class and the levels of the level-up at work.
    BYTE g_nClass = 0;
    INT g_nTaken = 0;

    bool Has(const std::vector<UINT>& list, UINT nSpell)
    {
        return std::find(list.begin(), list.end(), nSpell) != list.end();
    }

    CUIPanel* Panel()
    {
        return g_pBaldurChitin->m_pEngineCharacter->GetManager()->GetPanel(kPanel);
    }

    CResRef SpellRes(UINT nSpell)
    {
        return g_pBaldurChitin->GetObjectGame()->m_spells.Get(nSpell);
    }

    // The character shown, held against the other threads while it lives.
    class Shown {
    public:
        Shown()
        {
            CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
            m_id = pGame->GetCharacterId(g_pBaldurChitin->m_pEngineCharacter->GetSelectedCharacter());
            BYTE rc;
            do {
                rc = pGame->GetObjectArray()->GetDeny(m_id, CGameObjectArray::THREAD_ASYNCH, reinterpret_cast<CGameObject**>(&m_pSprite), INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
            if (rc != CGameObjectArray::SUCCESS) {
                m_pSprite = NULL;
            }
        }
        ~Shown()
        {
            if (m_pSprite != NULL) {
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
            }
        }
        Shown(const Shown&) = delete;
        Shown& operator=(const Shown&) = delete;
        CGameSprite* Get() const { return m_pSprite; }

    private:
        LONG m_id;
        CGameSprite* m_pSprite = NULL;
    };

    // The spell's scroll says who cannot learn it: by alignment, and for a
    // wizard by school. A spell without a scroll is open to all.
    bool AllowedByScroll(UINT nSpell, CGameSprite* pSprite, bool bWizard)
    {
        CString sScroll;
        SpellRes(nSpell).CopyToString(sScroll);
        CItem scroll;
        scroll.SetResRef(CResRef(sScroll + "Z"), TRUE);
        if (scroll.pRes == NULL) {
            return true;
        }
        const DWORD nNot = scroll.GetNotUsableBy();
        const BYTE nAlignment = pSprite->GetAIType().m_nAlignment;
        const int nLaw = nAlignment & 0x30;
        const int nGood = nAlignment & 0x3;
        if (((nNot & 0x1000) != 0 && nLaw == 0x30) || ((nNot & 0x2000) != 0 && nGood == 0x3) || ((nNot & 0x4000) != 0 && nGood == 0x1)
            || ((nNot & 0x8000) != 0 && nGood == 0x2) || ((nNot & 0x10000) != 0 && nLaw == 0x10) || ((nNot & 0x20000) != 0 && nLaw == 0x20)) {
            return false;
        }
        DWORD nSchool = pSprite->GetSpecialization() & SPECMASK_WIZARD;
        if (nSchool == 0) {
            nSchool = SPECMASK_WIZARD_UNIVERSAL;
        }
        return !bWizard || (scroll.GetNotUsableBy2() & nSchool) == 0;
    }

    void ListSpells(CGameSprite* pSprite)
    {
        Choice& c = TheChoice();
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        const bool bWizard = c.nClass == CAIOBJECTTYPE_C_WIZARD;
        if (bWizard) {
            c.nHighest = 0;
        }
        for (UINT nLevel = 0; nLevel < static_cast<UINT>(kLevels); nLevel++) {
            CGameSpriteSpellList* pKnown = pSprite->GetSpellsAtLevel(c.nClass, nLevel);
            if (pKnown->field_14 > 0) {
                c.nHighest += bWizard ? 1 : 0;
                for (const CGameSpriteSpellListEntry& entry : pKnown->m_List) {
                    c.known[nLevel].push_back(entry.m_nID);
                }
            }
        }
        for (int nLevel = 0; nLevel < c.nHighest; nLevel++) {
            CSpellList& all = pGame->m_spellsByClass[pGame->GetSpellcasterIndex(c.nClass)].m_lists[nLevel];
            for (UINT nIndex = 0; nIndex < all.m_nCount; nIndex++) {
                const UINT nSpell = all.Get(nIndex);
                if (!Has(c.known[nLevel], nSpell) && AllowedByScroll(nSpell, pSprite, bWizard)) {
                    c.open[nLevel].push_back(nSpell);
                }
            }
        }
    }

    bool MayBeDone()
    {
        const Choice& c = TheChoice();
        if (c.nClass != CAIOBJECTTYPE_C_WIZARD) {
            return !c.bPicking;
        }
        for (int nLevel = 0; c.nLeft > 0 && nLevel < c.nHighest; nLevel++) {
            if (c.learned[nLevel].size() < c.open[nLevel].size() && c.known[nLevel].size() + c.learned[nLevel].size() < static_cast<size_t>(kMostKnown)) {
                return false;
            }
        }
        return true;
    }

    // The spell in a cell of the level shown; false for an empty cell.
    bool SpellInCell(DWORD nCell, UINT& nSpell, bool& bChosen)
    {
        const Choice& c = TheChoice();
        const int nLevel = c.nLevel - 1;
        const bool bOpen = c.nClass == CAIOBJECTTYPE_C_WIZARD || c.bPicking;
        const std::vector<UINT>& list = bOpen ? c.open[nLevel] : c.known[nLevel];
        if (nCell >= list.size()) {
            return false;
        }
        nSpell = list[nCell];
        bChosen = Has(c.learned[nLevel], nSpell);
        if (c.bPicking) {
            const bool bTaken = bChosen;
            bChosen = false;
            return !bTaken;
        }
        for (const Exchange& e : c.exchanged[nLevel]) {
            if (!bOpen && e.nOld == nSpell) {
                nSpell = e.nNew;
                bChosen = true;
            }
        }
        return true;
    }

    void ShowText(STRREF strText)
    {
        g_pBaldurChitin->m_pEngineCharacter->UpdateHelp(kPanel, kTextControl, strText);
    }

    void Show();
    void Close();
    void Click(DWORD nCell);

    class SpellButton : public CUIControlButtonCharacter5EBC60 {
    public:
        SpellButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo)
            : CUIControlButtonCharacter5EBC60(pPanel, pInfo)
        {
        }
        void OnLButtonClick(CPoint) override { Click(m_nID); }
    };

    class PanelButton : public CUIControlButton {
    public:
        PanelButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo, STRREF strText)
            : CUIControlButton(pPanel, pInfo, LBUTTON, 1)
        {
            if (strText != 0) {
                SetText(CBaldurEngine::FetchString(strText));
            }
        }
        void OnLButtonClick(CPoint) override
        {
            Choice& c = TheChoice();
            switch (m_nID) {
            case kDoneControl:
                Close();
                return;
            case kPreviousControl:
                c.nLevel = (std::max)(1, c.nLevel - 1);
                break;
            case kNextControl:
                c.nLevel = (std::min)(c.nHighest, c.nLevel + 1);
                break;
            default:
                for (int nLevel = 0; nLevel < kLevels; nLevel++) {
                    c.nLeft += static_cast<int>(c.learned[nLevel].size());
                    c.learned[nLevel].clear();
                    c.exchanged[nLevel].clear();
                }
                c.bPicking = false;
                break;
            }
            Show();
        }
    };

    void Show()
    {
        const Choice& c = TheChoice();
        const Rules& rules = TheRules();
        CScreenCharacter* pCharacter = g_pBaldurChitin->m_pEngineCharacter;
        CUIPanel* pPanel = Panel();
        CSingleLock lock(&(pCharacter->GetManager()->field_36), FALSE);
        lock.Lock(INFINITE);
        for (DWORD nCell = 0; nCell < kSpellCount; nCell++) {
            SpellButton* pButton = static_cast<SpellButton*>(pPanel->GetControl(nCell));
            UINT nSpell = 0;
            bool bChosen = false;
            const bool bSpell = SpellInCell(nCell, nSpell, bChosen);
            pButton->SetSpell(bSpell ? SpellRes(nSpell) : CResRef(""));
            pButton->SetSelected(bSpell && bChosen ? TRUE : FALSE);
        }
        const bool bWizard = c.nClass == CAIOBJECTTYPE_C_WIZARD;
        static_cast<CUIControlLabel*>(pPanel->GetControl(kTitleControl))->SetText(CBaldurEngine::FetchString((bWizard ? rules.strLearnTitles : rules.strExchangeTitles)[c.nLevel - 1]));
        CString sLeft;
        sLeft.Format("%d", c.nLeft);
        static_cast<CUIControlLabel*>(pPanel->GetControl(kLeftControl))->SetText(sLeft);
        static_cast<CUIControlButton*>(pPanel->GetControl(kPreviousControl))->SetEnabled(c.nLevel > 1 && !c.bPicking);
        static_cast<CUIControlButton*>(pPanel->GetControl(kNextControl))->SetEnabled(c.nLevel < c.nHighest && !c.bPicking);
        static_cast<CUIControlButton*>(pPanel->GetControl(kDoneControl))->SetEnabled(MayBeDone());
        pPanel->InvalidateRect(NULL);
        lock.Unlock();
    }

    void Click(DWORD nCell)
    {
        Choice& c = TheChoice();
        const int nLevel = c.nLevel - 1;
        UINT nSpell = 0;
        bool bChosen = false;
        if (!SpellInCell(nCell, nSpell, bChosen)) {
            return;
        }
        std::vector<UINT>& learned = c.learned[nLevel];
        if (bChosen) {
            learned.erase(std::remove(learned.begin(), learned.end(), nSpell), learned.end());
            std::vector<Exchange>& list = c.exchanged[nLevel];
            list.erase(std::remove_if(list.begin(), list.end(), [&](const Exchange& e) { return e.nNew == nSpell; }), list.end());
            c.nLeft++;
        } else if (c.bPicking) {
            c.exchanged[nLevel].push_back({ c.nToExchange, nSpell });
            learned.push_back(nSpell);
            c.bPicking = false;
            c.nLeft--;
        } else if (c.nClass != CAIOBJECTTYPE_C_WIZARD) {
            if (c.nLeft > 0) {
                c.nToExchange = nSpell;
                c.bPicking = true;
            }
        } else if (c.known[nLevel].size() + learned.size() >= static_cast<size_t>(kMostKnown)) {
            ShowText(TheRules().strFull);
            return;
        } else if (c.nLeft > 0) {
            learned.push_back(nSpell);
            c.nLeft--;
        }
        CSpell cSpell;
        cSpell.SetResRef(SpellRes(nSpell), TRUE, TRUE);
        if (cSpell.Demand()) {
            ShowText(cSpell.GetDescription());
            cSpell.Release();
        }
        Show();
    }

    void Learn(CGameSprite* pSprite, UINT nSpell)
    {
        ITEM_EFFECT effect;
        CGameEffect::ClearItemEffect(&effect, 147);
        effect.targetType = 2;
        effect.durationType = 1;
        SpellRes(nSpell).GetResRef(effect.res);
        CGameEffect* pEffect = CGameEffect::DecodeEffect(&effect, pSprite->GetPos(), pSprite->GetId(), CPoint(-1, -1));
        if (pEffect != NULL) {
            pSprite->AddEffect(pEffect, CGameAIBase::EFFECT_LIST_TIMED, FALSE, TRUE);
        }
    }

    void ExchangeSpell(CGameSprite* pSprite, UINT nLevel, const Exchange& e)
    {
        const BYTE nClass = TheChoice().nClass;
        for (CGameSpriteSpellListEntry& entry : pSprite->GetSpellsAtLevel(nClass, nLevel)->m_List) {
            if (entry.m_nID == e.nOld) {
                entry.m_nID = e.nNew;
                break;
            }
        }
        const CResRef resOld = SpellRes(e.nOld);
        const CResRef resNew = SpellRes(e.nNew);
        CSpell cSpell;
        cSpell.SetResRef(resNew, TRUE, TRUE);
        if (!cSpell.Demand()) {
            return;
        }
        for (CButtonData& button : pSprite->m_quickSpells) {
            if (button.m_abilityId.m_res == resOld && button.m_abilityId.m_nClass == nClass) {
                CString sIcon;
                resNew.CopyToString(sIcon);
                button.m_icon = CResRef(sIcon.Left(7) + "B");
                button.m_abilityId.m_res = resNew;
                button.m_name = cSpell.GetGenericName();
                button.m_abilityId.field_10 = cSpell.GetGenericName();
            }
        }
        cSpell.Release();
    }

    void Close()
    {
        if (!MayBeDone()) {
            return;
        }
        const Choice& c = TheChoice();
        CScreenCharacter* pCharacter = g_pBaldurChitin->m_pEngineCharacter;
        CSingleLock lock(&(pCharacter->GetManager()->field_36), FALSE);
        lock.Lock(INFINITE);
        const Shown shown;
        if (shown.Get() != NULL) {
            for (UINT nLevel = 0; nLevel < static_cast<UINT>(kLevels); nLevel++) {
                for (const UINT nSpell : c.learned[nLevel]) {
                    if (c.nClass == CAIOBJECTTYPE_C_WIZARD) {
                        Learn(shown.Get(), nSpell);
                    }
                }
                for (const Exchange& e : c.exchanged[nLevel]) {
                    ExchangeSpell(shown.Get(), nLevel, e);
                }
            }
        }
        pCharacter->DismissPopup(shown.Get());
        lock.Unlock();
    }

    UI_CONTROL Place(DWORD nId, WORD x, WORD y, WORD nWidth, WORD nHeight)
    {
        UI_CONTROL info = {};
        info.nID = nId;
        info.x = x;
        info.y = y;
        info.nWidth = nWidth;
        info.nHeight = nHeight;
        return info;
    }

    UI_CONTROL_BUTTON ButtonAt(const UI_CONTROL& place, const char* szBam, BYTE nSequence)
    {
        UI_CONTROL_BUTTON info = {};
        info.base = place;
        CResRef(szBam).GetResRef(info.refBam);
        info.nSequence = nSequence;
        info.nNormalFrame = 1;
        info.nPressedFrame = 2;
        info.nDisabledFrame = 3;
        return info;
    }

    void AddButton(CUIPanel* pPanel, const UI_CONTROL& place, const char* szBam, BYTE nSequence, STRREF strText)
    {
        UI_CONTROL_BUTTON info = ButtonAt(place, szBam, nSequence);
        pPanel->m_lControls.AddTail(new PanelButton(pPanel, &info, strText));
    }

    void AddLabel(CUIPanel* pPanel, const UI_CONTROL& place, COLORREF rgbText)
    {
        UI_CONTROL_LABEL info = {};
        info.base = place;
        info.nText = static_cast<STRREF>(-1);
        CResRef("NORMAL").GetResRef(info.refTextFont);
        info.nForegroundColor = rgbText;
        info.nTextFlags = 0x45;
        pPanel->m_lControls.AddTail(new CUIControlLabel(pPanel, &info));
    }

    void AddControls(CUIPanel* pPanel)
    {
        for (WORD nCell = 0; nCell < kSpellCount; nCell++) {
            UI_CONTROL_BUTTON info = ButtonAt(Place(nCell, static_cast<WORD>(14 + 43 * (nCell % 6)), static_cast<WORD>(76 + 43 * (nCell / 6)), 40, 39), "SPLBUT", 0);
            pPanel->m_lControls.AddTail(new SpellButton(pPanel, &info));
        }

        UI_CONTROL_TEXTDISPLAY text = {};
        text.base = Place(kTextControl, 305, 26, 207, 339);
        CResRef("NORMAL").GetResRef(text.refTextFont);
        CResRef("NORMAL").GetResRef(text.refLabelFont);
        text.nTextColor = RGB(255, 255, 255);
        text.nLabelColor = RGB(255, 255, 255);
        text.nScrollBarID = kScrollControl;
        pPanel->m_lControls.AddTail(new CUIControlTextDisplay(pPanel, &text, TRUE));

        UI_CONTROL_SCROLLBAR scroll = {};
        scroll.base = Place(kScrollControl, 523, 23, 12, 348);
        CResRef("GBTNSCRL").GetResRef(scroll.refBam);
        scroll.nScrollUpPressedFrame = 1;
        scroll.nScrollDownNormalFrame = 2;
        scroll.nScrollDownPressedFrame = 3;
        scroll.nTrackFrame = 4;
        scroll.nThumbFrame = 5;
        scroll.nTextDisplayID = kTextControl;
        pPanel->m_lControls.AddTail(new CUIControlScrollBar(pPanel, &scroll));

        AddButton(pPanel, Place(kResetControl, 298, 382, 117, 25), "GBTNSTD", 0, TheRules().strReset);
        AddButton(pPanel, Place(kDoneControl, 419, 382, 117, 25), "GBTNSTD", 1, kDone);
        AddButton(pPanel, Place(kPreviousControl, 14, 300, 47, 39), "GBTNJBTN", 0, 0);
        AddButton(pPanel, Place(kNextControl, 222, 300, 47, 39), "GBTNJBTN", 1, 0);
        AddLabel(pPanel, Place(kTitleControl, 10, 23, 205, 28), RGB(0xF6, 0xFF, 0xFF));
        AddLabel(pPanel, Place(kLeftControl, 226, 23, 50, 28), RGB(0xFF, 0xFF, 0));
    }

    void ReadExchange(ui::ExchangeRule& rule, const std::string& name, const std::function<int(const std::string&)>& number)
    {
        rule.bOn = number("ex_" + name + "_spell_replacement_on_level_up and 1 or 0") == 1;
        rule.nBehind = number("ex_" + name + "_spell_replacement_levels_behind");
        for (int nLevel = 1; rule.bOn && nLevel <= ui::ExchangeRule::kMostLevels; nLevel++) {
            rule.gains[nLevel] = number("ex_" + name + "_spell_replacement_progression[" + std::to_string(nLevel) + "] or 0");
        }
    }

} // namespace

void ReadLevelUpRules(const std::function<int(const std::string&)>& number)
{
    Rules& rules = TheRules();
    if (number("ex_wizard_spell_learning_on_level_up and 1 or 0") == 1) {
        rules.nWizardSpells = number("ex_wizard_spells_learned_per_level_up");
    }
    ReadExchange(rules.bard, "bard", number);
    ReadExchange(rules.sorcerer, "sorcerer", number);
    rules.bFreeOrders = number("ex_disable_order_multiclass_restrictions and 1 or 0") == 1;
    const auto text = [&](const std::string& name) { return static_cast<STRREF>(number(name)); };
    rules.strReset = text("ex_tra_55770");
    rules.strFull = text("ex_tra_55771");
    rules.strLearn = text("ex_tra_55772");
    rules.strExchangeOne = text("ex_tra_55773");
    rules.strExchange = text("ex_tra_55774");
    for (int nLevel = 0; nLevel < kLevels; nLevel++) {
        rules.strLearnTitles[nLevel] = text("ex_spelllevelmenustrrefs[" + std::to_string(nLevel + 1) + "]");
        rules.strExchangeTitles[nLevel] = text("ex_spelllevelreplacementmenustrrefs[" + std::to_string(nLevel + 1) + "]");
    }
}

void AddLearnPanel(CScreenCharacter* pCharacter)
{
    const Rules& rules = TheRules();
    CUIManager* pManager = pCharacter->GetManager();
    CUIPanel* pMain = pManager->GetPanel(kRecordPanel);
    const bool bUsed = rules.nWizardSpells > 0 || rules.bard.bOn || rules.sorcerer.bOn;
    if (!bUsed || rules.strReset == 0 || pMain == NULL || pManager->GetPanel(kPanel) != NULL) {
        return;
    }
    UI_PANELHEADER header = {};
    header.nPanelID = kPanel;
    header.nWidth = 555;
    header.nHeight = 433;
    header.nType = 1;
    CResRef("GUIRLVL5").GetResRef(header.refMosaic);
    pManager->AddPanel(&header);
    CUIPanel* pPanel = pManager->GetPanel(kPanel);
    if (pPanel == NULL) {
        return;
    }
    const CPoint offset(245 * (pManager->m_bDoubleSize ? 2 : 1), 0);
    pPanel->m_ptOrigin = pMain->m_ptOrigin + offset;
    pPanel->m_ptBaseOrigin = pMain->m_ptBaseOrigin + offset;
    AddControls(pPanel);
    pPanel->SetActive(FALSE);
}

void NoteLevelUp(BYTE nClass, INT nLevels)
{
    g_nClass = nClass;
    g_nTaken = nLevels;
}

INT AddSkillPoints(CGameSprite* pSprite, INT nPoints)
{
    int nEach = 0;
    bool bAny = false;
    for (CGameEffectList* pList : { &pSprite->m_timedEffectList, &pSprite->m_equipedEffectList }) {
        for (POSITION pos = pList->GetHeadPosition(); pos != NULL;) {
            const CGameEffect* pEffect = pList->GetNext(pos);
            if (pEffect->m_effectID == 500 && pEffect->m_res == "MESKLPTC" && (pEffect->m_savingThrow & (0x8000u << g_nClass)) != 0) {
                nEach += static_cast<int>(pEffect->m_effectAmount);
                bAny = true;
            }
        }
    }
    const CAIObjectType& type = pSprite->m_startTypeAI;
    const bool bHuman = type.m_nRace == 1 && type.m_nSubRace == 0;
    return bAny ? ui::SkillPoints(nPoints, nEach, g_nTaken, pSprite->GetBaseStats()->field_2FF, bHuman) : nPoints;
}

void FreeOrders(CGameSprite* pSprite)
{
    if (TheRules().bFreeOrders) {
        // A paladin's and a monk's, who took another class.
        pSprite->GetBaseStats()->field_2FB &= 0xF3;
    }
}

void LearnSpells(CScreenCharacter* pCharacter, CGameSprite* pSprite)
{
    const Rules& rules = TheRules();
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CUIPanel* pPanel = pCharacter->GetManager()->GetPanel(kPanel);
    const INT nTaken = g_nTaken;
    g_nTaken = 0;
    if (pPanel == NULL || nTaken <= 0) {
        return;
    }
    Choice& c = TheChoice();
    c = Choice();
    c.nClass = g_nClass;
    if (c.nClass == CAIOBJECTTYPE_C_WIZARD) {
        c.nLeft = nTaken * rules.nWizardSpells;
    } else if (c.nClass == CAIOBJECTTYPE_C_BARD || c.nClass == CAIOBJECTTYPE_C_SORCERER) {
        const bool bBard = c.nClass == CAIOBJECTTYPE_C_BARD;
        const ui::ExchangeRule& rule = bBard ? rules.bard : rules.sorcerer;
        const int nLevel = static_cast<int>(pSprite->GetDerivedStats()->GetClassLevel(c.nClass));
        c.nLeft = rule.Gained(nLevel, nTaken);
        const int nRow = rule.LevelsBack(nLevel, bBard);
        const C2DArray& table = bBard ? pGame->GetRuleTables().m_tMaxSpellsBard : pGame->GetRuleTables().m_tMaxSpellsSorcerer;
        for (int nColumn = 0; nRow > 0 && nRow <= table.GetHeight() && nColumn < (std::min)(static_cast<int>(table.GetWidth()), kLevels); nColumn++) {
            c.nHighest += atoi(table.GetAt(CPoint(nColumn, nRow - 1))) > 0 ? 1 : 0;
        }
    }
    if (c.nLeft <= 0 || (c.nClass != CAIOBJECTTYPE_C_WIZARD && c.nHighest == 0)) {
        return;
    }
    ListSpells(pSprite);
    if (c.nHighest == 0) {
        return; // too low an Intelligence for any
    }
    c.nLevel = c.nHighest;

    CSingleLock lock(&(pCharacter->GetManager()->field_36), FALSE);
    lock.Lock(INFINITE);
    // As CScreenCharacter::SummonPopup, which knows its own panels only.
    pCharacter->EnableMainPanel(FALSE);
    pCharacter->m_lPopupStack.AddTail(pPanel);
    pCharacter->ShowPopupPanel(kPanel, TRUE);
    pCharacter->EnablePopupPanel(kPanel, TRUE);
    pCharacter->m_pCurrentScrollBar = static_cast<CUIControlScrollBar*>(pPanel->GetControl(kScrollControl));
    CString sCount;
    sCount.Format("%d", c.nLeft);
    g_pBaldurChitin->GetTlkTable().SetToken("EXWLNUM", sCount);
    const STRREF strExchange = c.nLeft == 1 ? rules.strExchangeOne : rules.strExchange;
    ShowText(c.nClass == CAIOBJECTTYPE_C_WIZARD ? rules.strLearn : strExchange);
    Show();
    lock.Unlock();
}

bool LearnPanelKey(CScreenCharacter* pCharacter, BYTE nKey)
{
    CUIPanel* pPanel = pCharacter->GetTopPopup();
    if (pPanel == NULL || pPanel->m_nID != kPanel || (nKey != VK_ESCAPE && nKey != VK_RETURN)) {
        return false;
    }
    if (nKey == VK_RETURN) {
        Close();
    }
    return true;
}

} // namespace iwd2ee
