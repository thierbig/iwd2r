#include "launcher/core/mods.h"

#include "launcher/core/copy.h"
#include "launcher/core/sha256.h"
#include "launcher/core/unzip.h"
#include "launcher/core/weidu.h"

#include <algorithm>
#include <set>

namespace launcher {

namespace {

    // Far more than any mod has.
    constexpr size_t kMostFiles = 60000;
    constexpr uint64_t kMostBytes = 4ull * 1000 * 1000 * 1000;

    // Never brought into the game's folder by a mod's archive: what the game
    // has there itself. WeiDU puts a mod's files where they belong.
    const char* const kGames[] = { "data", "cd1", "cd2", "cd3", "cd4", "cd5", "music", "sounds", "scripts", "override", "characters", "portraits", "mpsave", "save", "temp", "tempsave", "cache",
        "chitin.key", "dialog.tlk", "dialogf.tlk", "icewind2.ini", "keymap.ini", "party.ini", "language.ini", "weidu.log", "iwd2.exe", "iwd2ee", "weidu_external" };

    std::string FirstFolder(const std::string& name)
    {
        const size_t slash = name.find('/');
        return slash == std::string::npos ? std::string() : name.substr(0, slash);
    }

    // What of an archive's files goes into the game's folder.
    bool Belongs(const std::string& name)
    {
        const std::string first = FirstFolder(name);
        const std::string top = first.empty() ? name : first;
        if (std::any_of(std::begin(kGames), std::end(kGames), [&](const char* one) { return EqualsNoCase(one, top); }))
            return false;
        if (first == ".git" || first == "__MACOSX")
            return false;
        // Installers of their own, for each system; the launcher has its own
        // WeiDU. Other loose files are manuals.
        return !first.empty() || EndsWithNoCase(name, ".tp2");
    }

    Result Unreadable(const stdfs::path& path, const std::error_code& ec) { return { Code::ReadFailed, "Can't read " + ToUtf8(path) + (ec ? " (" + ec.message() + ")." : ".") }; }

    // Every file below folder, relative to it.
    Result NamesBelow(const stdfs::path& folder, Job& job, std::vector<std::string>& names)
    {
        std::error_code ec;
        uint64_t bytes = 0;
        for (stdfs::recursive_directory_iterator it(folder, ec), end; !ec && it != end; it.increment(ec)) {
            if (job.Stopping())
                return { Code::Stopped, "Stopped. Nothing was added." };
            if (it->path().filename() == ".git") {
                it.disable_recursion_pending();
                continue;
            }
            const stdfs::file_status status = it->symlink_status(ec);
            if (ec)
                break;
            const std::string name = ToUtf8Generic(it->path().lexically_relative(folder));
            if (stdfs::is_directory(status))
                continue;
            if (!stdfs::is_regular_file(status))
                return { Code::Refused, "There is a link in this folder (" + name + "), and the launcher takes plain files only." };
            if (!SafeEntryName(name))
                return { Code::Refused, "A file in this folder has a name that doesn't work on every system: " + name + "." };
            names.push_back(name);
            bytes += it->file_size(ec);
            if (names.size() > kMostFiles || bytes > kMostBytes)
                return { Code::Refused, "This folder holds far more than a mod. Pick the mod's own folder." };
        }
        return ec ? Unreadable(folder, ec) : Result();
    }

    bool RemoveAll(const stdfs::path& path)
    {
        std::error_code ec;
        stdfs::remove_all(path, ec);
        return !stdfs::exists(stdfs::symlink_status(path, ec));
    }

    Result CantWrite(const stdfs::path& path) { return { Code::WriteFailed, "Can't write " + ToUtf8(path) + "." }; }

