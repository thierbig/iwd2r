#include "journal/quest_pages.h"

#include "CBaldurChitin.h"
#include "CGameJournal.h"
#include "CInfGame.h"
#include "CScreenJournal.h"
#include "CUIControlButton.h"
#include "CUIControlScrollBar.h"
#include "CUIControlTextDisplay.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CUtil.h"
#include "journal/quest_log.h"
#include "journal/quest_table.h"
#include "platform/player_options.h"

#include <set>
#include <string>
#include <vector>

namespace iwd2 {
namespace journal {

    namespace {

        constexpr DWORD kMainPanel = 2;
        constexpr DWORD kEntries = 1;
        constexpr DWORD kPreviousChapter = 3;
        constexpr DWORD kNextChapter = 4;
        constexpr DWORD kHeading = 5;
        constexpr DWORD kFirstButton = 100; // one for each Page

        constexpr int kPageCount = 4;
        const char* const kButtonTexts[kPageCount] = { "Chapters", "Open", "Finished", "Other" };
        const char* const kHeadings[kPageCount] = { "", "Open quests", "Finished quests", "Everything else" };
        const char* const kEmpty[kPageCount] = { "", "No open quests.", "No finished quests.", "Nothing else." };

        constexpr COLORREF kTitleColor = RGB(255, 170, 80);
        constexpr COLORREF kFadedColor = RGB(170, 170, 170);
        // The display drops its oldest texts past this many; an entry takes three.
        constexpr SHORT kMostTexts = 256;
        constexpr SHORT kMostTextsOfQuests = 8192;

        Page g_page = Page::Open;
        bool g_added = false; // the buttons were made once in this run
        // The quests folded the other way than their page does: open ones show
        // their entries, finished ones don't.
        std::set<int> g_turned;
        constexpr STRREF kNone = static_cast<STRREF>(-1);
        STRREF g_wanted = kNone; // the entry to open the journal at

        CUIControlTextDisplay* Text(CScreenJournal* pScreen, DWORD nId)
        {
            return static_cast<CUIControlTextDisplay*>(pScreen->GetManager()->GetPanel(kMainPanel)->GetControl(nId));
        }

        bool On()
        {
            if (!platform::player_options::On(platform::player_options::Option::QuestJournal)) {
                return false;
            }
            CTlkTable& table = g_pBaldurChitin->GetTlkTable();
            POSITION pos = table.m_mapTlkFiles.GetStartPosition();
            while (pos != NULL) {
                USHORT nKey;
                CTlkFile* pFile;
                table.m_mapTlkFiles.GetNextAssoc(pos, nKey, pFile);
                if (!KnowsTexts(pFile->m_header.nStrEntries)) {
                    return false;
                }
            }
            return true;
        }

        class PageButton : public CUIControlButton {
        public:
            PageButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo, Page page)
                : CUIControlButton(pPanel, pInfo, LBUTTON, 1)
                , m_page(page)
            {
                SetText(CString(kButtonTexts[static_cast<int>(page)]));
            }

            void OnLButtonClick(CPoint) override
            {
                CScreenJournal* pScreen = g_pBaldurChitin->m_pEngineJournal;
                if (g_page != m_page) {
                    g_page = m_page;
                    pScreen->UpdateMainPanel();
                    pScreen->PlayGUISound(CBaldurEngine::RESREF_SOUND_PRIESTSCROLL);
                }
            }
            void OnLButtonDoubleClick(CPoint pt) override { OnLButtonClick(pt); }

            void Mark()
            {
                m_cVidFont.SetColor(g_page == m_page ? RGB(255, 200, 90) : RGB(255, 255, 255), RGB(25, 25, 25), FALSE);
                InvalidateRect();
            }

        private:
            Page m_page;
        };

        void AddButtons(CUIPanel* pPanel)
        {
            g_added = true;
            for (int page = 0; page < kPageCount; page++) {
                UI_CONTROL_BUTTON info = {};
                info.base.nID = kFirstButton + static_cast<DWORD>(page);
                info.base.x = static_cast<WORD>(244 + 118 * page);
                info.base.y = 62;
                info.base.nWidth = 117;
                info.base.nHeight = 25;
                CResRef("GBTNSTD").GetResRef(info.refBam);
                info.nNormalFrame = 1;
                info.nPressedFrame = 2;
                info.nDisabledFrame = 3;
                pPanel->m_lControls.AddTail(new PageButton(pPanel, &info, static_cast<Page>(page)));
            }
        }

        int GameVariable(const char* szName)
        {
            CVariable* pVariable = g_pBaldurChitin->GetObjectGame()->GetVariables()->FindKey(CString(szName));
            return pVariable != NULL ? static_cast<int>(pVariable->m_intValue) : 0;
        }

