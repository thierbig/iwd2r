#include "platform/achievement_list.h"

#include <algorithm>
#include <cstdio>
#include <iterator>
#include <sstream>

namespace platform::achievements {

namespace {

    const About kAbout[] = {
        { "prologue", "The palisade holds", "Finish the prologue.", false },
        { "chapter-1", "Drums in the north", "Finish Chapter One.", false },
        { "chapter-2", "A cold welcome", "Finish Chapter Two.", false },
        { "chapter-3", "Out of the woods", "Finish Chapter Three.", false },
        { "chapter-4", "The long way down", "Finish Chapter Four.", false },
        { "chapter-5", "The last road", "Finish Chapter Five.", false },
        { "finished", "A tale worth telling", "Finish the game.", false },
        { "travelled", "Well travelled", "Visit 75 places.", false },
        { "ghost", "A restless guest", "Give a ghost in Targos some comfort.", false },
        { "goblins", "Enough of war", "Talk a goblin chieftain into taking his clan home.", false },
        { "fell-wood", "Lights out", "Lay the dead of the Fell Wood to rest.", false },
        { "eight-chambers", "Eight doors", "Master the Eight Chambers of the Black Raven Monastery.", false },
        { "slaves", "Nobody's property", "Set all the slaves of the Severed Hand free.", true },
        { "battle-squares", "Square by square", "Win a fight of rank 5 or higher on the battle squares.", false },
        { "thorasskus", "Old scales", "Defeat the dragon Thorasskus.", true },
        { "xvim", "Not in my temple", "Defeat Iyachtu Xvim.", true },
        { "500", "Five hundred", "One hero has defeated 500 enemies.", false },
        { "heart-of-fury", "Heart of Fury", "Finish a chapter in Heart of Fury mode.", false },
        { "small-company", "Small company", "Finish a chapter with a party of one or two.", false },
        { "six-of-a-kind", "Six of a kind", "Finish a chapter with six heroes who all have the same single class.", false },
        { "all-present", "All present", "Finish Chapter One before anyone in the party has died.", false },
        { "14-days", "No time to lose", "Finish Chapter One within 14 days.", false },
        { "drinking", "Irongut", "Win a drinking contest.", false },
        { "dead-cat", "Good luck in the North", "Start a chapter with a dead cat in your pack.", false },
    };
    static_assert(std::size(kAbout) == kCount);

    // So that a broken file can't grow without end.
    constexpr size_t kMostEarned = 200;
    constexpr size_t kMostWatched = 8;

    bool IsDay(const std::string& text)
    {
        if (text.size() != 10)
            return false;
        for (size_t i = 0; i < text.size(); ++i) {
            if (i == 4 || i == 7 ? text[i] != '-' : text[i] < '0' || text[i] > '9')
                return false;
        }
        return true;
    }

    bool IsId(const std::string& text)
    {
        return !text.empty() && text.size() <= 40
            && std::all_of(text.begin(), text.end(), [](char c) { return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-'; });
    }

}

const About& Of(Id id) { return kAbout[static_cast<int>(id)]; }

const Earned* Record::Find(const std::string& id) const
{
    const auto at = std::find_if(earned.begin(), earned.end(), [&](const Earned& one) { return one.id == id; });
    return at == earned.end() ? nullptr : &*at;
}

void Record::Add(Id id, const std::string& day)
{
    if (!Has(id))
        earned.push_back({ Of(id).id, day });
}

Record Read(const std::string& text)
{
    Record record;
    std::istringstream lines(text);
    std::string line;
    while (std::getline(lines, line)) {
        std::istringstream words(line);
        std::string what;
        words >> what;
        if (what == "earned") {
            Earned one;
            words >> one.id >> one.day;
            if (!IsDay(one.day))
                one.day.clear();
            if (IsId(one.id) && record.Find(one.id) == nullptr && record.earned.size() < kMostEarned)
                record.earned.push_back(one);
        } else if (what == "watched") {
            Watched one;
            words >> one.chapter >> one.clock >> std::hex;
            for (uint32_t name = 0; one.party.size() < 6 && words >> name;)
                one.party.push_back(name);
            if (one.chapter > 0 && !one.party.empty())
                record.watched.push_back(one);
        }
    }
    if (record.watched.size() > kMostWatched)
        record.watched.erase(record.watched.begin(), record.watched.end() - kMostWatched);
    return record;
}

std::string Write(const Record& record)
{
    std::string text = "# The achievements of iwd2r. This file stays on this PC.\n";
    for (const Earned& one : record.earned)
        text += "earned " + one.id + (one.day.empty() ? "" : " " + one.day) + "\n";
    const size_t first = record.watched.size() > kMostWatched ? record.watched.size() - kMostWatched : 0;
    for (size_t i = first; i < record.watched.size(); ++i) {
        const Watched& one = record.watched[i];
        text += "watched " + std::to_string(one.chapter) + " " + std::to_string(one.clock);
        for (const uint32_t name : one.party) {
            char word[12];
            std::snprintf(word, sizeof(word), " %08x", static_cast<unsigned>(name));
            text += word;
        }
        text += "\n";
    }
    return text;
}

}
