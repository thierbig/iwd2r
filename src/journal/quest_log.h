// The journal's entries sorted into quests with the table of quest_table.h:
// which are open, which are finished, and what belongs to no quest. No engine
// types, so the tests can feed it.
#pragma once

#include <functional>
#include <string>
#include <vector>

namespace iwd2 {
namespace journal {

    enum class Step {
        Opens,
        Continues,
        Ends,
        Mentions,
    };

    // What an entry does to a quest; quest is an index into kQuestRows.
    struct Link {
        int quest;
        Step step;
    };

    enum class State {
        Open,
        Finished,
        ChapterOver, // never finished, and its places can't be reached any more
    };

    struct Quest {
        int row; // in kQuestRows
        State state;
        std::vector<int> entries; // indices of the given entries, oldest first
    };

    struct Log {
        // The quest with the newest entry first.
        std::vector<Quest> open;
        std::vector<Quest> finished; // and those whose chapter is over
        std::vector<int> other; // oldest first
    };

    // What a text number does; empty for one the table doesn't know.
    const std::vector<Link>& LinksOf(int text);
    bool IsKnownToBeNoQuest(int text);

    // The texts must be those the table was written for: the game's 47175, or more
    // with a mod's own behind them. Translations keep the numbers.
    bool KnowsTexts(unsigned long count);

    // entries are text numbers, oldest first; variable gives a game variable's
    // value, 0 when it isn't set.
    Log Sort(const std::vector<int>& entries, int chapter, const std::function<int(const char*)>& variable);

    // "NAME>=1 OTHER>=2": whether any of them holds.
    bool AnyHolds(const std::string& conditions, const std::function<int(const char*)>& variable);

} // namespace journal
} // namespace iwd2
