#include "launcher/core/copy.h"

#include "launcher/core/game_check.h"
#include "launcher/core/sha256.h"

#include <algorithm>
#include <cerrno>
#include <cstdlib>
#include <cstring>
#include <set>

namespace launcher {

namespace {

    constexpr size_t kBlock = 1u << 20;

    // Folders of the game the engine reads. Everything else in an install is
    // left behind: the original exe and its libraries, installers, manuals
    // and text files, mods' own folders, caches and old logs.
    const char* const kFolders[] = { "data", "cd1", "cd2", "cd3", "cd4", "cd5", "music", "sounds", "scripts", "override", "characters", "portraits" };
    const char* const kSaveFolders[] = { "mpsave", "save" };
    // WeiDU.log is no use to the engine; it says later which mods the copy has.
    const char* const kFiles[] = { "chitin.key", "dialog.tlk", "dialogf.tlk", "icewind2.ini", "keymap.ini", "party.ini", "weidu.log" };

    template <typename Names>
    bool Named(const Names& names, const std::string& name)
    {
        return std::any_of(std::begin(names), std::end(names), [&](const char* other) { return EqualsNoCase(other, name); });
    }

    int64_t TimeOf(const stdfs::path& path)
    {
        std::error_code ec;
        const stdfs::file_time_type time = stdfs::last_write_time(path, ec);
        return ec ? 0 : static_cast<int64_t>(time.time_since_epoch().count());
    }

    void AddFile(const stdfs::path& path, const std::string& name, std::vector<CopiedFile>& files)
    {
        std::error_code ec;
        CopiedFile file;
        file.name = name;
        file.size = stdfs::file_size(path, ec);
        if (ec)
            file.size = 0; // reading it will fail and say so
        file.time = TimeOf(path);
        file.changes = GameWritesFile(name);
        files.push_back(std::move(file));
    }

    void AddFolder(const stdfs::path& folder, const std::string& name, int depth, const Job* job, std::vector<CopiedFile>& files)
    {
        for (const std::string& entry : ListNames(folder)) {
            if (job != nullptr && job->Stopping())
                return;
            const stdfs::path path = folder / FromUtf8(entry);
            const std::string full = name + "/" + entry;
            if (IsFolder(path)) {
                // A link that leads back up would never end.
                if (depth < 8)
                    AddFolder(path, full, depth + 1, job, files);
            } else if (IsFile(path) && !EqualsNoCase(entry, "desktop.ini") && !EqualsNoCase(entry, "thumbs.db") && entry != ".DS_Store") {
                AddFile(path, full, files);
            }
        }
    }

    Result WriteError(const stdfs::path& path, int error)
    {
        if (error == ENOSPC)
            return { Code::NoSpace, "The disk is full. Make some room and start again: the copy goes on where it stopped." };
        return { Code::WriteFailed, "Can't write " + ToUtf8(path) + " (" + std::strerror(error) + ")." };
    }

    Result Stopped()
    {
        return { Code::Stopped, "Stopped. It goes on where it was when you start it again." };
    }

    Result NoRoom(uint64_t needed, uint64_t room)
    {
        return { Code::NoSpace, "Not enough room on this disk: " + SizeText(needed) + " are needed, " + SizeText(room) + " are free." };
    }

    // Removes files an earlier, unfinished copy from another game left.
    void RemoveStrangers(const stdfs::path& target, const CopyList& old, const std::vector<CopiedFile>& plan)
    {
        std::set<std::string> wanted;
        for (const CopiedFile& file : plan)
            wanted.insert(file.name);
        std::error_code ec;
        for (const auto& entry : old.files) {
            if (wanted.count(entry.first) == 0)
                stdfs::remove(target / FromUtf8(entry.first), ec);
        }
    }

    // A file below folder, whatever the case of its name: IWD2EE's installer
    // renames Override.
    stdfs::path Below(const stdfs::path& folder, const std::string& name)
    {
        const stdfs::path exact = folder / FromUtf8(name);
        if (IsFile(exact))
            return exact;
        stdfs::path path = folder;
        for (const stdfs::path& part : FromUtf8(name)) {
            const std::optional<stdfs::path> child = FindChild(path, ToUtf8(part));
            if (!child)
                return exact;
            path = *child;
        }
        return path;
    }

