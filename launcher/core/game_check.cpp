#include "launcher/core/game_check.h"

#include "launcher/core/copy.h"
#include "launcher/core/sha256.h"

#include <algorithm>
#include <cstring>
#include <map>

namespace launcher {

namespace {

    // The 2.01 release's files (GOG, English), by SHA-256.
    const char kVanillaKey[] = "4e157c811ffe059f65a2d1135a5c85b550796b3e98c6b848c49107c87d5ed531";
    const char kVanillaExe[] = "ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e";
    // How many lines its dialog.tlk has, the same in every language.
    const uint32_t kVanillaLines = 47175;
    // GOG's Override has 187 files; a mod copied in by hand adds many.
    const size_t kManyOverrideFiles = 250;

    uint32_t Read32(const std::string& data, size_t at)
    {
        uint32_t value = 0;
        for (size_t i = 0; i < 4; ++i)
            value |= static_cast<uint32_t>(static_cast<unsigned char>(data[at + i])) << (8 * i);
        return value;
    }

    uint32_t Read16(const std::string& data, size_t at)
    {
        return static_cast<uint32_t>(static_cast<unsigned char>(data[at])) | static_cast<uint32_t>(static_cast<unsigned char>(data[at + 1])) << 8;
    }

    // Looks names up in one game folder without regard to case, each folder
    // listed once.
    class Folder {
    public:
        explicit Folder(stdfs::path root)
            : m_root(std::move(root))
        {
        }

        // The real path of a relative one, or nothing.
        std::optional<stdfs::path> Find(const std::string& relative)
        {
            stdfs::path path = m_root;
            size_t pos = 0;
            while (pos <= relative.size()) {
                size_t slash = relative.find('/', pos);
                if (slash == std::string::npos)
                    slash = relative.size();
                const std::string part = relative.substr(pos, slash - pos);
                pos = slash + 1;
                if (part.empty())
                    continue;
                const Names& names = NamesOf(path);
                const auto it = names.find(LowerAscii(part));
                if (it == names.end())
                    return std::nullopt;
                path /= FromUtf8(it->second);
            }
            return path;
        }

    private:
        using Names = std::map<std::string, std::string>; // lower case, real

        const Names& NamesOf(const stdfs::path& folder)
        {
            const std::string key = ToUtf8(folder);
            const auto it = m_names.find(key);
            if (it != m_names.end())
                return it->second;
            Names& names = m_names[key];
            for (const std::string& name : ListNames(folder))
                names.emplace(LowerAscii(name), name);
            return names;
        }

        stdfs::path m_root;
        std::map<std::string, Names> m_names;
    };

    std::string List(const std::vector<std::string>& names, size_t most)
    {
        std::string text;
        for (size_t i = 0; i < names.size() && i < most; ++i)
            text += (i == 0 ? "" : ", ") + names[i];
        if (names.size() > most)
            text += " and " + std::to_string(names.size() - most) + " more";
        return text;
    }

    // What the folder's own files say it is when it has a CHITIN.KEY but none
    // of Icewind Dale II's files.
    std::string OtherGameName(const stdfs::path& folder)
    {
        const std::pair<const char*, const char*> games[] = {
            { "idmain.exe", "Icewind Dale" },
            { "icewind.ini", "Icewind Dale" },
            { "bgmain.exe", "Baldur's Gate II" },
            { "bgmain2.exe", "Baldur's Gate" },
            { "torment.exe", "Planescape: Torment" },
            { "torment.ini", "Planescape: Torment" },
            { "engine.lua", "one of Beamdog's Enhanced Editions" },
            { "baldur.ini", "Baldur's Gate" },
        };
        for (const auto& game : games) {
            if (FindChild(folder, game.first))
                return game.second;
        }
        return "another game";
    }

    bool HasKey(const stdfs::path& folder)
    {
        const std::optional<stdfs::path> key = FindChild(folder, "CHITIN.KEY");
        return key && IsFile(*key);
    }

