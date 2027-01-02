#include "platform/achievements.h"

#include "platform/data_dir.h"
#include "platform/fs.h"

#include <algorithm>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <mutex>

namespace platform::achievements {

namespace {

    constexpr int kPlaces = 75;
    constexpr long kKills = 500;
    constexpr uint32_t kDays = 14;
    // The script name of every hero a player made.
    constexpr const char* kMadeHero = "charbase";

    std::mutex g_mutex;
    std::string g_file;

    std::vector<uint32_t> Names(const World& world)
    {
        std::vector<uint32_t> names;
        for (const Hero& hero : world.party) {
            uint32_t hash = 2166136261u; // FNV-1a
            for (const char c : hero.name)
                hash = (hash ^ static_cast<unsigned char>(c)) * 16777619u;
            names.push_back(hash);
        }
        std::sort(names.begin(), names.end());
        return names;
    }

    // The same game as far as can be told: a hero they share, and not before
    // the chapter began.
    bool Fits(const Watched& mark, const World& world)
    {
        const std::vector<uint32_t> names = Names(world);
        return mark.clock <= world.clock
            && std::any_of(mark.party.begin(), mark.party.end(), [&](uint32_t name) { return std::binary_search(names.begin(), names.end(), name); });
    }

    bool AnyoneDied(const World& world)
    {
        if (world.variable(std::string("_DEAD") + kMadeHero) != 0)
            return true;
        return std::any_of(world.party.begin(), world.party.end(), [&](const Hero& hero) { return !hero.script.empty() && world.variable("_DEAD" + hero.script) != 0; });
    }

}

std::vector<Id> Standing(const World& world)
{
    std::vector<Id> ids;
    const auto when = [&](Id id, bool is) {
        if (is)
            ids.push_back(id);
    };
    const auto at = [&](const char* name) { return world.variable(name); };
    const long chapter = at("CHAPTER");
    for (int i = 0; i < 6; ++i)
        when(static_cast<Id>(static_cast<int>(Id::Prologue) + i), chapter > i);
    when(Id::Travelled, world.visited >= kPlaces);
    when(Id::Ghost, at("Veira_Happy") >= 1);
    when(Id::Goblins, at("30gobVun_leave") >= 1);
    when(Id::FellWood, at("50HGhost") >= 2);
    when(Id::EightChambers, at("52Morohem_Master") >= 9);
    when(Id::Slaves, at("SH_Free_All_Slaves") >= 1);
    bool rank = false;
    for (int i = 5; i <= 10; ++i)
        rank |= at(("BattleSquareWinRank" + std::to_string(i)).c_str()) != 0;
    when(Id::BattleSquares, rank);
    when(Id::Thorasskus, at("Thorasskus_dead") >= 1);
    when(Id::Xvim, at("SH_Iyachtu_Dead") >= 1);
    when(Id::FiveHundred, std::any_of(world.party.begin(), world.party.end(), [](const Hero& hero) { return hero.kills >= kKills; }));
    when(Id::Drinking, at("Guthewulfe_Game") >= 2);
    return ids;
}

std::vector<Id> AtChapter(const World& world, int chapter, const Record& record)
{
    std::vector<Id> ids;
    if (chapter < 1 || world.party.empty())
        return ids;
    const Hero& first = world.party.front();
    if (world.heartOfFury)
        ids.push_back(Id::HeartOfFury);
    if (world.party.size() <= 2)
        ids.push_back(Id::SmallCompany);
    if (world.party.size() == 6 && first.onlyClass != 0
        && std::all_of(world.party.begin(), world.party.end(), [&](const Hero& hero) { return hero.onlyClass == first.onlyClass; }))
        ids.push_back(Id::SixOfAKind);
    if (chapter == 2 && WasWatched(record, world, 1)) {
        if (!AnyoneDied(world))
            ids.push_back(Id::AllPresent);
        if (world.clock <= kDays * kTicksADay)
            ids.push_back(Id::FourteenDays);
    }
    if (std::any_of(world.party.begin(), world.party.end(), [](const Hero& hero) { return hero.deadCat; }))
        ids.push_back(Id::DeadCat);
    return ids;
}

Watched Mark(const World& world, int chapter) { return { chapter, world.clock, Names(world) }; }

void AddMark(Record& record, const Watched& mark)
{
    std::vector<Watched>& all = record.watched;
    all.erase(std::remove_if(all.begin(), all.end(), [&](const Watched& one) { return one.chapter == mark.chapter && one.party == mark.party; }), all.end());
    all.push_back(mark);
}

bool WasWatched(const Record& record, const World& world, int chapter)
{
    return std::any_of(record.watched.begin(), record.watched.end(), [&](const Watched& one) { return one.chapter == chapter && Fits(one, world); });
}

bool Forget(Record& record, const World& world)
{
    std::vector<Watched>& all = record.watched;
    const auto end = std::remove_if(all.begin(), all.end(), [&](const Watched& one) { return Fits(one, world); });
    const bool any = end != all.end();
    all.erase(end, all.end());
    return any;
}

std::string File()
{
    const std::lock_guard<std::mutex> lock(g_mutex);
    if (g_file.empty()) {
        const char* named = std::getenv("IWD2R_ACHIEVEMENTS");
        g_file = named != nullptr && *named != '\0' ? named : (std::filesystem::path(fs::DataRoot()) / "achievements.txt").string();
    }
    return g_file;
}

void SetFile(const std::string& path)
{
    const std::lock_guard<std::mutex> lock(g_mutex);
    g_file = path;
}

Record Load()
{
    std::ifstream file(std::filesystem::path(File()), std::ios::binary);
    std::string text;
    // Ours is a page at most; something else of this name is not read through.
    char part[4096];
    while (text.size() < 65536 && file.read(part, sizeof(part)).gcount() > 0)
        text.append(part, static_cast<size_t>(file.gcount()));
    return Read(text);
}

bool Save(const Record& record)
{
    const std::filesystem::path path(File());
    std::filesystem::path fresh = path;
    fresh += ".new";
    {
        std::ofstream file(fresh, std::ios::binary | std::ios::trunc);
        file << Write(record);
        file.close();
        if (!file)
            return false;
    }
    std::error_code ec;
    std::filesystem::rename(fresh, path, ec);
    return !ec;
}

Note NoteFor(const std::vector<Id>& ids)
{
    Note note;
    if (ids.size() == 1) {
        note.over = "Achievement earned";
        note.title = Of(ids.front()).name;
        note.lines = { Of(ids.front()).how };
        return note;
    }
    note.title = std::to_string(ids.size()) + " achievements earned";
    constexpr size_t kMost = 4;
    for (size_t i = 0; i < ids.size() && i < kMost; ++i)
        note.lines.push_back(Of(ids[i]).name);
    if (ids.size() > kMost)
        note.lines.push_back("and " + std::to_string(ids.size() - kMost) + " more");
    return note;
}

}