    // A list may only name files inside the copy.
    bool SafeName(const std::string& name)
    {
        if (name.empty() || name[0] == '/' || name.find('\\') != std::string::npos || name.find(':') != std::string::npos)
            return false;
        return ("/" + name + "/").find("/../") == std::string::npos;
    }

}

bool GameWritesFile(const std::string& name)
{
    const size_t slash = name.find('/');
    if (slash == std::string::npos)
        return EndsWithNoCase(name, ".ini");
    const std::string folder = name.substr(0, slash);
    return EqualsNoCase(folder, "characters") || Named(kSaveFolders, folder);
}

std::string CopyList::Line(const CopiedFile& file)
{
    return file.hash + " " + std::to_string(file.size) + " " + std::to_string(file.time) + " " + (file.changes ? "w" : "-") + " " + file.name + "\n";
}

bool CopyList::Load(const stdfs::path& path)
{
    source.clear();
    files.clear();
    std::string data;
    if (!ReadWholeFile(path, data))
        return false;
    size_t pos = 0;
    int number = 0;
    while (pos < data.size()) {
        const size_t end = data.find('\n', pos);
        if (end == std::string::npos)
            break; // cut off while it was written
        const std::string line = data.substr(pos, end - pos);
        pos = end + 1;
        if (number++ == 0) {
            if (line != "iwd2r copy 1")
                return false;
            continue;
        }
        if (line.compare(0, 7, "source ") == 0) {
            source = line.substr(7);
            continue;
        }
        CopiedFile file;
        const size_t size = line.find(' ');
        const size_t time = size == std::string::npos ? size : line.find(' ', size + 1);
        const size_t flag = time == std::string::npos ? time : line.find(' ', time + 1);
        if (size != 64 || flag == std::string::npos || flag + 3 >= line.size() || line[flag + 2] != ' ')
            continue;
        file.hash = line.substr(0, size);
        file.size = std::strtoull(line.c_str() + size, nullptr, 10);
        file.time = std::strtoll(line.c_str() + time, nullptr, 10);
        file.changes = line[flag + 1] == 'w';
        file.name = line.substr(flag + 3);
        if (SafeName(file.name))
            files[file.name] = file;
    }
    return number > 0;
}

bool CopyList::Save(const stdfs::path& path) const
{
    std::string data = "iwd2r copy 1\nsource " + source + "\n";
    for (const auto& entry : files)
        data += Line(entry.second);
    return WriteFileSafely(path, data);
}

bool HashFile(const stdfs::path& path, std::string& hash, Job* job)
{
    const FilePtr file = OpenFile(path, "rb");
    if (!file)
        return false;
    std::vector<char> block(kBlock);
    Sha256 sum;
    for (;;) {
        if (job != nullptr && job->Stopping())
            return false;
        const size_t n = std::fread(block.data(), 1, block.size(), file.get());
        if (n == 0)
            break;
        sum.Add(block.data(), n);
        if (job != nullptr)
            job->Add(n);
    }
    hash = sum.Finish();
    return std::ferror(file.get()) == 0;
}

void FlushPlayersFiles(const stdfs::path& game)
{
    std::vector<stdfs::path> files;
    std::error_code ec;
    for (const char* name : { "mpsave", "save", "characters", "portraits", "sounds", "scripts" }) {
        const std::optional<stdfs::path> folder = FindChild(game, name);
        if (!folder)
            continue;
        for (stdfs::recursive_directory_iterator it(*folder, ec), end; !ec && it != end; it.increment(ec)) {
            if (it->is_regular_file(ec))
                files.push_back(it->path());
        }
    }
    for (const char* name : { "icewind2.ini", "keymap.ini", "party.ini" }) {
        if (const std::optional<stdfs::path> file = FindChild(game, name))
            files.push_back(*file);
    }
    FlushFolder(game, files);
}

Result CopyOneFile(const stdfs::path& from, const stdfs::path& to, Job* job, CopiedFile& copied)
{
    stdfs::path part = to;
    part += ".part";
    copied.time = TimeOf(from);
    copied.size = 0;
    {
        const FilePtr in = OpenFile(from, "rb");
        if (!in)
            return { Code::ReadFailed, "Can't read " + ToUtf8(from) + "." };
        std::error_code ec;
        stdfs::create_directories(to.parent_path(), ec);
        errno = 0;
        const FilePtr out = OpenFile(part, "wb");
        if (!out)
            return WriteError(part, errno);
        std::vector<char> block(kBlock);
        Sha256 sum;
        for (;;) {
            if (job != nullptr && job->Stopping())
                return Stopped();
            const size_t n = std::fread(block.data(), 1, block.size(), in.get());
            if (n == 0)
                break;
            errno = 0;
            if (std::fwrite(block.data(), 1, n, out.get()) != n)
                return WriteError(part, errno);
            sum.Add(block.data(), n);
            copied.size += n;
            if (job != nullptr)
                job->Add(n);
        }
        if (std::ferror(in.get()) != 0)
            return { Code::ReadFailed, "Can't read all of " + ToUtf8(from) + ". The disk or the disc may be damaged." };
        errno = 0;
        if (std::fflush(out.get()) != 0)
            return WriteError(part, errno);
        copied.hash = sum.Finish();
    }
    std::string written;
    if (!HashFile(part, written) || written != copied.hash)
        return { Code::WriteFailed, ToUtf8(to) + " isn't the same after copying. The disk may be damaged." };
    errno = 0;
    if (!PutFileInPlace(part, to))
        return WriteError(to, errno);
    return {};
}

std::vector<CopiedFile> PlanCopy(const stdfs::path& source, bool withSaves, const Job* job, bool withExe)
{
    std::vector<std::string> folders(std::begin(kFolders), std::end(kFolders));
    if (withSaves)
        folders.insert(folders.end(), std::begin(kSaveFolders), std::end(kSaveFolders));
    // A mod may keep archives in a folder of its own; CHITIN.KEY names it.
    std::string key;
    std::vector<KeyArchive> archives;
    if (const std::optional<stdfs::path> path = FindChild(source, "CHITIN.KEY"); path && ReadWholeFile(*path, key) && ParseKey(key, archives)) {
        for (const KeyArchive& archive : archives) {
            const size_t slash = archive.name.find('/');
            if (slash != std::string::npos && slash > 0)
                folders.push_back(archive.name.substr(0, slash));
        }
    }
    std::vector<CopiedFile> files;
    for (const std::string& name : ListNames(source)) {
        const stdfs::path path = source / FromUtf8(name);
        const bool folder = std::any_of(folders.begin(), folders.end(), [&](const std::string& other) { return EqualsNoCase(other, name); });
        if (folder && IsFolder(path))
            AddFolder(path, name, 0, job, files);
        else if ((Named(kFiles, name) || (withExe && EqualsNoCase(name, "iwd2.exe"))) && IsFile(path))
            AddFile(path, name, files);
    }
    return files;
}

Result CopyGame(const CopyRequest& request, System& system, Job& job)
{
    job.Begin("Looking at the game's files", 0);
    const std::vector<CopiedFile> plan = PlanCopy(request.source, request.withSaves, &job, request.withExe);
    if (job.Stopping())
        return Stopped(); // the plan isn't whole
    const std::string source = ToUtf8(request.source);

    CopyList list;
    list.Load(request.list);
    if (list.source != source && !request.finished) {
        RemoveStrangers(request.target, list, plan);
        list.files.clear();
    }
    list.source = source;

    uint64_t total = 0;
    uint64_t needed = kSpareRoom + request.extraRoom;
    std::error_code ec;
    std::vector<const CopiedFile*> todo;
    for (const CopiedFile& file : plan) {
        const stdfs::path target = request.target / FromUtf8(file.name);
        const bool present = IsFile(target);
        if (request.finished && file.changes && present)
            continue; // the player's by now
        todo.push_back(&file);
        total += file.size;
        const uint64_t have = present ? stdfs::file_size(target, ec) : 0;
        if (ec || have < file.size)
            needed += file.size - (ec ? 0 : have);
        ec.clear();
    }
    const uint64_t room = system.FreeSpace(request.target);
    if (room < needed)
        return NoRoom(needed, room);

    stdfs::create_directories(request.target, ec);
    if (ec)
        return { Code::WriteFailed, "Can't make the folder " + ToUtf8(request.target) + " (" + ec.message() + ")." };
    if (!list.Save(request.list))
        return { Code::WriteFailed, "Can't write " + ToUtf8(request.list) + "." };
    // One line per finished file, so that an interruption loses at most the
    // file it hit.
    FilePtr journal = OpenFile(request.list, "ab");
    if (!journal)
        return { Code::WriteFailed, "Can't write " + ToUtf8(request.list) + "." };

    job.Begin("Copying the game", total);
    std::vector<stdfs::path> written;
    for (const CopiedFile* file : todo) {
        if (job.Stopping())
            return Stopped();
        job.At(file->name);
        const stdfs::path target = request.target / FromUtf8(file->name);
        const auto known = list.files.find(file->name);
        if (known != list.files.end() && known->second.size == file->size && known->second.time == file->time && IsFile(target)) {
            // From an earlier run: keep it when it is still what it was.
            std::string hash;
            const uint64_t before = job.Now().done;
            if (HashFile(target, hash, &job) && hash == known->second.hash)
                continue;
            if (job.Stopping())
                return Stopped();
            job.Add(before - job.Now().done); // it counts again below
        }
        CopiedFile copied = *file;
        const Result result = CopyOneFile(request.source / FromUtf8(file->name), target, &job, copied);
        if (!result.Good())
            return result;
        list.files[copied.name] = copied;
        const std::string line = CopyList::Line(copied);
        errno = 0;
        if (std::fwrite(line.data(), 1, line.size(), journal.get()) != line.size() || std::fflush(journal.get()) != 0)
            return WriteError(request.list, errno);
        written.push_back(target);
    }
    journal.reset();

    job.Begin("Finishing", 0);
    if (!list.Save(request.list))
        return { Code::WriteFailed, "Can't write " + ToUtf8(request.list) + "." };
    FlushFolder(request.target, written);
    return {};
}

Result RepairGame(const stdfs::path& target, const stdfs::path& listPath, Job& job, RepairReport& report)
{
    report = RepairReport();
    CopyList list;
    if (!list.Load(listPath) || list.files.empty())
        return { Code::NotInstalled, "The list of copied files is gone." };
    const stdfs::path source = FromUtf8(list.source);

    uint64_t total = 0;
    for (const auto& entry : list.files)
        total += entry.second.changes ? 0 : entry.second.size;
    job.Begin("Checking every file", total);
    std::vector<stdfs::path> written;
    for (auto& entry : list.files) {
        if (job.Stopping())
            return Stopped();
        CopiedFile& file = entry.second;
        const stdfs::path path = target / FromUtf8(file.name);
        job.At(file.name);
        ++report.checked;
        if (IsFile(path)) {
            // What the game writes differs from the original by now, and a
            // deleted save or character is the player's choice (below).
            std::string hash;
            if (file.changes || (HashFile(path, hash, &job) && hash == file.hash))
                continue;
            if (job.Stopping())
                return Stopped();
        } else if (file.changes && file.name.find('/') != std::string::npos) {
            continue;
        }
        const stdfs::path from = Below(source, file.name);
        std::string original;
        if (!HashFile(from, original) || original != file.hash) {
            report.lost.push_back(file.name);
            continue;
        }
        CopiedFile copied = file;
        const Result result = CopyOneFile(from, path, nullptr, copied);
        if (!result.Good())
            return result;
        report.repaired.push_back(file.name);
        written.push_back(path);
    }
    if (!written.empty())
        FlushFolder(target, written);
    if (!report.lost.empty())
        return { Code::Damaged, "Damaged, and not in the original game any more: " + report.lost.front() + (report.lost.size() > 1 ? " and " + std::to_string(report.lost.size() - 1) + " more" : std::string()) + ". The original was at " + list.source + "." };
    return {};
}

Result ListGame(const stdfs::path& game, const std::string& source, const stdfs::path& listPath, Job& job)
{
    job.Begin("Finishing", 0);
    std::vector<CopiedFile> files;
    for (const std::string& name : ListNames(game)) {
        const stdfs::path path = game / FromUtf8(name);
        if (IsFile(path))
            AddFile(path, name, files);
        else if (IsFolder(path) && !EqualsNoCase(name, "iwd2ee"))
            AddFolder(path, name, 0, &job, files);
    }
    uint64_t total = 0;
    for (const CopiedFile& file : files)
        total += file.size;
    job.Begin("Finishing", total);
    CopyList list;
    list.source = source;
    std::vector<stdfs::path> paths;
    for (CopiedFile& file : files) {
        const stdfs::path path = game / FromUtf8(file.name);
        if (!HashFile(path, file.hash, &job))
            return job.Stopping() ? Stopped() : Result { Code::ReadFailed, "Can't read " + ToUtf8(path) + "." };
        paths.push_back(path);
        list.files[file.name] = std::move(file);
    }
    if (job.Stopping())
        return Stopped();
    FlushFolder(game, paths);
    if (!list.Save(listPath))
        return { Code::WriteFailed, "Can't write " + ToUtf8(listPath) + "." };
    return {};
}

}
