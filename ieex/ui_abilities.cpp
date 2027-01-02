// The ability scores of a new character, IWD2EE's way: rolled and given out,
// rolled and adjusted, or bought; Reroll, Store, Recall and Reallocate.
//
// The rules, the buttons and the texts are IEex's (IEex_Key_State.lua:628-810,
// 1317-1484 and 1750-1812, IEex_Gui_State.lua:2207-2254, by the IWD2EE team;
// docs/THIRD_PARTY.md); no code is copied. Which way it goes and with what
// dice is what the installer wrote into IEex_WEIDU.LUA. Two things differ: a
// score never falls below 1 when a number is given out, and Enter does not
// leave the panel while numbers are left, as Done does not.
#include <cstdlib>
#include <string>

#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenCreateChar.h"
#include "CUIControlButton.h"
#include "CUIManager.h"
#include "CUIPanel.h"

#include "ui_logic.h"

namespace iwd2ee {
namespace {

    using ui::AbilityRules;
    using ui::AbilityScores;

    constexpr DWORD kClassPanel = 2;
    constexpr DWORD kPanel = 4;
    constexpr DWORD kRacePanel = 8;
    constexpr DWORD kFirstPlus = 16; // each followed by its minus
    constexpr DWORD kTextControl = 29;
    constexpr DWORD kReroll = 37;
    constexpr DWORD kStore = 38;
    constexpr DWORD kRecall = 39;
    constexpr DWORD kReallocate = 40;
    constexpr STRREF kGeneralHelp = 17247;
    constexpr STRREF kAtMost = 14838;
    constexpr STRREF kAtLeast = 14840;

    struct Texts {
        std::string sTotal;
        std::string sOpen;
        std::string sHelp1;
        std::string sHelp2;
        STRREF buttons[4] = {};
    };

    // Written once at start.
    bool g_bEnabled = false;
    int g_nWay = AbilityRules::kOriginal;
    // What the panel's text describes now; the game thread's.
    STRREF g_strHelp = kGeneralHelp;

    AbilityScores& TheScores()
    {
        static AbilityScores* const pScores = new AbilityScores;
        return *pScores;
    }
    Texts& TheTexts()
    {
        static Texts* const pTexts = new Texts;
        return *pTexts;
    }

    bool Rolls() { return g_nWay == AbilityRules::kAssign || g_nWay == AbilityRules::kAdjust; }

    // The six in the panel's order.
    struct Score {
        BYTE CCreatureFileHeader::*value;
        BYTE CScreenCreateChar::*least;
        BYTE CScreenCreateChar::*most;
        INT CScreenCreateChar::*bonus;
    };
    const Score kScores[AbilityScores::kCount] = {
        { &CCreatureFileHeader::m_STRBase, &CScreenCreateChar::m_nMinSTR, &CScreenCreateChar::m_nMaxSTR, &CScreenCreateChar::m_nModSTR },
        { &CCreatureFileHeader::m_DEXBase, &CScreenCreateChar::m_nMinDEX, &CScreenCreateChar::m_nMaxDEX, &CScreenCreateChar::m_nModDEX },
        { &CCreatureFileHeader::m_CONBase, &CScreenCreateChar::m_nMinCON, &CScreenCreateChar::m_nMaxCON, &CScreenCreateChar::m_nModCON },
        { &CCreatureFileHeader::m_INTBase, &CScreenCreateChar::m_nMinINT, &CScreenCreateChar::m_nMaxINT, &CScreenCreateChar::m_nModINT },
        { &CCreatureFileHeader::m_WISBase, &CScreenCreateChar::m_nMinWIS, &CScreenCreateChar::m_nMaxWIS, &CScreenCreateChar::m_nModWIS },
        { &CCreatureFileHeader::m_CHRBase, &CScreenCreateChar::m_nMinCHR, &CScreenCreateChar::m_nMaxCHR, &CScreenCreateChar::m_nModCHR },
    };

    // The character being made, held against the other threads while it lives.
    class Made {
    public:
        explicit Made(CScreenCreateChar* pCreateChar)
            : m_id(pCreateChar->GetSpriteId())
        {
            BYTE rc;
            do {
                rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_id, CGameObjectArray::THREAD_ASYNCH, reinterpret_cast<CGameObject**>(&m_pSprite), INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
            if (rc != CGameObjectArray::SUCCESS) {
                m_pSprite = NULL;
            }
        }
        ~Made()
        {
            if (m_pSprite != NULL) {
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
            }
        }
        Made(const Made&) = delete;
        Made& operator=(const Made&) = delete;
        CGameSprite* Get() const { return m_pSprite; }

    private:
        LONG m_id;
        CGameSprite* m_pSprite = NULL;
    };

