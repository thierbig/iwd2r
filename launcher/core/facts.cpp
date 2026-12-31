#include "launcher/core/facts.h"

#include "launcher/core/files.h"
#include "launcher/core/ini.h"
#include "launcher/core/iwd2ee.h"
#include "launcher/core/json.h"

#include <algorithm>
#include <random>

namespace launcher {

const std::array<const char*, kClasses> kClassNames { { "barbarian", "bard", "cleric", "druid", "fighter", "monk", "paladin", "ranger", "rogue", "sorcerer", "wizard" } };

namespace {

    constexpr int kFormat = 1;
    // The server takes no more (server/facts/worker.js).
    constexpr size_t kMostText = 32768;
    constexpr size_t kMostMods = 100;
    constexpr size_t kMostParts = 500;
    constexpr int kHighestPart = 999999;
    constexpr size_t kMostSaves = 5000;

    // The save file (src/FileFormat.h: CSavedGameHeader and what it leads to).
    // All places are counted from the file's first byte.
    constexpr uint64_t kTime = 0x08;
    constexpr uint64_t kPartyAt = 0x20;
    constexpr uint64_t kPartyCount = 0x24;
    constexpr uint64_t kVariablesAt = 0x38;
    constexpr uint64_t kVariablesCount = 0x3C;
    constexpr uint64_t kPartyEntry = 0x340;
    constexpr uint64_t kVariable = 0x54;
    constexpr uint64_t kVariableName = 32;
    constexpr uint64_t kVariableValue = 0x28;
    // In a creature, its own 8 letters included.
    constexpr uint64_t kLevels = 0x8B;
    constexpr uint32_t kSecondsInHour = 300;

    class Bytes {
    public:
        explicit Bytes(const std::string& data)
            : m_data(data)
        {
        }
        bool Has(uint64_t at, uint64_t size) const { return at <= m_data.size() && size <= m_data.size() - at; }
        bool Says(uint64_t at, const std::string& text) const { return Has(at, text.size()) && m_data.compare(static_cast<size_t>(at), text.size(), text) == 0; }
        int Byte(uint64_t at) const { return Has(at, 1) ? static_cast<unsigned char>(m_data[static_cast<size_t>(at)]) : 0; }
        uint32_t Number(uint64_t at) const
        {
            uint32_t value = 0;
            for (uint64_t i = 4; i-- > 0;)
                value = value << 8 | static_cast<uint32_t>(Byte(at + i));
            return value;
        }
        std::string Name(uint64_t at, uint64_t size) const
        {
            if (!Has(at, size))
                return {};
            const std::string name = m_data.substr(static_cast<size_t>(at), static_cast<size_t>(size));
            return name.substr(0, name.find('\0'));
        }

    private:
        const std::string& m_data;
    };

    // Names and versions of mods are text by strangers. A public one is made
    // of these letters; no path and no address is.
    bool IsPlain(const std::string& text, size_t most)
    {
        return !text.empty() && text.size() <= most && std::all_of(text.begin(), text.end(), [](char c) {
            return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '.' || c == '-' || c == '_' || c == '+' || c == ' ';
        });
    }

    std::string PlainVersion(const std::string& version)
    {
        return IsPlain(version, 40) ? version : "unknown";
    }

    Json Numbers(const std::vector<int>& numbers)
    {
        Json list = Json::List();
        for (size_t i = 0; i < std::min(numbers.size(), kMostParts); ++i) {
            if (numbers[i] >= 0 && numbers[i] <= kHighestPart)
                list.Append(numbers[i]);
        }
        return list;
    }

