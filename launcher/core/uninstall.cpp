// Takes iwd2r off the PC again. Only what the launcher made goes, each by its
// own name: the player may have chosen a folder with other things in it.
#include "launcher/core/launcher.h"

#include <algorithm>
#include <functional>

namespace launcher {

namespace {

    const char* const kGameNames[] = { "vanilla", "iwd2ee", "iwd2ee.new", "iwd2ee.old", "vanilla-mods", "vanilla-mods.new", "vanilla-mods.old", "iwd2ee-mods", "iwd2ee-mods.new", "iwd2ee-mods.old" };
    // What a player makes in a copy of the game.
    const char* const kPlayers[] = { "mpsave", "save", "characters", "portraits" };

    bool Exists(const stdfs::path& path)
    {
        std::error_code ec;
        return stdfs::symlink_status(path, ec).type() != stdfs::file_type::not_found && !ec;
    }

    // Also files that are read-only, as on the game's discs. A link goes, not
    // what it leads to.
    bool Remove(const stdfs::path& path)
    {
        std::error_code ec;
        if (!Exists(path))
            return true;
        stdfs::remove_all(path, ec);
        if (!Exists(path))
            return true;
        const auto free = [](const stdfs::path& one) {
            std::error_code no;
            if (stdfs::symlink_status(one, no).type() != stdfs::file_type::symlink)
                stdfs::permissions(one, stdfs::perms::owner_all, stdfs::perm_options::add, no);
        };
        free(path);
        for (stdfs::recursive_directory_iterator it(path, ec), end; !ec && it != end; it.increment(ec))
            free(it->path());
        stdfs::remove_all(path, ec);
        return !Exists(path);
    }

    bool IsEmpty(const stdfs::path& folder)
    {
        std::error_code ec;
        return stdfs::is_empty(folder, ec) && !ec;
    }