    std::string LastWords(const std::string& output)
    {
        std::string last;
        for (size_t pos = 0; pos < output.size();) {
            const size_t end = std::min(output.find('\n', pos), output.size());
            const std::string line = ShownLine(output.substr(pos, end - pos));
            pos = end + 1;
            if (line.size() > 3)
                last = line;
        }
        return last.substr(0, 300);
    }

}

bool ListedMod::Has(int choice) const { return std::find(choices.begin(), choices.end(), choice) != choices.end(); }

Json ListToJson(const ModList& list)
{
    Json json = Json::List();
    for (const ListedMod& mod : list) {
        Json choices = Json::List();
        for (const int choice : mod.choices)
            choices.Append(choice);
        Json one = Json::Object().Set("id", mod.id).Set("on", mod.on).Set("choices", choices);
        Json answers = Json::List();
        for (const auto& choice : mod.answers) {
            for (const ModAnswer& answer : choice.second)
                answers.Append(Json::Object().Set("choice", choice.first).Set("question", answer.question).Set("answer", answer.answer));
        }
        if (!answers.Items().empty())
            one.Set("answers", answers);
        json.Append(one);
    }
    return json;
}

ModList ListFromJson(const Json& json)
{
    ModList list;
    for (const Json& one : json.Items()) {
        ListedMod mod;
        mod.id = one["id"].AsText();
        mod.on = one["on"].AsBool(true);
        for (const Json& choice : one["choices"].Items())
            mod.choices.push_back(static_cast<int>(choice.AsInt()));
        for (const Json& answer : one["answers"].Items())
            mod.answers[static_cast<int>(answer["choice"].AsInt())].push_back({ answer["question"].AsText(), answer["answer"].AsText() });
        if (!mod.id.empty())
            list.push_back(std::move(mod));
    }
    return list;
}

Result HashFolder(const stdfs::path& folder, Job& job, std::string& hash, uint64_t& bytes)
{
    std::vector<std::string> names;
    if (const Result result = NamesBelow(folder, job, names); !result.Good())
        return result;
    std::sort(names.begin(), names.end());
    Sha256 sum;
    bytes = 0;
    for (const std::string& name : names) {
        const stdfs::path path = folder / FromUtf8(name);
        std::string one;
        std::error_code ec;
        const uint64_t size = stdfs::file_size(path, ec);
        if (ec || !HashFile(path, one, &job))
            return job.Stopping() ? Result { Code::Stopped, "Stopped." } : Unreadable(path, ec);
        bytes += size;
        const std::string line = name + " " + std::to_string(size) + " " + one + "\n";
        sum.Add(line.data(), line.size());
    }
    hash = sum.Finish();
    return {};
}

std::vector<FoundScript> FindScripts(const std::vector<std::string>& names)
{
    std::set<std::string> folders; // in small letters, with the slash
    for (const std::string& name : names) {
        for (size_t slash = name.find('/'); slash != std::string::npos; slash = name.find('/', slash + 1))
            folders.insert(LowerAscii(name.substr(0, slash + 1)));
    }
    struct Script {
        FoundScript found;
        std::string id;
        size_t depth = 0;
    };
    std::vector<Script> scripts;
    for (const std::string& name : names) {
        if (!EndsWithNoCase(name, ".tp2"))
            continue;
        const size_t slash = name.rfind('/');
        const std::string folder = slash == std::string::npos ? std::string() : name.substr(0, slash + 1);
        const std::string id = ModId(name);
        // Beside the mod's own folder, or in it.
        size_t cut = folder.size();
        if (folders.count(LowerAscii(folder) + id + "/") == 0 && !folder.empty())
            cut = folder.rfind('/', folder.size() - 2) == std::string::npos ? 0 : folder.rfind('/', folder.size() - 2) + 1;
        scripts.push_back({ { name.substr(0, cut), name.substr(cut) }, id, static_cast<size_t>(std::count(name.begin(), name.begin() + static_cast<std::ptrdiff_t>(cut), '/')) });
    }
    // What lies deeper belongs to one of these: libraries, examples.
    std::stable_sort(scripts.begin(), scripts.end(), [](const Script& a, const Script& b) { return a.depth < b.depth; });
    std::vector<FoundScript> found;
    std::set<std::string> ids;
    for (const Script& script : scripts) {
        if (script.depth == scripts.front().depth && script.found.prefix == scripts.front().found.prefix && ids.insert(script.id).second)
            found.push_back(script.found);
    }
    return found;
}

void ModShelf::Open(const stdfs::path& root)
{
    m_root = root;
    m_folder = root / "mods";
    m_mods.clear();
    m_took.clear();
    for (ModList& list : m_lists)
        list.clear();
    for (const std::string& name : ListNames(m_folder)) {
        const stdfs::path path = m_folder / FromUtf8(name);
        // The new one had no name yet when the old one had lost it.
        if (EndsWithNoCase(name, ".old") && IsFile(path / "mod.json")) {
            const stdfs::path right = m_folder / FromUtf8(name.substr(0, name.size() - 4));
            std::error_code ec;
            if (!IsFolder(right))
                RenameFolder(path, right, ec);
        }
    }
    for (const std::string& name : ListNames(m_folder)) {
        const stdfs::path path = m_folder / FromUtf8(name);
        if (EndsWithNoCase(name, ".old") || EndsWithNoCase(name, ".new")) {
            if (IsFolder(path))
                RemoveAll(path);
            continue;
        }
        std::string text;
        if (!ReadWholeFile(path / "mod.json", text))
            continue;
        const std::optional<Json> json = Json::Parse(text);
        if (json && (*json)["id"].AsText() == name)
            m_mods.push_back(ModFromJson(*json));
    }
    const auto byName = [](const Mod& a, const Mod& b) { return LowerAscii(a.name) < LowerAscii(b.name); };
    std::stable_sort(m_mods.begin(), m_mods.end(), byName);
    std::string text;
    if (!ReadWholeFile(m_root / "mods.json", text))
        return;
    if (const std::optional<Json> json = Json::Parse(text)) {
        const auto known = [&](const Json& one) {
            ModList list = ListFromJson(one);
            // One whose files were thrown away by hand.
            list.erase(std::remove_if(list.begin(), list.end(), [&](const ListedMod& mod) { return Find(mod.id) == nullptr; }), list.end());
            return list;
        };
        m_lists[0] = known((*json)["lists"]["vanilla"]);
        m_lists[1] = known((*json)["lists"]["iwd2ee"]);
        for (const auto& one : (*json)["took"].Members())
            m_took[one.first] = one.second.AsNumber(-1);
    }
}

const Mod* ModShelf::Find(const std::string& id) const
{
    const auto it = std::find_if(m_mods.begin(), m_mods.end(), [&](const Mod& mod) { return mod.id == id; });
    return it == m_mods.end() ? nullptr : &*it;
}

bool ModShelf::Save() const
{
    Json took = Json::Object();
    for (const auto& one : m_took)
        took.Set(one.first, one.second);
    const Json lists = Json::Object().Set("vanilla", ListToJson(m_lists[0])).Set("iwd2ee", ListToJson(m_lists[1]));
    return WriteFileSafely(m_root / "mods.json", Json::Object().Set("format", 1).Set("lists", lists).Set("took", took).Write());
}

Result ModShelf::Add(const stdfs::path& source, const std::string& address, const std::string& release, const Lister& lister, Job& job, std::vector<std::string>& added)
{
    added.clear();
    job.Begin("Looking at the mod", 0);
    stdfs::path path = source;
    const std::string name = ToUtf8(path.filename());
    // Its script stands for the folder it is in.
    std::string only;
    if (IsFile(path) && EndsWithNoCase(name, ".tp2")) {
        only = ModId(name);
        path = path.parent_path();
    }
    const bool archive = IsFile(path);
    std::vector<std::string> names;
    std::string wrapper;
    if (archive) {
        std::string start;
        if (const FilePtr file = OpenFile(path, "rb"); file != nullptr) {
            start.resize(4);
            start.resize(std::fread(start.data(), 1, 4, file.get()));
        }
        if (start.compare(0, 2, "PK") != 0)
            return { Code::Refused, name + " can't be opened here. Unpack it and drop the folder here." };
        UnpackRequest look;
        look.archive = path;
        look.choose = [&](const std::string& entry) {
            names.push_back(entry);
            return std::string();
        };
        const Result result = ReadZip(look, "Looking at the mod", job, [](const std::string&, std::string&) { return Result(); });
        if (!result.Good())
            return result;
    } else if (IsFolder(path)) {
        if (FindChild(path, "chitin.key"))
            return { Code::BadFolder, "This is a whole game. Pick the mod's own folder." };
        // With its own name: the folder may be the mod's.
        std::error_code ec;
        path = stdfs::absolute(path, ec).lexically_normal();
        if (path.filename().empty())
            path = path.parent_path();
        wrapper = SafeEntryName(ToUtf8(path.filename())) ? ToUtf8(path.filename()) + "/" : std::string();
        if (const Result result = NamesBelow(path, job, names); !result.Good())
            return result;
        for (std::string& one : names)
            one.insert(0, wrapper);
    } else {
        return { Code::ReadFailed, "Can't find " + ToUtf8(source) + "." };
    }

    std::vector<FoundScript> scripts = FindScripts(names);
    if (!only.empty())
        scripts.erase(std::remove_if(scripts.begin(), scripts.end(), [&](const FoundScript& one) { return ModId(one.script) != only; }), scripts.end());
    if (scripts.empty()) {
        const bool more = std::any_of(names.begin(), names.end(), [](const std::string& one) { return EndsWithNoCase(one, ".zip") || EndsWithNoCase(one, ".iemod") || EndsWithNoCase(one, ".rar") || EndsWithNoCase(one, ".7z"); });
        return { Code::Refused, more ? "There is another archive in it. Unpack it and drop the mod's folder here." : "There is no mod in it that the launcher can install: it has no .tp2 file." };
    }
    std::vector<std::string> ids;
    for (const FoundScript& found : scripts)
        ids.push_back(ModId(found.script));
    for (const FoundScript& found : scripts) {
        const std::string wanted = ModId(found.script);
        if (wanted == "iwd2ee")
            return { Code::Refused, "This is the Enhanced Edition. It has its own place on the start page." };
        std::vector<std::string> others = ids;
        others.erase(std::remove(others.begin(), others.end(), wanted), others.end());
        std::string id;
        const stdfs::path from = archive || wrapper.empty() ? path : path.parent_path();
        if (const Result result = TakeOne(from, archive, found.prefix, found.script, others, address, release, lister, job, id); !result.Good()) {
            // A pack may hold one for this game among others.
            if (result.code == Code::OtherGame && scripts.size() > 1 && (!added.empty() || &found != &scripts.back()))
                continue;
            return result;
        }
        added.push_back(id);
    }
    return {};
}

Result ModShelf::TakeOne(const stdfs::path& source, bool archive, const std::string& prefix, const std::string& script, const std::vector<std::string>& others, const std::string& address, const std::string& release, const Lister& lister, Job& job, std::string& id)
{
    id = ModId(script);
    if (id.empty() || !SafeEntryName(id + ".new"))
        return { Code::Refused, "The mod's name can't be a folder's name: " + ShownLine(id) + "." };
    const stdfs::path next = m_folder / FromUtf8(id + ".new");
    const stdfs::path files = next / "files";
    std::error_code ec;
    if (!RemoveAll(next))
        return CantWrite(next);
    stdfs::create_directories(files, ec);
    if (ec)
        return CantWrite(files);
    const auto clear = [&](const Result& result) {
        RemoveAll(next);
        return result;
    };
    // Below the mod's folder; nothing for what stays out.
    const auto choose = [&](const std::string& entry) {
        if (entry.compare(0, prefix.size(), prefix) != 0)
            return std::string();
        const std::string name = entry.substr(prefix.size());
        const std::string first = LowerAscii(FirstFolder(name));
        const bool anothers = std::find(others.begin(), others.end(), first.empty() ? ModId(name) : first) != others.end();
        return anothers || !Belongs(name) ? std::string() : name;
    };
    bool asks = false;
    bool program = false;
    const auto change = [&](const std::string& name, std::string& data) {
        WeiduLines(name, data);
        for (const char* end : { ".tp2", ".tpa", ".tph", ".tpp" }) {
            if (!EndsWithNoCase(name, end))
                continue;
            const std::string text = LowerAscii(data);
            asks = asks || text.find("_readln") != std::string::npos;
            program = program || text.find("iwd2.exe") != std::string::npos;
        }
    };
    const std::string doing = "Unpacking the mod";
    if (archive) {
        UnpackRequest unpack;
        unpack.archive = source;
        unpack.folder = files;
        unpack.choose = choose;
        unpack.change = change;
        if (const Result result = Unpack(unpack, doing, job); !result.Good())
            return clear(result);
    } else {
        std::vector<std::string> names;
        // The names begin with the folder's own; look only in there.
        const std::string top = FirstFolder(prefix + script);
        const stdfs::path inside = source / FromUtf8(top);
        if (const Result result = NamesBelow(inside, job, names); !result.Good())
            return clear(result);
        uint64_t total = 0;
        for (std::string& name : names) {
            name = (top.empty() ? std::string() : top + "/") + name;
            total += stdfs::file_size(source / FromUtf8(name), ec);
        }
        job.Begin(doing, total);
        for (const std::string& name : names) {
            const std::string to = choose(name);
            if (job.Stopping())
                return clear({ Code::Stopped, "Stopped. Nothing was added." });
            if (to.empty())
                continue;
            job.At(to);
            std::string data;
            constexpr uint64_t kLargest = 256u * 1024u * 1024u;
            if (stdfs::file_size(source / FromUtf8(name), ec) > kLargest || !ReadWholeFile(source / FromUtf8(name), data, kLargest))
                return clear(Unreadable(source / FromUtf8(name), ec));
            job.Add(data.size());
            change(to, data);
            const stdfs::path target = files / FromUtf8(to);
            stdfs::create_directories(target.parent_path(), ec);
            const FilePtr file = OpenFile(target, "wb");
            if (file == nullptr || std::fwrite(data.data(), 1, data.size(), file.get()) != data.size() || std::fflush(file.get()) != 0)
                return clear(CantWrite(target));
        }
    }

    std::string own = script;
    if (const std::string folder = FirstFolder(script); !folder.empty() && !EqualsNoCase(folder, id)) {
        // GitHub names the folder after the page and the version; the script
        // knows it by its right name.
        std::string text;
        ReadWholeFile(files / FromUtf8(script), text);
        text = LowerAscii(text);
        std::replace(text.begin(), text.end(), '\\', '/');
        if (text.find(LowerAscii(folder) + "/") == std::string::npos && text.find(id + "/") != std::string::npos && !FindChild(files, id)) {
            if (!RenameFolder(files / FromUtf8(folder), files / FromUtf8(id), ec))
                return clear(CantWrite(files / FromUtf8(id)));
            own = id + script.substr(folder.size());
        }
    }

    Mod mod = ReadMod(files, own);
    mod.asks = asks;
    mod.changesProgram = program;
    mod.from = address;
    mod.release = release;
    if (mod.address.empty())
        mod.address = address;
    const Mod* const old = Find(id);
    // The language chosen before, when it is still there.
    for (size_t i = 0; old != nullptr && i < mod.languages.size(); ++i) {
        if (static_cast<size_t>(old->language) < old->languages.size() && old->languages[static_cast<size_t>(old->language)].name == mod.languages[i].name)
            mod.language = static_cast<int>(i);
    }
    job.Begin("Reading the mod's choices", 0);
    std::string text;
    ReadWholeFile(files / FromUtf8(own), text);
    const ModScript inside = ReadScript(text);
    std::string output;
    if (const Result result = lister(files, own, mod.language, job, output); !result.Good())
        return clear(result);
    if (!ReadChoices(output, inside.needs, mod.choices) || mod.choices.empty())
        return clear({ Code::Refused, mod.name + " can't be read. WeiDU says: " + LastWords(output) });
    GameFacts nothing;
    if (std::all_of(mod.choices.begin(), mod.choices.end(), [&](const ModChoice& choice) { return CheckFit(choice, nothing).kind == Fit::Kind::OtherGame; }))
        return clear({ Code::OtherGame, mod.name + " is made for other games, not for Icewind Dale II." });
    if (const Result result = HashFolder(files, job, mod.hash, mod.bytes); !result.Good())
        return clear(result);
    if (!WriteFileSafely(next / "mod.json", ModToJson(mod).Write()))
        return clear(CantWrite(next / "mod.json"));

    const stdfs::path place = m_folder / FromUtf8(id);
    const stdfs::path before = m_folder / FromUtf8(id + ".old");
    if (IsFolder(place) && (!RemoveAll(before) || !RenameFolder(place, before, ec)))
        return clear({ Code::WriteFailed, "Can't move " + ToUtf8(place) + " away. Close what uses it and try again." });
    if (!RenameFolder(next, place, ec)) {
        std::error_code no;
        if (IsFolder(before))
            RenameFolder(before, place, no);
        return clear({ Code::WriteFailed, "Can't rename " + ToUtf8(next) + " (" + ec.message() + ")." });
    }
    RemoveAll(before);
    m_mods.erase(std::remove_if(m_mods.begin(), m_mods.end(), [&](const Mod& one) { return one.id == id; }), m_mods.end());
    const auto at = std::upper_bound(m_mods.begin(), m_mods.end(), mod, [](const Mod& a, const Mod& b) { return LowerAscii(a.name) < LowerAscii(b.name); });
    m_mods.insert(at, mod);
    // Choices the new version doesn't have any more.
    bool changed = false;
    for (ModList& list : m_lists) {
        for (ListedMod& listed : list) {
            if (listed.id != id)
                continue;
            const size_t had = listed.choices.size();
            listed.choices.erase(std::remove_if(listed.choices.begin(), listed.choices.end(), [&](int choice) { return mod.Find(choice) == nullptr; }), listed.choices.end());
            changed = changed || had != listed.choices.size();
        }
    }
    return changed && !Save() ? CantWrite(m_root / "mods.json") : Result();
}

Result ModShelf::SetLanguage(const std::string& id, int language, const Lister& lister, Job& job)
{
    const auto mod = std::find_if(m_mods.begin(), m_mods.end(), [&](const Mod& one) { return one.id == id; });
    if (mod == m_mods.end() || language < 0 || static_cast<size_t>(language) >= mod->languages.size())
        return { Code::BadAnswers, "This mod has no such language." };
    job.Begin("Reading the mod's choices", 0);
    Mod next = *mod;
    next.language = language;
    std::string text;
    ReadWholeFile(Files(id) / FromUtf8(next.script), text);
    std::string output;
    if (const Result result = lister(Files(id), next.script, language, job, output); !result.Good())
        return result;
    if (!ReadChoices(output, ReadScript(text).needs, next.choices) || next.choices.empty())
        return { Code::Refused, next.name + " can't be read in this language. WeiDU says: " + LastWords(output) };
    if (!WriteFileSafely(m_folder / FromUtf8(id) / "mod.json", ModToJson(next).Write()))
        return CantWrite(m_folder / FromUtf8(id) / "mod.json");
    *mod = std::move(next);
    return {};
}

Result ModShelf::SetList(bool enhanced, ModList list)
{
    ModList right;
    for (ListedMod& listed : list) {
        const Mod* const mod = Find(listed.id);
        if (mod == nullptr || std::any_of(right.begin(), right.end(), [&](const ListedMod& one) { return one.id == listed.id; }))
            continue;
        // In the script's order, and only one answer to a question.
        std::vector<int> choices;
        std::set<std::string> questions;
        for (const ModChoice& choice : mod->choices) {
            if (listed.Has(choice.number) && (choice.question.empty() || questions.insert(choice.heading + "\n" + choice.question).second))
                choices.push_back(choice.number);
        }
        listed.choices = std::move(choices);
        right.push_back(std::move(listed));
    }
    ModList& mine = m_lists[enhanced ? 1 : 0];
    std::swap(mine, right);
    if (Save())
        return {};
    std::swap(mine, right);
    return CantWrite(m_root / "mods.json");
}

Result ModShelf::Enlist(const std::string& id, bool enhanced, const GameFacts& facts)
{
    const Mod* const mod = Find(id);
    ModList list = List(enhanced);
    if (mod == nullptr || std::any_of(list.begin(), list.end(), [&](const ListedMod& one) { return one.id == id; }))
        return {};
    ListedMod listed;
    listed.id = id;
    std::vector<int> fitting;
    for (const ModChoice& choice : mod->choices) {
        const Fit::Kind fit = CheckFit(choice, facts).kind;
        if (fit != Fit::Kind::OtherGame && fit != Fit::Kind::Missing)
            fitting.push_back(choice.number);
    }
    if (fitting.size() == 1)
        listed.choices = fitting;
    list.insert(list.begin() + static_cast<std::ptrdiff_t>(PlaceFor(list, id)), std::move(listed));
    return SetList(enhanced, std::move(list));
}

Result ModShelf::Remove(const std::string& id, bool enhanced)
{
    ModList list = List(enhanced);
    list.erase(std::remove_if(list.begin(), list.end(), [&](const ListedMod& mod) { return mod.id == id; }), list.end());
    if (const Result result = SetList(enhanced, std::move(list)); !result.Good())
        return result;
    const ModList& other = List(!enhanced);
    if (Find(id) == nullptr || std::any_of(other.begin(), other.end(), [&](const ListedMod& mod) { return mod.id == id; }))
        return {};
    // It loses its name first, so that never half a mod is left.
    const stdfs::path place = m_folder / FromUtf8(id);
    const stdfs::path gone = m_folder / FromUtf8(id + ".new");
    std::error_code ec;
    m_mods.erase(std::remove_if(m_mods.begin(), m_mods.end(), [&](const Mod& mod) { return mod.id == id; }), m_mods.end());
    if (!RemoveAll(gone) || !RenameFolder(place, gone, ec))
        return { Code::WriteFailed, "Can't remove " + ToUtf8(place) + ". Close what uses it and try again." };
    RemoveAll(gone);
    return {};
}

bool ModShelf::Wants(const std::string& first, const std::string& then) const
{
    const Mod* const a = Find(first);
    const Mod* const b = Find(then);
    const auto names = [](const std::vector<std::string>& ids, const std::string& id) { return std::find(ids.begin(), ids.end(), id) != ids.end(); };
    return (a != nullptr && names(a->before, then)) || (b != nullptr && names(b->after, first));
}

size_t ModShelf::PlaceFor(const ModList& list, const std::string& id) const
{
    size_t place = list.size();
    for (size_t i = list.size(); i-- > 0;) {
        if (Wants(id, list[i].id))
            place = i;
        // Not before one it must follow; Troubles names the rest.
        if (Wants(list[i].id, id) && place > i)
            break;
    }
    for (size_t i = place; i < list.size(); ++i) {
        if (Wants(list[i].id, id) && !Wants(id, list[i].id))
            return list.size();
    }
    return place;
}

std::vector<OrderTrouble> ModShelf::Troubles(const ModList& list) const
{
    std::vector<OrderTrouble> troubles;
    for (size_t i = 0; i < list.size(); ++i) {
        for (size_t j = i + 1; j < list.size(); ++j) {
            if (list[i].on && list[j].on && Wants(list[j].id, list[i].id) && !Wants(list[i].id, list[j].id))
                troubles.push_back({ list[j].id, list[i].id });
        }
    }
    return troubles;
}

std::vector<std::string> ModShelf::Sort(ModList& list) const
{
    ModList sorted;
    ModList left = list;
    std::vector<std::string> circle;
    while (!left.empty()) {
        // The first one that nothing left has to come before.
        size_t next = 0;
        for (; next < left.size(); ++next) {
            const bool waits = std::any_of(left.begin(), left.end(), [&](const ListedMod& other) { return other.id != left[next].id && Wants(other.id, left[next].id); });
            if (!waits)
                break;
        }
        if (next == left.size()) {
            // Everything left waits for something: a circle, and what comes
            // after it. Follow the wishes back until one comes twice.
            std::vector<std::string> way { left.front().id };
            for (;;) {
                const auto first = std::find_if(left.begin(), left.end(), [&](const ListedMod& other) { return other.id != way.back() && Wants(other.id, way.back()); });
                const auto seen = std::find(way.begin(), way.end(), first->id);
                if (seen != way.end()) {
                    for (auto it = seen; it != way.end(); ++it) {
                        if (std::find(circle.begin(), circle.end(), *it) == circle.end())
                            circle.push_back(*it);
                    }
                    next = static_cast<size_t>(std::find_if(left.begin(), left.end(), [&](const ListedMod& mod) { return std::find(seen, way.end(), mod.id) != way.end(); }) - left.begin());
                    break;
                }
                way.push_back(first->id);
            }
        }
        sorted.push_back(left[next]);
        left.erase(left.begin() + static_cast<std::ptrdiff_t>(next));
    }
    list = std::move(sorted);
    return circle;
}

double ModShelf::Took(const std::string& id) const
{
    const auto it = m_took.find(id);
    return it == m_took.end() ? -1 : it->second;
}

void ModShelf::NoteTime(const std::string& id, double seconds)
{
    m_took[id] = seconds;
    (void)Save();
}

}