        // Every chapter's entries the player may see, oldest first.
        std::vector<CGameJournalEntry*> Entries()
        {
            std::vector<CGameJournalEntry*> entries;
            CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
            const BYTE bControlled = pGame->GetCharactersControlled();
            CGameJournal* pJournal = pGame->GetJournal();
            for (INT nChapter = 0; nChapter < CGameJournal::NUM_CHAPTERS; nChapter++) {
                POSITION pos = pJournal->m_aChapters[nChapter]->GetHeadPosition();
                while (pos != NULL) {
                    CGameJournalEntry* pEntry = pJournal->m_aChapters[nChapter]->GetNext(pos);
                    if ((bControlled & pEntry->m_bCharacter) != 0) {
                        entries.push_back(pEntry);
                    }
                }
            }
            return entries;
        }

        Log SortJournal(const std::vector<CGameJournalEntry*>& entries)
        {
            std::vector<int> texts;
            for (const CGameJournalEntry* pEntry : entries) {
                texts.push_back(static_cast<int>(pEntry->m_strText));
            }
            return Sort(texts, g_pBaldurChitin->GetObjectGame()->GetCurrentChapter(), GameVariable);
        }

        void WriteLine(CUIControlTextDisplay* pText, const CString& sLine, COLORREF rgbColor, LONG lMarker)
        {
            pText->DisplayString(CString(""), sLine, rgbColor, rgbColor, lMarker, FALSE, TRUE);
        }

        bool IsUnfolded(const Quest& quest)
        {
            return (quest.state == State::Open) != (g_turned.count(quest.row) != 0);
        }

        void WriteHeading(CScreenJournal* pScreen)
        {
            CUIControlTextDisplay* pText = Text(pScreen, kHeading);
            pText->RemoveAll();
            pText->m_sNameSeparator = CString(" ");
            pText->DisplayString(CString(""), CString(kHeadings[static_cast<int>(g_page)]), pText->m_rgbLabelColor, pText->m_rgbTextColor, -1, FALSE, TRUE);
        }

        // Writes the page; the answer is the line for the top to see the wanted
        // entry, or -1.
        INT WriteEntries(CUIControlTextDisplay* pText, STRREF strWanted = kNone)
        {
            INT nWanted = -1;
            const std::vector<CGameJournalEntry*> entries = Entries();
            const Log log = SortJournal(entries);

            pText->RemoveAll();
            pText->field_A68 = kMostTextsOfQuests;

            if (g_page == Page::Other) {
                for (int index : log.other) {
                    if (entries[index]->m_strText == strWanted) {
                        nWanted = pText->m_plstStrings->GetCount();
                    }
                    entries[index]->UpdateTextDisplay(pText);
                }
                if (log.other.empty()) {
                    WriteLine(pText, CString(kEmpty[static_cast<int>(g_page)]), kFadedColor, -1);
                }
                return nWanted;
            }

            const std::vector<Quest>& quests = g_page == Page::Open ? log.open : log.finished;
            for (const Quest& quest : quests) {
                const bool over = quest.state == State::ChapterOver;
                const bool unfolded = IsUnfolded(quest);
                const INT nTitle = pText->m_plstStrings->GetCount();
                CString sTitle(unfolded ? "-  " : "+  ");
                sTitle += kQuestRows[quest.row].title;
                if (over) {
                    sTitle += "  (chapter over)";
                }
                WriteLine(pText, sTitle, over ? kFadedColor : kTitleColor, quest.row);
                if (unfolded) {
                    for (int index : quest.entries) {
                        if (entries[index]->m_strText == strWanted && nWanted < 0) {
                            // With the title over it where both fit.
                            const INT nLine = pText->m_plstStrings->GetCount();
                            nWanted = nLine - nTitle < pText->field_A6A / 2 ? nTitle : nLine;
                        }
                        entries[index]->UpdateTextDisplay(pText);
                    }
                }
            }
            if (quests.empty()) {
                WriteLine(pText, CString(kEmpty[static_cast<int>(g_page)]), kFadedColor, -1);
            }
            return nWanted;
        }

        // Turns to the page with the entry and unfolds its quest.
        void TurnTo(STRREF strText)
        {
            const std::vector<CGameJournalEntry*> entries = Entries();
            const Log log = SortJournal(entries);
            g_page = Page::Other;
            const auto look = [&](const std::vector<Quest>& quests, Page page) {
                for (const Quest& quest : quests) {
                    for (int index : quest.entries) {
                        if (g_page == Page::Other && entries[index]->m_strText == strText) {
                            g_page = page;
                            if (!IsUnfolded(quest) && g_turned.erase(quest.row) == 0) {
                                g_turned.insert(quest.row);
                            }
                        }
                    }
                }
            };
            look(log.open, Page::Open);
            look(log.finished, Page::Finished);
        }

        // The line at the top of the display, as far down as the text allows.
        void ScrollTo(CUIControlTextDisplay* pText, INT nLine)
        {
            const INT nLast = pText->m_plstStrings->GetCount() - pText->field_A6A;
            const INT nTop = nLine < nLast ? nLine : nLast;
            pText->SetTopString(pText->m_plstStrings->FindIndex(nTop > 0 ? nTop : 0));
        }

    } // namespace

    void OpenAt(STRREF strText) { g_wanted = strText; }