    // The game folder meant by the path the player gave. With several games
    // in that folder, below lists them and nothing is returned.
    std::optional<stdfs::path> Locate(const stdfs::path& given, std::vector<stdfs::path>& below)
    {
        const stdfs::path start = IsFile(given) ? given.parent_path() : given;
        if (HasKey(start))
            return start;
        // One level down: "GOG Games", or a folder around the game.
        for (const std::string& name : ListNames(start)) {
            const stdfs::path child = start / FromUtf8(name);
            if (IsFolder(child) && LooksLikeGame(child))
                below.push_back(child);
        }
        if (below.size() == 1)
            return below.front();
        if (!below.empty())
            return std::nullopt;
        // Up: Data, CD2/Data, Override...
        stdfs::path up = start;
        for (int i = 0; i < 2 && up.has_relative_path(); ++i) {
            up = up.parent_path();
            if (LooksLikeGame(up))
                return up;
        }
        return std::nullopt;
    }

    // Whether the blocks of a compressed archive (BIFC: 12 bytes, then each
    // block's two sizes and its data) fill the file and give size bytes.
    bool BlocksFit(std::FILE* file, uint64_t fileSize, uint32_t size)
    {
        // Only the sizes are wanted; the default buffer would read more.
        char buffer[512];
        std::setvbuf(file, buffer, _IOFBF, sizeof(buffer));
        uint64_t at = 12;
        uint64_t given = 0;
        while (given < size) {
            std::string sizes(8, '\0');
            if (at + 8 > fileSize || std::fseek(file, static_cast<long>(at), SEEK_SET) != 0 || std::fread(sizes.data(), 1, 8, file) != 8)
                return false;
            const uint32_t plain = Read32(sizes, 0);
            if (plain == 0)
                return false;
            given += plain;
            at += 8 + uint64_t { Read32(sizes, 4) };
        }
        return given == size && at <= fileSize;
    }

    // GOG 2.01 French ships the English CHITIN.KEY. Two localized BIFFs
    // are shorter than it says. Accept only the known replacements, even
    // after WeiDU has rewritten the language ID in dialog.tlk.
    bool FrenchArchive(const stdfs::path& path, const KeyArchive& archive, uint64_t fileSize, bool thorough)
    {
        const char* expected = nullptr;
        if (archive.size == 26991200 && fileSize == 26991004 && EqualsNoCase(archive.name, "data/GUImos.bif"))
            expected = "9e0686afee307f6798c31c1e5601831c1ced56ee37e64910af52684a7907ccb6";
        else if (archive.size == 102721547 && fileSize == 91648108 && EqualsNoCase(archive.name, "data/SNDvo.bif"))
            expected = "52867e85d63d90ed0bd06f4ab0e97eaf395e3600e04d292c307a2c1327491623";
        if (!expected)
            return false;
        std::string hash;
        return !thorough || (HashFile(path, hash) && hash == expected);
    }

    // Whether the archive is whole. size is what CHITIN.KEY says, which is the
    // unpacked size of a compressed one; a mod that rebuilds CHITIN.KEY may
    // leave old sizes in it, so then only a plain archive that is too short
    // counts as broken.
    bool ArchiveIsWhole(const stdfs::path& path, const KeyArchive& archive, bool exact, bool thorough)
    {
        const uint32_t size = archive.size;
        std::error_code ec;
        const uint64_t fileSize = stdfs::file_size(path, ec);
        std::string head(12, '\0');
        const FilePtr file = OpenFile(path, "rb");
        if (ec || !file || std::fread(head.data(), 1, head.size(), file.get()) != head.size())
            return false;
        if (head.compare(0, 4, "BIFC") == 0) {
            const uint32_t plain = Read32(head, 8);
            return (!exact || plain == size) && (!thorough || BlocksFit(file.get(), fileSize, plain));
        }
        return head.compare(0, 4, "BIFF") == 0
            && ((exact ? fileSize == size : fileSize >= size) || FrenchArchive(path, archive, fileSize, thorough));
    }

