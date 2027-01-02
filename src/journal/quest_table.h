// The quests behind the journal's entries: our own table, written by reading
// every entry a dialogue or a script of the game can add. It holds text
// numbers, variable names and titles in our own words; no text of the game.
//
// The journal of the exe has entry types for open and finished quests, but
// the game's data gives every entry the plain type, so nothing in it says
// which entries belong together.
#pragma once

namespace iwd2 {
namespace journal {

    struct QuestRow {
        const char* id;
        // The last chapter (0 is Targos) in which the party can still reach the
        // places of the quest. The world map joins chapters 0 and 1, 3 and 4, and
        // 5 and 6; chapter 2 stands alone.
        int lastChapter;
        // Game variables that say the quest is finished where no entry does:
        // "NAME>=1", several with spaces between them, any one is enough.
        const char* done;
        const char* title;
        // The entries: a text number and what the entry does to the quest:
        //   o  opens it
        //   c  continues it
        //   e  ends it
        //   m  only mentions it: a hint that belongs to the quest when the quest
        //      is known from another entry, and to no quest otherwise
        const char* entries;
    };

    extern const QuestRow kQuestRows[];
    extern const int kQuestRowCount;

    // Entries that belong to no quest: tales, warnings, people met.
    extern const char* const kNoQuestEntries;

} // namespace journal
} // namespace iwd2
