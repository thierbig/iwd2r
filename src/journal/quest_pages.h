// The journal with quests (iwd2r's "Quest Journal", off by default): three
// pages beside the plain journal of the chapters, for open quests, finished
// ones and everything else. A quest's entries stand together under its title,
// and a click on the title folds them. quest_log.h says what goes where.
//
// With the option off, and with texts the quest table wasn't written for, the
// journal is the original's.
#pragma once

#include "mfc.h"

#include "BalDataTypes.h"

class CScreenJournal;

namespace iwd2 {
namespace journal {

    enum class Page {
        Chapters, // the plain journal
        Open,
        Finished,
        Other,
    };

    // The screen was opened: puts the pages' buttons there, or takes them away.
    void PrepareScreen(CScreenJournal* pScreen);
    // Whether a page of quests was written into the texts; the plain journal
    // otherwise.
    bool ShowPage(CScreenJournal* pScreen);
    // Page Up and Page Down turn the text, not the chapter, on a page of quests.
    bool OnPageKey(CScreenJournal* pScreen, int direction);
    // The screen shows this entry when it is opened next.
    void OpenAt(STRREF strText);
    // The plain journal is written: scrolls to what OpenAt asked for, if anything.
    void ShowWanted(CScreenJournal* pScreen);
    // A click on the entries.
    void OnTextClick(CPoint pt);

} // namespace journal
} // namespace iwd2