    // Whether a plain archive has all its own table lists: another language's
    // is whole, though CHITIN.KEY gives the English one's size.
    bool WholeOnItsOwn(const stdfs::path& path)
    {
        constexpr uint32_t kMost = 65536; // entries; the game's have far fewer
        std::error_code ec;
        const uint64_t fileSize = stdfs::file_size(path, ec);
        std::string head(20, '\0');
        const FilePtr file = OpenFile(path, "rb");
        if (ec || !file || std::fread(head.data(), 1, head.size(), file.get()) != head.size() || head.compare(0, 8, "BIFFV1  ") != 0)
            return false;
        const uint32_t files = Read32(head, 8);
        const uint32_t at = Read32(head, 16);
        if (files == 0 || files > kMost || at > fileSize || std::fseek(file.get(), static_cast<long>(at), SEEK_SET) != 0)
            return false;
        std::string table(size_t { files } * 16, '\0');
        if (std::fread(table.data(), 1, table.size(), file.get()) != table.size())
            return false;
        for (size_t i = 0; i < table.size(); i += 16) {
            if (uint64_t { Read32(table, i + 4) } + Read32(table, i + 8) > fileSize)
                return false;
        }
        return true;
    }

    void CheckArchives(Folder& game, const std::vector<KeyArchive>& archives, bool vanillaKey, bool thorough, const Job* job, GameReport& report)
    {
        std::vector<std::string> missing;
        std::vector<std::string> wrong;
        bool whole = true;
        for (const KeyArchive& archive : archives) {
            if (job != nullptr && job->Stopping())
                return;
            std::optional<stdfs::path> path = game.Find(archive.name);
            for (int cd = 1; !path && cd <= 5; ++cd)
                path = game.Find("CD" + std::to_string(cd) + "/" + archive.name);
            if (!path)
                missing.push_back(archive.name);
            else if (!ArchiveIsWhole(*path, archive, vanillaKey, thorough)) {
                wrong.push_back(archive.name);
                whole = whole && WholeOnItsOwn(*path);
            }
        }
        if (!missing.empty())
            report.problems.push_back("Missing: " + List(missing, 4) + ".");
        report.otherLanguage = missing.empty() && !wrong.empty() && whole;
        if (report.otherLanguage)
            report.problems.push_back("Not the English version's: " + List(wrong, 4) + ".");
        else if (!wrong.empty())
            report.problems.push_back("Damaged (wrong size or content): " + List(wrong, 4) + ".");
    }

    void CheckText(Folder& game, GameReport& report)
    {
        const std::optional<stdfs::path> path = game.Find("dialog.tlk");
        if (!path) {
            report.problems.push_back("Missing: dialog.tlk (all of the game's text).");
            return;
        }
        std::string head;
        std::error_code ec;
        const uint64_t size = stdfs::file_size(*path, ec);
        if (ec || !ReadWholeFile(*path, head, 18) || head.size() < 18 || head.compare(0, 8, "TLK V1  ") != 0
            || size < Read32(head, 14) || (size - 18) / 26 < Read32(head, 10)) {
            report.problems.push_back("Damaged: dialog.tlk (all of the game's text).");
            return;
        }
        report.tlkLanguage = Read16(head, 8);
        const uint32_t lines = Read32(head, 10);
        if (lines > kVanillaLines)
            report.mods.push_back("dialog.tlk has " + std::to_string(lines - kVanillaLines) + " lines more than the original.");
    }

    void CheckExe(Folder& game, GameReport& report)
    {
        const std::optional<stdfs::path> path = game.Find("iwd2.exe");
        std::string exe;
        if (!path || !ReadWholeFile(*path, exe)) {
            report.notes.push_back("iwd2.exe isn't there, so the version can't be read. iwd2r doesn't need the file itself.");
            return;
        }
        report.version = ExeVersion(exe);
        if (report.version.empty())
            report.notes.push_back("iwd2.exe doesn't say which version it is.");
        else if (report.version != "2.01")
            report.problems.push_back("This is version " + report.version + ". iwd2r needs 2.01: install the official patch first.");
        if (Sha256Of(exe) != kVanillaExe)
            report.notes.push_back("iwd2.exe isn't the original one. iwd2r doesn't use it.");
    }