    void ShowWanted(CScreenJournal* pScreen)
    {
        const STRREF strWanted = g_wanted;
        g_wanted = kNone;
        if (strWanted == kNone) {
            return;
        }
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        CUIControlTextDisplay* pText = Text(pScreen, kEntries);
        // The chapter's entries again, to know the line.
        pText->RemoveAll();
        INT nLine = -1;
        auto* pEntries = pGame->GetJournal()->m_aChapters[pScreen->m_nChapter];
        POSITION pos = pEntries->GetHeadPosition();
        while (pos != NULL) {
            CGameJournalEntry* pEntry = pEntries->GetNext(pos);
            if ((pGame->GetCharactersControlled() & pEntry->m_bCharacter) != 0) {
                if (pEntry->m_strText == strWanted) {
                    nLine = pText->m_plstStrings->GetCount();
                }
                pEntry->UpdateTextDisplay(pText);
            }
        }
        ScrollTo(pText, nLine < 0 ? pText->m_plstStrings->GetCount() : nLine);
    }

    void PrepareScreen(CScreenJournal* pScreen)
    {
        if (!On() && !g_added) {
            return;
        }
        CUIManager* pManager = pScreen->GetManager();
        CUIPanel* pPanel = pManager->GetPanel(kMainPanel);
        const bool there = pPanel->GetControl(kFirstButton) != NULL;
        if (On() == there) {
            return;
        }
        CSingleLock lock(&(pManager->field_36), TRUE);
        if (!there) {
            AddButtons(pPanel);
            return;
        }
        for (int page = 0; page < kPageCount; page++) {
            pPanel->RemoveControl(kFirstButton + static_cast<DWORD>(page));
        }
        static_cast<CUIControlButton*>(pPanel->GetControl(kPreviousChapter))->SetEnabled(TRUE);
        static_cast<CUIControlButton*>(pPanel->GetControl(kNextChapter))->SetEnabled(TRUE);
        Text(pScreen, kEntries)->field_A68 = kMostTexts;
    }

    bool ShowPage(CScreenJournal* pScreen)
    {
        if (!g_added) {
            return false;
        }
        CUIPanel* pPanel = pScreen->GetManager()->GetPanel(kMainPanel);
        if (pPanel->GetControl(kFirstButton) == NULL) {
            return false;
        }
        const STRREF strWanted = g_wanted;
        if (strWanted != kNone) {
            TurnTo(strWanted);
            g_wanted = kNone;
        }
        const BOOL bChapters = g_page == Page::Chapters;
        {
            // The main thread may be drawing the buttons.
            CSingleLock lock(&(pScreen->GetManager()->field_36), TRUE);
            for (int page = 0; page < kPageCount; page++) {
                static_cast<PageButton*>(pPanel->GetControl(kFirstButton + static_cast<DWORD>(page)))->Mark();
            }
            static_cast<CUIControlButton*>(pPanel->GetControl(kPreviousChapter))->SetEnabled(bChapters);
            static_cast<CUIControlButton*>(pPanel->GetControl(kNextChapter))->SetEnabled(bChapters);
        }

        CUIControlTextDisplay* pText = Text(pScreen, kEntries);
        if (bChapters) {
            pText->field_A68 = kMostTexts;
            return false;
        }
        WriteHeading(pScreen);
        const INT nWanted = WriteEntries(pText, strWanted);
        if (nWanted >= 0) {
            ScrollTo(pText, nWanted);
        } else if (g_page == Page::Other) {
            pText->ScrollToBottom();
        } else {
            ScrollTo(pText, 0);
        }
        return true;
    }

    bool OnPageKey(CScreenJournal* pScreen, int direction)
    {
        if (!g_added || g_page == Page::Chapters || pScreen->GetManager()->GetPanel(kMainPanel)->GetControl(kFirstButton) == NULL) {
            return false;
        }
        CUIControlTextDisplay* pText = Text(pScreen, kEntries);
        if (direction < 0) {
            pText->OnPageUp(static_cast<DWORD>(-1));
        } else {
            pText->OnPageDown(static_cast<DWORD>(-1));
        }
        return true;
    }

    void OnTextClick(CPoint pt)
    {
        CScreenJournal* pScreen = g_pBaldurChitin->m_pEngineJournal;
        if (!g_added || g_page == Page::Chapters || pScreen->GetManager()->GetPanel(kMainPanel)->GetControl(kFirstButton) == NULL) {
            return;
        }
        CUIControlTextDisplay* pText = Text(pScreen, kEntries);
        const INT nLine = pText->field_5A + (pt.y - pText->m_ptOrigin.y + pText->field_A62) / pText->m_nFontHeight;
        if (nLine < 0 || nLine >= pText->m_plstStrings->GetCount()) {
            return;
        }
        const LONG lRow = pText->m_plstStrings->GetAt(pText->m_plstStrings->FindIndex(nLine))->GetMarker();
        if (lRow < 0) {
            return;
        }
        const INT nTop = pText->field_5A;
        if (g_turned.erase(static_cast<int>(lRow)) == 0) {
            g_turned.insert(static_cast<int>(lRow));
        }
        WriteEntries(pText);
        // What stands above the title is unchanged, so it stays where it is.
        ScrollTo(pText, nTop);
    }

} // namespace journal
} // namespace iwd2
