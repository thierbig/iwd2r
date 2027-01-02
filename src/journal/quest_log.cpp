#include "journal/quest_log.h"

#include "journal/quest_table.h"

#include <algorithm>
#include <cstdlib>
#include <map>
#include <set>
#include <sstream>

namespace iwd2 {
namespace journal {

    namespace {

        Step StepOf(char letter)
        {
            switch (letter) {
            case 'o':
                return Step::Opens;
            case 'e':
                return Step::Ends;
            case 'm':
                return Step::Mentions;
            default:
                return Step::Continues;
            }
        }

        std::map<int, std::vector<Link>> ReadLinks()
        {
            std::map<int, std::vector<Link>> links;
            for (int row = 0; row < kQuestRowCount; row++) {
                std::istringstream words(kQuestRows[row].entries);
                std::string word;
                while (words >> word) {
                    links[std::atoi(word.c_str())].push_back({ row, StepOf(word.back()) });
                }
            }
            return links;
        }

        std::set<int> ReadNoQuest()
        {
            std::set<int> texts;
            std::istringstream words(kNoQuestEntries);
            int text;
            while (words >> text) {
                texts.insert(text);
            }
            return texts;
        }

    } // namespace

    const std::vector<Link>& LinksOf(int text)
    {
        static const std::map<int, std::vector<Link>> links = ReadLinks();
        static const std::vector<Link> none;
        const auto it = links.find(text);
        return it != links.end() ? it->second : none;
    }

    bool IsKnownToBeNoQuest(int text)
    {
        static const std::set<int> texts = ReadNoQuest();
        return texts.count(text) != 0;
    }

    bool KnowsTexts(unsigned long count)
    {
        return count >= 47175;
    }

    bool AnyHolds(const std::string& conditions, const std::function<int(const char*)>& variable)
    {
        std::istringstream words(conditions);
        std::string word;
        while (words >> word) {
            const size_t at = word.find(">=");
            if (at != std::string::npos && variable(word.substr(0, at).c_str()) >= std::atoi(word.c_str() + at + 2)) {
                return true;
            }
        }
        return false;
    }

    Log Sort(const std::vector<int>& entries, int chapter, const std::function<int(const char*)>& variable)
    {
        // The quests the party knows: a mention alone doesn't make one known.
        std::map<int, Quest> quests;
        std::set<int> ended;
        for (int text : entries) {
            for (const Link& link : LinksOf(text)) {
                if (link.step != Step::Mentions) {
                    quests[link.quest].row = link.quest;
                }
                if (link.step == Step::Ends) {
                    ended.insert(link.quest);
                }
            }
        }

        Log log;
        for (int index = 0; index < static_cast<int>(entries.size()); index++) {
            bool placed = false;
            for (const Link& link : LinksOf(entries[index])) {
                const auto it = quests.find(link.quest);
                if (it != quests.end()) {
                    it->second.entries.push_back(index);
                    placed = true;
                }
            }
            if (!placed) {
                log.other.push_back(index);
            }
        }

        for (auto& known : quests) {
            Quest& quest = known.second;
            const QuestRow& row = kQuestRows[quest.row];
            if (ended.count(quest.row) != 0 || AnyHolds(row.done, variable)) {
                quest.state = State::Finished;
            } else if (chapter > row.lastChapter) {
                quest.state = State::ChapterOver;
            } else {
                quest.state = State::Open;
            }
            (quest.state == State::Open ? log.open : log.finished).push_back(quest);
        }

        const auto newerFirst = [](const Quest& a, const Quest& b) {
            return a.entries.back() != b.entries.back() ? a.entries.back() > b.entries.back() : a.row > b.row;
        };
        std::sort(log.open.begin(), log.open.end(), newerFirst);
        std::sort(log.finished.begin(), log.finished.end(), newerFirst);
        return log;
    }

} // namespace journal
} // namespace iwd2