    void CheckMods(Folder& game, bool vanillaKey, GameReport& report)
    {
        if (const std::optional<stdfs::path> path = game.Find("WeiDU.log")) {
            std::string log;
            ReadWholeFile(*path, log);
            for (const std::string& mod : ModsInWeiduLog(log)) {
                // GOG's game comes with it. It changes nothing but how the
                // original program shows its picture.
                if (StartsWithNoCase(mod, "ddrawfix"))
                    continue;
                report.mods.push_back("WeiDU installed " + mod + ".");
                if (StartsWithNoCase(mod, "IWD2EE"))
                    report.iwd2ee = true;
            }
        }
        if (game.Find("override/M__IEex.lua") || game.Find("IEex.dll") || game.Find("IWD2EE.exe")) {
            report.iwd2ee = true;
            report.mods.push_back("The Enhanced Edition's own files are there (IEex).");
        }
        if (!vanillaKey)
            report.mods.push_back("CHITIN.KEY isn't the original one.");
        const std::optional<stdfs::path> override = game.Find("override");
        if (override && report.mods.empty()) {
            const size_t count = ListNames(*override).size();
            if (count > kManyOverrideFiles)
                report.mods.push_back("Override holds " + std::to_string(count) + " files; the original has fewer than 200.");
        }
        report.modded = !report.mods.empty();
    }

}

bool ParseKey(const std::string& data, std::vector<KeyArchive>& archives)
{
    archives.clear();
    if (data.size() < 24 || data.compare(0, 8, "KEY V1  ") != 0)
        return false;
    const uint32_t count = Read32(data, 8);
    const uint32_t resources = Read32(data, 12);
    const uint64_t table = Read32(data, 16);
    const uint64_t resourceTable = Read32(data, 20);
    if (count == 0 || table + uint64_t { count } * 12 > data.size() || resourceTable + uint64_t { resources } * 14 > data.size())
        return false;
    for (uint32_t i = 0; i < count; ++i) {
        const size_t entry = static_cast<size_t>(table) + size_t { i } * 12;
        const size_t name = Read32(data, entry + 4);
        const size_t length = Read16(data, entry + 8);
        if (length == 0 || uint64_t { name } + length > data.size())
            return false;
        KeyArchive archive;
        archive.size = Read32(data, entry);
        archive.name = std::string(data, name, length).c_str(); // up to its NUL
        std::replace(archive.name.begin(), archive.name.end(), '\\', '/');
        std::replace(archive.name.begin(), archive.name.end(), ':', '/');
        archives.push_back(std::move(archive));
    }
    return true;
}

std::vector<std::string> ModsInWeiduLog(const std::string& log)
{
    std::vector<std::pair<std::string, int>> mods;
    size_t pos = 0;
    while (pos < log.size()) {
        size_t end = log.find('\n', pos);
        if (end == std::string::npos)
            end = log.size();
        const std::string line = Trim(log.substr(pos, end - pos));
        pos = end + 1;
        // ~IWD2EE/IWD2EE.TP2~ #0 #1000 // IWD2EE Core
        if (line.empty() || line[0] != '~')
            continue;
        std::string name = line.substr(1, line.find('~', 1) - 1);
        const size_t slash = name.find_last_of("/\\");
        if (slash != std::string::npos)
            name = name.substr(slash + 1);
        if (EndsWithNoCase(name, ".tp2"))
            name.resize(name.size() - 4);
        if (StartsWithNoCase(name, "setup-"))
            name = name.substr(6);
        const auto it = std::find_if(mods.begin(), mods.end(), [&](const auto& mod) { return EqualsNoCase(mod.first, name); });
        if (it == mods.end())
            mods.emplace_back(name, 1);
        else
            ++it->second;
    }
    std::vector<std::string> texts;
    for (const auto& mod : mods)
        texts.push_back(mod.first + " (" + std::to_string(mod.second) + (mod.second == 1 ? " part)" : " parts)"));
    return texts;
}

std::string ExeVersion(const std::string& exe)
{
    // The version block's text is UTF-16: the name, a NUL, padding, the value.
    std::string wanted;
    for (const char* c = "ProductVersion"; *c != '\0'; ++c) {
        wanted += *c;
        wanted += '\0';
    }
    size_t at = exe.find(wanted);
    if (at == std::string::npos)
        return {};
    at += wanted.size();
    while (at + 1 < exe.size() && exe[at] == '\0' && exe[at + 1] == '\0')
        at += 2;
    std::vector<std::string> numbers(1);
    for (; at + 1 < exe.size() && exe[at + 1] == '\0' && exe[at] != '\0'; at += 2) {
        if (exe[at] >= '0' && exe[at] <= '9')
            numbers.back() += exe[at];
        else if (exe[at] == ',' || exe[at] == '.')
            numbers.emplace_back();
        else if (exe[at] != ' ')
            break;
    }
    if (numbers.size() < 3 || numbers[0].empty())
        return {};
    return numbers[0] + "." + numbers[1] + numbers[2];
}

bool LooksLikeGame(const stdfs::path& folder)
{
    bool key = false;
    bool own = false;
    for (const std::string& name : ListNames(folder)) {
        const std::string lower = LowerAscii(name);
        key = key || lower == "chitin.key";
        own = own || lower == "iwd2.exe" || lower == "icewind2.ini";
    }
    return key && own;
}

GameReport CheckGame(const stdfs::path& folder, bool thorough, const Job* job)
{
    GameReport report;
    report.folder = ToUtf8(folder);
    std::error_code ec;
    if (folder.empty() || !stdfs::exists(folder, ec)) {
        report.summary = "There is no such folder.";
        return report;
    }
    std::vector<stdfs::path> several;
    const std::optional<stdfs::path> located = Locate(folder, several);
    if (!located && !several.empty()) {
        std::vector<std::string> names;
        for (const stdfs::path& path : several)
            names.push_back(ToUtf8(path.filename()));
        report.summary = "There are several games in this folder. Pick one of them: " + List(names, 6) + ".";
        return report;
    }
    if (!located) {
        report.summary = "This isn't Icewind Dale II's folder. It's the one with CHITIN.KEY and iwd2.exe in it.";
        return report;
    }
    report.folder = ToUtf8(*located);

    std::string key;
    std::vector<KeyArchive> archives;
    const bool readable = ReadWholeFile(*FindChild(*located, "CHITIN.KEY"), key);
    const bool vanillaKey = readable && Sha256Of(key) == kVanillaKey;
    if (!vanillaKey && !LooksLikeGame(*located)) {
        report.code = Code::OtherGame;
        report.summary = "This is " + OtherGameName(*located) + ", not Icewind Dale II.";
        return report;
    }

    Folder game(*located);
    if (!readable || !ParseKey(key, archives))
        report.problems.push_back("Damaged: CHITIN.KEY (the list of the game's files).");
    CheckArchives(game, archives, vanillaKey, thorough, job, report);
    if (job != nullptr && job->Stopping()) {
        report.code = Code::Stopped;
        report.summary = "Stopped.";
        report.problems.clear();
        return report;
    }
    CheckText(game, report);
    for (const char* part : { "Music", "Sounds", "Override" }) {
        if (!game.Find(part))
            report.problems.push_back(std::string("Missing: the folder ") + part + ".");
    }
    const bool complete = report.problems.empty();
    const bool otherLanguage = report.otherLanguage && report.problems.size() == 1;
    CheckExe(game, report);
    CheckMods(game, vanillaKey, report);

    if (otherLanguage) {
        report.code = Code::OtherLanguage;
        report.summary = "This looks like Icewind Dale II in another language. iwd2r needs the English version for now. In GOG Galaxy, open the game's Manage installation, Configure, and choose English; or download GOG's English installer.";
    } else if (!complete) {
        report.code = Code::Incomplete;
        report.summary = "This Icewind Dale II isn't complete. Install it again, or repair it in GOG Galaxy.";
    } else if (!report.problems.empty()) {
        report.code = Code::WrongVersion;
        report.summary = "This Icewind Dale II is version " + report.version + "; iwd2r needs 2.01.";
    } else if (report.iwd2ee) {
        report.code = Code::HasIwd2ee;
        report.summary = "The Enhanced Edition is installed in this game. It can be copied and played as it is.";
    } else if (report.modded) {
        report.code = Code::Ok;
        report.summary = "Icewind Dale II, complete, with mods in it. iwd2r would copy it with its mods.";
    } else {
        report.code = Code::Ok;
        report.summary = "Icewind Dale II" + (report.version.empty() ? std::string() : " " + report.version) + ", complete and clean.";
    }
    return report;
}

}
