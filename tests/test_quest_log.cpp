// The journal's entries sorted into quests (src/journal/quest_log.h), the
// table behind it, and, with the game's data, that every entry a dialogue or a
// script can write is in the table.
#include <catch2/catch_test_macros.hpp>

#include "journal/quest_log.h"
#include "journal/quest_table.h"

#include <algorithm>
#include <cctype>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace fs = std::filesystem;
namespace journal = iwd2::journal;

namespace {

int Nothing(const char*) { return 0; }

const journal::Quest* Find(const std::vector<journal::Quest>& quests, const std::string& id)
{
    for (const journal::Quest& quest : quests) {
        if (id == journal::kQuestRows[quest.row].id)
            return &quest;
    }
    return nullptr;
}

// The dialogues, scripts and tables of an install: the archives that hold
// them, and the Override folder over them.
class GameFiles {
public:
    explicit GameFiles(const fs::path& game)
    {
        const std::string key = Read(Child(game, "chitin.key"));
        const uint32_t archives = Le(key, 8, 4), files = Le(key, 12, 4), archivesAt = Le(key, 16, 4), filesAt = Le(key, 20, 4);
        std::map<uint32_t, std::string> read;
        for (uint32_t i = 0; i < files; i++) {
            const size_t at = filesAt + size_t(14) * i;
            const char* extension = Extension(Le(key, at + 8, 2));
            if (extension == nullptr)
                continue;
            const uint32_t place = Le(key, at + 10, 4), archive = place >> 20;
            REQUIRE(archive < archives);
            if (read.count(archive) == 0) {
                std::string name = key.c_str() + Le(key, archivesAt + size_t(12) * archive + 4, 4);
                std::replace(name.begin(), name.end(), '\\', '/');
                fs::path path = game;
                for (const fs::path& part : fs::path(name))
                    path = Child(path, part.string());
                read[archive] = Read(path);
                REQUIRE(read[archive].compare(0, 8, "BIFFV1  ") == 0);
            }
            const std::string& data = read[archive];
            const size_t entry = Le(data, 16, 4) + size_t(16) * (place & 0x3FFF);
            m_files[Lower(std::string(key.c_str() + at, strnlen(key.c_str() + at, 8))) + extension]
                = data.substr(Le(data, entry + 4, 4), Le(data, entry + 8, 4));
        }
        std::error_code ec;
        for (const auto& file : fs::directory_iterator(Child(game, "override"), ec)) {
            const std::string name = Lower(file.path().filename().string());
            const std::string extension = Lower(file.path().extension().string());
            if (extension == ".dlg" || extension == ".bcs" || name == "chapters.2da")
                m_files[name] = Read(file.path());
        }
    }

    const std::map<std::string, std::string>& All() const { return m_files; }

    static uint32_t Le(const std::string& d, size_t at, int bytes)
    {
        uint32_t value = 0;
        for (int i = 0; i < bytes; i++)
            value |= uint32_t(static_cast<unsigned char>(d.at(at + i))) << (8 * i);
        return value;
    }

private:
    static const char* Extension(uint32_t type)
    {
        return type == 0x3F3 ? ".dlg" : type == 0x3EF ? ".bcs"
            : type == 0x3F4                           ? ".2da"
                                                      : nullptr;
    }
    static std::string Lower(std::string s)
    {
        for (char& c : s)
            c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        return s;
    }
    static fs::path Child(const fs::path& dir, const std::string& name)
    {
        std::error_code ec;
        for (const auto& entry : fs::directory_iterator(dir, ec)) {
            if (Lower(entry.path().filename().string()) == Lower(name))
                return entry.path();
        }
        return dir / name;
    }
    static std::string Read(const fs::path& path)
    {
        std::ifstream file(path, std::ios::binary);
        return std::string(std::istreambuf_iterator<char>(file), {});
    }

    std::map<std::string, std::string> m_files;
};

// The text numbers with the first file that writes each.
std::map<int, std::string> WrittenEntries(const GameFiles& files)
{
    std::map<int, std::string> written;
    for (const auto& file : files.All()) {
        const std::string& name = file.first;
        const std::string& data = file.second;
        if (name.find(".dlg") != std::string::npos && data.size() >= 48) {
            // The transitions with the journal's flag.
            const uint32_t count = GameFiles::Le(data, 16, 4), at = GameFiles::Le(data, 20, 4);
            for (uint32_t i = 0; i < count; i++) {
                if ((GameFiles::Le(data, at + size_t(32) * i, 4) & 0x10) != 0)
                    written.emplace(static_cast<int>(GameFiles::Le(data, at + size_t(32) * i + 8, 4)), name);
            }
        } else if (name.find(".bcs") != std::string::npos) {
            // Action 173, AddJournalEntry: its objects' lines, then one of
            // the numbers, which ends the action.
            std::istringstream lines(data);
            std::string line;
            bool journalAction = false;
            while (std::getline(lines, line)) {
                if (line.compare(0, 5, "173OB") == 0) {
                    journalAction = true;
                } else if (line.size() >= 2 && line.compare(line.size() - 2, 2, "AC") == 0) {
                    if (journalAction && line != "AC")
                        written.emplace(std::atoi(line.c_str()), name);
                    journalAction = false;
                }
            }
        }
    }
    return written;
}

}

