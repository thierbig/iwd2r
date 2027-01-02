// The note over the world that something was added to the journal (iwd2r's
// "Journal Popup", platform/journal_note.h).
#pragma once

#include "mfc.h"

#include "BalDataTypes.h"

class CScreenWorld;

namespace iwd2 {
namespace journal {

    // A new entry went into the journal. Any thread.
    void NoteAdded(STRREF strText);
    // Another game, or the player reads the journal: nothing to tell any more.
    void ForgetNotes();
    // A tick of the world's screen.
    void UpdateNote(CScreenWorld& world);

} // namespace journal
} // namespace iwd2