    // The part of the descriptions that is IWD2EE's: totals, numbers left.
    void SetInfo()
    {
        std::string sInfo;
        if (Rolls()) {
            const AbilityScores& s = TheScores();
            const Texts& t = TheTexts();
            sInfo = ui::FillToken(ui::FillToken(t.sTotal, "<EXRRTOTAL>", std::to_string(s.Total())), "<EXRRRECTOTAL>", std::to_string(s.StoredTotal()));
            if (g_nWay == AbilityRules::kAssign) {
                std::string sOpen;
                for (auto it = s.now.open.rbegin(); it != s.now.open.rend(); ++it) {
                    sOpen += std::to_string(*it) + " ";
                }
                sInfo += ui::FillToken(t.sOpen, "<EXRRUNALLOCATED>", sOpen);
            }
            sInfo += t.sHelp1;
            if (g_nWay == AbilityRules::kAssign) {
                sInfo += t.sHelp2;
            }
            sInfo += "--------\n";
        }
        g_pBaldurChitin->GetTlkTable().SetToken("EXRRINFO", sInfo.c_str());
    }

    // The roll goes to the character and the panel.
    void Show(CScreenCreateChar* pCreateChar, CGameSprite* pSprite)
    {
        const AbilityScores& s = TheScores();
        for (int i = 0; i < AbilityScores::kCount; i++) {
            const BYTE nScore = static_cast<BYTE>(s.now.scores[i]);
            pSprite->m_baseStats.*kScores[i].value = nScore;
            if (g_nWay == AbilityRules::kAssign) {
                pCreateChar->*kScores[i].least = nScore;
                pCreateChar->*kScores[i].most = nScore;
            }
        }
        pCreateChar->m_nExtraAbilityPoints = g_nWay == AbilityRules::kAssign ? s.Next() : s.now.nPoints;
        SetInfo();
        pCreateChar->UpdatePopupPanel(kPanel, pSprite);
        pCreateChar->UpdateHelp(kPanel, kTextControl, g_strHelp);
    }

    // The points the player moved with the engine's own plus and minus.
    void TakePoints(CScreenCreateChar* pCreateChar, CGameSprite* pSprite)
    {
        if (g_nWay == AbilityRules::kAdjust) {
            int scores[AbilityScores::kCount];
            for (int i = 0; i < AbilityScores::kCount; i++) {
                scores[i] = pSprite->m_baseStats.*kScores[i].value;
            }
            TheScores().Set(scores, pCreateChar->m_nExtraAbilityPoints);
        }
    }

    class RollButton : public CUIControlButton {
    public:
        RollButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo, STRREF strText)
            : CUIControlButton(pPanel, pInfo, LBUTTON, 1)
        {
            SetText(CBaldurEngine::FetchString(strText));
        }
        // Quick clicks count, as with the original's own Reroll.
        BOOL OnLButtonDblClk(CPoint pt) override { return OnLButtonDown(pt); }
        void OnLButtonClick(CPoint) override
        {
            CScreenCreateChar* pCreateChar = g_pBaldurChitin->m_pEngineCreateChar;
            const Made made(pCreateChar);
            if (made.Get() == NULL) {
                return;
            }
            AbilityScores& s = TheScores();
            TakePoints(pCreateChar, made.Get());
            switch (m_nID) {
            case kReroll:
                s.Reroll(RollDie);
                break;
            case kStore:
                s.Store();
                break;
            case kRecall:
                s.Recall();
                break;
            default:
                s.TakeAllBack();
                break;
            }
            Show(pCreateChar, made.Get());
        }
    };

    void AddButton(CUIPanel* pPanel, DWORD nId, WORD x, WORD y, bool bLarge, STRREF strText)
    {
        UI_CONTROL_BUTTON info = {};
        info.base.nID = nId;
        info.base.x = x;
        info.base.y = y;
        info.base.nWidth = bLarge ? 253 : 117;
        info.base.nHeight = bLarge ? 32 : 25;
        CResRef(bLarge ? "GBTNLRG" : "GBTNSTD").GetResRef(info.refBam);
        info.nNormalFrame = 1;
        info.nPressedFrame = 2;
        info.nDisabledFrame = 3;
        pPanel->m_lControls.AddTail(new RollButton(pPanel, &info, strText));
    }