    // The newest one's game file. What the player or a mod calls the folder
    // stays here.
    stdfs::path NewestSave(const stdfs::path& game)
    {
        stdfs::path newest;
        const std::optional<stdfs::path> saves = FindChild(game, "mpsave");
        if (!saves)
            return newest;
        stdfs::file_time_type time {};
        size_t seen = 0;
        for (const std::string& name : ListNames(*saves)) {
            // The start of a new game lies there too.
            if (EqualsNoCase(name, "default"))
                continue;
            if (++seen > kMostSaves)
                break;
            const std::optional<stdfs::path> file = FindChild(*saves / FromUtf8(name), "ICEWIND2.GAM");
            std::error_code ec;
            const stdfs::file_time_type changed = file ? stdfs::last_write_time(*file, ec) : stdfs::file_time_type();
            if (file && !ec && (newest.empty() || changed > time)) {
                newest = *file;
                time = changed;
            }
        }
        return newest;
    }

    std::optional<Json> SaveJson(const FactsSource::Game& game)
    {
        std::string data;
        const stdfs::path file = NewestSave(game.folder);
        if (file.empty() || !ReadWholeFile(file, data))
            return std::nullopt;
        const std::optional<SaveFacts> save = ReadSaveFacts(data);
        if (!save)
            return std::nullopt;
        Json json = Json::Object();
        json.Set("game", game.name);
        json.Set("chapter", save->chapter);
        json.Set("hours", save->hours);
        // The save doesn't know it: the game keeps it among its settings.
        IniFile ini;
        const std::optional<stdfs::path> settings = FindChild(game.folder, "icewind2.ini");
        const int difficulty = settings && ini.Load(*settings) ? ini.GetInt("Game Options", "Difficulty Level", 0) : 0;
        if (difficulty >= 1 && difficulty <= 5)
            json.Set("difficulty", difficulty);
        Json heroes = Json::List();
        for (const auto& levels : save->heroes) {
            Json hero = Json::Object();
            for (size_t i = 0; i < kClasses; ++i) {
                if (levels[i] > 0)
                    hero.Set(kClassNames[i], levels[i]);
            }
            heroes.Append(hero);
        }
        json.Set("heroes", heroes);
        return json;
    }

}

std::string FactsAddress()
{
    return IWD2R_FACTS_URL;
}

bool IsFactsAddress(const std::string& url)
{
    return StartsWithNoCase(url, "https://") || StartsWithNoCase(url, "http://127.0.0.1:");
}

FactsNote ReadFactsNote(const stdfs::path& file)
{
    FactsNote note;
    std::string text;
    if (!ReadWholeFile(file, text))
        return note;
    const std::optional<Json> json = Json::Parse(text);
    if (!json) {
        // An answer that can't be read any more is a no.
        note.answer = FactsAnswer::No;
        return note;
    }
    note.number = (*json)["number"].AsText();
    note.day = (*json)["day"].AsText();
    const std::string answer = (*json)["answer"].AsText();
    const bool whole = note.number.size() == 32 && note.number.find_first_not_of("0123456789abcdef") == std::string::npos;
    note.answer = answer == "yes" && whole ? FactsAnswer::Yes : FactsAnswer::No;
    if (note.answer == FactsAnswer::No)
        note.number.clear();
    return note;
}

bool WriteFactsNote(const stdfs::path& file, const FactsNote& note)
{
    Json json = Json::Object();
    json.Set("answer", note.answer == FactsAnswer::Yes ? "yes" : "no");
    if (note.answer == FactsAnswer::Yes)
        json.Set("number", note.number);
    json.Set("day", note.day);
    return WriteFileSafely(file, json.Write());
}

std::string NewFactsNumber()
{
    std::random_device random;
    std::string number;
    while (number.size() < 32)
        number += "0123456789abcdef"[random() & 15u];
    return number;
}

std::optional<SaveFacts> ReadSaveFacts(const std::string& data)
{
    const Bytes bytes(data);
    if (!bytes.Says(0, "GAMEV2.2") || !bytes.Has(0, 0xB4))
        return std::nullopt;
    SaveFacts save;
    save.hours = static_cast<int>(bytes.Number(kTime) / kSecondsInHour);

    const uint64_t party = bytes.Number(kPartyAt);
    const uint64_t members = bytes.Number(kPartyCount);
    if (members < 1 || members > 6 || !bytes.Has(party, members * kPartyEntry))
        return std::nullopt;
    for (uint64_t i = 0; i < members; ++i) {
        const uint64_t creature = bytes.Number(party + i * kPartyEntry + 4);
        if (!bytes.Says(creature, "CRE V2.2") || !bytes.Has(creature + kLevels, kClasses))
            return std::nullopt;
        std::array<int, kClasses> levels {};
        for (size_t at = 0; at < kClasses; ++at) {
            levels[at] = bytes.Byte(creature + kLevels + at);
            if (levels[at] > 100)
                return std::nullopt;
        }
        save.heroes.push_back(levels);
    }

    const uint64_t variables = bytes.Number(kVariablesAt);
    const uint64_t count = bytes.Number(kVariablesCount);
    if (count > 1000000 || !bytes.Has(variables, count * kVariable))
        return std::nullopt;
    for (uint64_t i = 0; i < count; ++i) {
        const uint64_t at = variables + i * kVariable;
        if (EqualsNoCase(bytes.Name(at, kVariableName), "CHAPTER")) {
            const uint32_t chapter = bytes.Number(at + kVariableValue);
            if (chapter > 20)
                return std::nullopt;
            save.chapter = static_cast<int>(chapter);
        }
    }
    return save;
}

std::string FactsText(const FactsSource& source)
{
    Json json = Json::Object();
    json.Set("format", kFormat);
    json.Set("number", source.number);
    json.Set("iwd2r", PlainVersion(source.version));
#ifdef _WIN32
    json.Set("system", "windows");
#elif defined(__APPLE__)
    json.Set("system", "mac");
#else
    json.Set("system", "linux");
#endif
    Json games = Json::List();
    for (const FactsSource::Game& game : source.games)
        games.Append(game.name);
    json.Set("games", games);
    for (const FactsSource::Game& game : source.games) {
        if (game.name != "enhanced")
            continue;
        std::vector<int> parts = source.enhancedParts;
        std::string log;
        const std::optional<stdfs::path> file = FindChild(game.folder, "WeiDU.log");
        if (parts.empty() && file && ReadWholeFile(*file, log))
            parts = PartsInWeiduLog(log);
        Json enhanced = Json::Object();
        enhanced.Set("version", PlainVersion(source.enhancedVersion));
        enhanced.Set("parts", Numbers(parts));
        json.Set("enhanced_edition", enhanced);
    }
    Json pack = Json::List();
    for (const auto& part : source.pack) {
        if (IsPlain(part.first, 40))
            pack.Append(Json::Object().Set("part", part.first).Set("version", part.second));
    }
    json.Set("hd_pack", pack);
    Json mods = Json::List();
    int others = source.otherMods;
    for (const FactsSource::Mod& mod : source.mods) {
        if (!IsPlain(mod.name, 64) || mods.Items().size() >= kMostMods) {
            ++others;
            continue;
        }
        Json one = Json::Object();
        one.Set("game", mod.game);
        one.Set("name", mod.name);
        one.Set("version", PlainVersion(mod.version));
        one.Set("parts", Numbers(mod.parts));
        mods.Append(one);
    }
    json.Set("mods", mods);
    json.Set("other_mods", others);
    Json saves = Json::List();
    for (const FactsSource::Game& game : source.games) {
        if (const std::optional<Json> save = SaveJson(game))
            saves.Append(*save);
    }
    json.Set("newest_saves", saves);
    return json.Write(true);
}

bool SendFacts(const std::string& text, const std::string& url, Http& web, const Job& job)
{
    if (!IsFactsAddress(url) || text.size() > kMostText || job.Stopping())
        return false;
    return web.Post(url, text, job).status == 204;
}

}