TEST_CASE("quest log: the entries of a quest stand together", "[journal]")
{
    // The warehouse opens, the docks open, the warehouse goes on, a note of
    // the player's own, a tale that is no quest.
    const std::vector<int> entries = { 27682, 739, 27686, 0x1000001, 792 };
    const journal::Log log = journal::Sort(entries, 0, Nothing);
    REQUIRE(log.open.size() == 2);
    CHECK(log.finished.empty());
    CHECK(std::string(journal::kQuestRows[log.open[0].row].id) == "warehouse"); // the newest first
    CHECK(log.open[0].entries == std::vector<int>({ 0, 2 }));
    CHECK(log.open[1].entries == std::vector<int>({ 1 }));
    CHECK(log.other == std::vector<int>({ 3, 4 }));
}

TEST_CASE("quest log: how a quest ends", "[journal]")
{
    // By an entry.
    CHECK(Find(journal::Sort({ 27682, 27685 }, 0, Nothing).finished, "warehouse")->state == journal::State::Finished);
    // By a variable of the game.
    const auto sold = [](const char* name) { return std::string(name) == "ELYTHARRA_TEAR" ? 1 : 0; };
    CHECK(Find(journal::Sort({ 7238 }, 1, Nothing).open, "strange-bottle") != nullptr);
    CHECK(Find(journal::Sort({ 7238 }, 1, sold).finished, "strange-bottle")->state == journal::State::Finished);
    // With its chapter.
    CHECK(Find(journal::Sort({ 7238 }, 2, Nothing).finished, "strange-bottle")->state == journal::State::ChapterOver);
    CHECK(Find(journal::Sort({ 7238 }, 2, sold).finished, "strange-bottle")->state == journal::State::Finished);
}

TEST_CASE("quest log: one entry, several quests, and hints", "[journal]")
{
    // The report that ends one assignment gives the next.
    const journal::Log log = journal::Sort({ 802 }, 0, Nothing);
    CHECK(Find(log.finished, "mend-palisade") != nullptr);
    CHECK(Find(log.open, "arrows") != nullptr);
    // A hint alone opens nothing.
    CHECK(journal::Sort({ 27591 }, 0, Nothing).other == std::vector<int>({ 0 }));
    CHECK(Find(journal::Sort({ 27591, 1476 }, 0, Nothing).open, "wounded-soldier")->entries.size() == 2);
}

TEST_CASE("quest log: the table holds together", "[journal]")
{
    std::set<std::string> ids, titles;
    for (int i = 0; i < journal::kQuestRowCount; i++) {
        const journal::QuestRow& row = journal::kQuestRows[i];
        INFO(row.id);
        CHECK(ids.insert(row.id).second);
        CHECK(titles.insert(row.title).second);
        CHECK(std::strlen(row.title) > 3);
        CHECK((row.lastChapter == 1 || row.lastChapter == 2 || row.lastChapter == 4 || row.lastChapter == 6));
        bool opens = false;
        std::set<int> seen;
        std::istringstream words(row.entries);
        std::string word;
        while (words >> word) {
            REQUIRE(word.find_first_not_of("0123456789") == word.size() - 1);
            REQUIRE(std::strchr("ocem", word.back()) != nullptr);
            const int text = std::atoi(word.c_str());
            CHECK(seen.insert(text).second);
            CHECK_FALSE(journal::IsKnownToBeNoQuest(text));
            opens = opens || word.back() == 'o';
        }
        CHECK((opens || seen.size() == 1)); // one is told only when it's done
        std::istringstream conditions(row.done);
        while (conditions >> word) {
            CHECK(word.find(">=") != std::string::npos);
        }
    }
    CHECK(journal::KnowsTexts(47175)); // the game's
    CHECK(journal::KnowsTexts(47916)); // with IWD2EE's behind them
    CHECK_FALSE(journal::KnowsTexts(40000));
}

// Run it with IWD2_DATA at an IWD2EE install as well.
TEST_CASE("quest log: every entry the game can write is known", "[journal]")
{
    const char* env = std::getenv("IWD2_DATA");
    if (env == nullptr || *env == '\0')
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    const GameFiles files { fs::path(env) };
    std::map<int, std::string> written = WrittenEntries(files);
    CHECK(written.size() > 700);
    // The tales between the chapters, in the tables' usual disguise or plain.
    for (int text : { 14454, 14453, 14452, 19435, 14450, 14449, 14448 })
        written.emplace(text, "chapters.2da");
    for (const auto& entry : written) {
        INFO(entry.first << " of " << entry.second);
        CHECK((!journal::LinksOf(entry.first).empty() || journal::IsKnownToBeNoQuest(entry.first)));
    }
}