    // A name that is free, so that nothing kept earlier is written over.
    stdfs::path FreeName(const stdfs::path& folder)
    {
        stdfs::path name = folder;
        for (int i = 2; Exists(name); ++i) {
            name = folder;
            name += " " + std::to_string(i);
        }
        return name;
    }

}

Result Launcher::KeepSaves(Game game, stdfs::path& kept) const
{
    const stdfs::path folder = m_root / "Saved games";
    stdfs::path to;
    for (const char* name : kPlayers) {
        const std::optional<stdfs::path> mine = FindChild(GameFolder(game), name);
        if (!mine || !IsFolder(*mine) || IsEmpty(*mine))
            continue;
        std::error_code ec;
        if (to.empty()) {
            to = FreeName(folder / (std::string(IsIwd2ee(game) ? "Enhanced Edition" : "Icewind Dale II") + (HasMods(game) ? " with mods" : "")));
            stdfs::create_directories(to, ec);
        }
        if (ec || !RenameFolder(*mine, to / mine->filename(), ec))
            return { Code::WriteFailed, "Can't move " + ToUtf8(*mine) + " (" + ec.message() + "), so nothing was removed. Close what uses it and try again." };
        kept = folder;
    }
    return {};
}

Result Launcher::RemoveModded(Game game, Job& job, stdfs::path& saves)
{
    const Game modded = WithMods(game);
    saves.clear();
    FileLock lock;
    if (const Result result = TakeGameLock(lock, modded); !result.Good())
        return result;
    job.Begin("Removing the game with mods", 0);
    if (const Result result = KeepSaves(modded, saves); !result.Good())
        return result;
    const std::string name = ToUtf8(GameFolder(modded).filename());
    // First it is no game any more, then its files go.
    m_modded[modded == Game::Iwd2eeMods ? 1 : 0] = Copy();
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    for (const std::string& one : { name, name + ".files", name + ".new", name + ".new.files", name + ".old" }) {
        if (!Remove(m_root / "games" / one))
            return { Code::WriteFailed, "Can't remove " + ToUtf8(m_root / "games" / one) + ". Close what uses it and try again." };
    }
    return {};
}

Result Launcher::Uninstall(bool keepSaves, Job& job, UninstallReport& report)
{
    report = UninstallReport();
    GameLocks locks;
    if (const Result result = TakeGameLocks(locks); !result.Good())
        return result;
    job.Begin("Removing iwd2r", 0);
    if (keepSaves) {
        for (const Game game : kGames) {
            if (const Result result = KeepSaves(game, report.saves); !result.Good())
                return result;
        }
    }

    std::vector<stdfs::path> gone;
    const auto matching = [&](const char* folder, const std::function<bool(const std::string&)>& ours) {
        for (const std::string& name : ListNames(m_root / folder)) {
            if (ours(name))
                gone.push_back(m_root / folder / FromUtf8(name));
        }
    };
    for (const char* game : kGameNames) {
        gone.push_back(m_root / "games" / game);
        gone.push_back(m_root / "games" / (std::string(game) + ".files"));
        gone.push_back(m_root / "games" / (std::string(game) + ".files.new"));
    }
    matching("packs", [](const std::string& name) {
        static const char* const ours[] = { "hd", "creatures", "changing", "new", "gone", "number.txt", "number.txt.new" };
        return EndsWithNoCase(name, ".json") || EndsWithNoCase(name, ".json.new") || std::any_of(std::begin(ours), std::end(ours), [&](const char* one) { return name == one; });
    });
    matching("downloads", [&](const std::string& name) { return name == "gog" || name == "gog.new" || name == "weidu" || name == "parts" || name == "tools" || name == "mods" || StartsWithNoCase(name, "iwd2r-") || StartsWithNoCase(name, m_sources.mod.file) || StartsWithNoCase(name, m_sources.weidu.file); });
    matching("logs", [](const std::string& name) { return StartsWithNoCase(name, "game-") || StartsWithNoCase(name, "iwd2ee-") || StartsWithNoCase(name, "mods-") || name == "unpack.txt"; });
    // Only folders that are a mod's, or were to be one's.
    matching("mods", [&](const std::string& name) {
        const stdfs::path folder = m_root / "mods" / FromUtf8(name);
        return IsFile(folder / "mod.json") || (EndsWithNoCase(name, ".new") && (IsFolder(folder / "files") || IsEmpty(folder)));
    });
    matching("reports", [](const std::string& name) { return StartsWithNoCase(name, "iwd2r-report-"); });
    // Windows doesn't remove a program that runs, and after an update this
    // launcher is one of them.
    const stdfs::path own = OwnProgram();
    matching("versions", [&](const std::string& name) {
        const bool ours = Version::Parse(name.substr(0, name.find_last_not_of("newold.") + 1)).has_value();
        if (ours && !own.empty() && IsInside(own, m_root / "versions" / FromUtf8(name))) {
            report.left = m_root / "versions";
            return false;
        }
        return ours;
    });
    for (const stdfs::path& path : gone) {
        job.At(ToUtf8(path));
        // state.json stays until the end: with it, trying again is possible.
        if (!Remove(path))
            return { Code::WriteFailed, "Can't remove " + ToUtf8(path) + ". Close what uses it and try again." };
    }

    for (FileLock& lock : locks)
        lock.Release();
    for (const char* game : kGameNames)
        Remove(m_root / "games" / (std::string(game) + ".lock"));
    for (const char* name : { "settings.json", "settings.json.new", "mods.json", "mods.json.new", "facts.json", "facts.json.new", "launcher-try.json", "launcher-try.json.new", "state.json.new", "state.json" }) {
        if (!Remove(m_root / name))
            return { Code::WriteFailed, "Can't remove " + ToUtf8(m_root / name) + "." };
    }
    // They belong to the saves: who keeps those may come back.
    Remove(m_root / (std::string(kAchievements) + ".new"));
    if (!keepSaves)
        Remove(m_root / kAchievements);
    m_lock.Release();
    Remove(m_root / "launcher.lock");
    // Only empty folders: stdfs::remove refuses the others.
    std::error_code ec;
    for (const char* name : { "games", "mods", "packs", "downloads", "logs", "reports", "versions" })
        stdfs::remove(m_root / name, ec);
    stdfs::remove(m_root, ec);
    // The note that says which folder the player chose.
    std::string text;
    const stdfs::path note = DefaultRoot() / "location.json";
    if (ReadWholeFile(note, text)) {
        const std::optional<Json> json = Json::Parse(text);
        if (json && FromUtf8((*json)["folder"].AsText()) == m_root) {
            Remove(note);
            stdfs::remove(DefaultRoot(), ec);
        }
    }
    return {};
}

}