    // One step, for its price.
    void Buy(CScreenCreateChar* pCreateChar, CGameSprite* pSprite, const Score& score, bool bMore)
    {
        const AbilityRules& rules = TheScores().rules;
        BYTE& nValue = pSprite->m_baseStats.*score.value;
        INT nPoints = pCreateChar->m_nExtraAbilityPoints;
        const INT nBonus = pCreateChar->*score.bonus;
        if (bMore && nPoints > 0) {
            const int nCost = rules.Cost(nValue + 1 - nBonus);
            if (nValue >= pCreateChar->*score.most) {
                pCreateChar->UpdateHelp(kPanel, kTextControl, kAtMost);
            } else if (nCost <= nPoints) {
                nValue++;
                nPoints -= nCost;
            }
        } else if (!bMore) {
            if (nValue <= pCreateChar->*score.least) {
                pCreateChar->UpdateHelp(kPanel, kTextControl, kAtLeast);
            } else {
                nPoints += rules.Cost(nValue - nBonus);
                nValue--;
            }
        }
        pCreateChar->m_nExtraAbilityPoints = nPoints;
        pCreateChar->UpdatePopupPanel(kPanel, pSprite);
    }

} // namespace

void SetAbilityRolls(bool enabled)
{
    g_bEnabled = enabled;
}

void ReadAbilityRules(const std::function<std::string(const std::string&)>& text)
{
    const auto number = [&](const std::string& name) { return std::atoi(text(name).c_str()); };
    AbilityRules& rules = TheScores().rules;
    rules.nWay = number("ex_new_ability_score_system");
    rules.nDice = number("ex_new_ability_score_dicenumber");
    rules.nSides = number("ex_new_ability_score_dicesize");
    rules.nIgnored = number("ex_new_ability_score_ignored_dice");
    rules.nLeastTotal = number("ex_automatic_reroll_minimum_total");
    rules.nLeastBest = number("ex_automatic_reroll_minimum_stat");
    rules.nPoints = number("ex_new_ability_score_total_points");
    for (int i = 1; rules.nWay == AbilityRules::kBuy && i <= AbilityScores::kMost; i++) {
        rules.costs.push_back(number("ex_new_ability_score_increase_cost[" + std::to_string(i) + "] or 1"));
    }
    TheScores().Forget();
    Texts& t = TheTexts();
    t.sTotal = text("ex_str_ability_roll_total");
    t.sOpen = text("ex_str_ability_roll_unallocated");
    t.sHelp1 = text("ex_str_ability_roll_help_1");
    t.sHelp2 = text("ex_str_ability_roll_help_2");
    for (int i = 0; i < 4; i++) {
        t.buttons[i] = static_cast<STRREF>(number("ex_tra_" + std::to_string(55757 + i)));
    }
    const bool bRolls = rules.nDice > rules.nIgnored && rules.nSides > 0;
    if (g_bEnabled && (rules.nWay == AbilityRules::kBuy || (bRolls && (rules.nWay == AbilityRules::kAssign || rules.nWay == AbilityRules::kAdjust)))) {
        g_nWay = rules.nWay;
    }
}

void AddAbilityButtons(CScreenCreateChar* pCreateChar)
{
    CUIPanel* pPanel = pCreateChar->GetManager()->GetPanel(kPanel);
    if (!Rolls() || pPanel == NULL || pPanel->GetControl(kReroll) != NULL) {
        return;
    }
    const Texts& t = TheTexts();
    AddButton(pPanel, kReroll, 22, 320, true, t.buttons[0]);
    AddButton(pPanel, kStore, 22, 360, false, t.buttons[1]);
    AddButton(pPanel, kRecall, 158, 360, false, t.buttons[2]);
    if (g_nWay == AbilityRules::kAssign) {
        AddButton(pPanel, kReallocate, 22, 393, true, t.buttons[3]);
    }
}

// The original button looks up the spell by control ID minus two, including
// for help and deselection. Continue that numbering and the SPLBUT grid.
// Reset runs before the panel is shown, also on Back from the domain step.
void ResetClericRow(CUIPanel* pPanel, CGameSprite* pSprite, bool bDomain)
{
    using ui::ClericRow;
    using Button = CUIControlButtonCharGenMemorizedDivineSpellSelection;
    const BYTE nClass = pSprite->m_startTypeAI.m_nClass;
    CGameSpriteSpellList* pSpells = nClass == CAIOBJECTTYPE_C_CLERIC ? pSprite->GetSpellsAtLevel(nClass, 0) : nullptr;
    const unsigned nCount = ClericRow::Count(pSpells ? static_cast<unsigned>(pSpells->m_List.size()) : 0, bDomain);
    for (unsigned i = 0; i < ClericRow::kColumns; ++i) {
        const unsigned nIndex = ClericRow::kFirst + i;
        const DWORD nId = 2 + nIndex;
        auto* pControl = pPanel->GetControl(nId);
        auto* pButton = dynamic_cast<Button*>(pControl);
        if (pControl != nullptr && pButton == nullptr) {
            continue;
        }
        if (i >= nCount) {
            if (pButton != nullptr) {
                pPanel->RemoveControl(nId);
            }
            continue;
        }
        if (pButton == nullptr) {
            UI_CONTROL_BUTTON info = {};
            info.base.nID = nId;
            info.base.x = static_cast<WORD>(21 + 43 * i);
            info.base.y = 99 + 2 * 44;
            info.base.nWidth = 40;
            info.base.nHeight = 39;
            CResRef("SPLBUT").GetResRef(info.refBam);
            info.nNormalFrame = 1;
            info.nPressedFrame = 2;
            info.nDisabledFrame = 3;
            pButton = new Button(pPanel, &info);
            pPanel->m_lControls.AddTail(pButton);
        }
        pButton->SetSelected(FALSE);
        pButton->SetSpell(g_pBaldurChitin->GetObjectGame()->m_spells.Get(pSpells->Get(nIndex)->m_nID));
    }
}

void OnCreationPanel(DWORD nPanel)
{
    if (Rolls() && (nPanel == kClassPanel || nPanel == kRacePanel)) {
        TheScores().Forget();
    }
}

void StartAbilities(CScreenCreateChar* pCreateChar, CGameSprite* pSprite)
{
    g_strHelp = kGeneralHelp;
    if (!Rolls()) {
        if (g_nWay == AbilityRules::kBuy) {
            pCreateChar->m_nExtraAbilityPoints = TheScores().rules.nPoints;
        }
        SetInfo();
        pCreateChar->UpdateHelp(kPanel, kTextControl, g_strHelp);
        return;
    }
    AbilityScores& s = TheScores();
    for (int i = 0; i < AbilityScores::kCount; i++) {
        s.bonus[i] = pCreateChar->*kScores[i].bonus;
    }
    if (!s.now.Any()) {
        s.Reroll(RollDie);
    }
    Show(pCreateChar, pSprite);
}

void NoteAbilityHelp(DWORD nPanel, STRREF strText)
{
    if (nPanel == kPanel) {
        g_strHelp = strText == kAtMost || strText == kAtLeast ? kGeneralHelp : strText;
    }
}

bool HasOpenAbilities()
{
    return g_nWay == AbilityRules::kAssign && !TheScores().now.open.empty();
}

bool AdjustsAbility(CScreenCreateChar* pCreateChar, DWORD nControl)
{
    if (g_nWay != AbilityRules::kAssign && g_nWay != AbilityRules::kBuy) {
        return false;
    }
    const Made made(pCreateChar);
    if (made.Get() == NULL || nControl < kFirstPlus || nControl >= kFirstPlus + 2 * AbilityScores::kCount) {
        return true;
    }
    const int nScore = static_cast<int>(nControl - kFirstPlus) / 2;
    const bool bMore = (nControl - kFirstPlus) % 2 == 0;
    if (g_nWay == AbilityRules::kBuy) {
        Buy(pCreateChar, made.Get(), kScores[nScore], bMore);
        return true;
    }
    AbilityScores& s = TheScores();
    if (bMore && s.now.open.empty()) {
        return true; // its description stays
    }
    if (bMore) {
        s.Give(nScore);
    } else {
        s.TakeBack(nScore);
    }
    g_strHelp = kGeneralHelp;
    Show(pCreateChar, made.Get());
    return true;
}

} // namespace iwd2ee
