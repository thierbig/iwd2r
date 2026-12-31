#include "launcher/core/weidu.h"

#include "launcher/core/iwd2ee.h"
#include "launcher/core/unzip.h"

#include <chrono>
#include <thread>

namespace launcher {

namespace {

    // A function, because MSVC warns of a condition that never changes.
    bool OnWindows()
    {
#ifdef _WIN32
        return true;
#else
        return false;
#endif
    }

    bool IsWeiduText(const std::string& name)
    {
        for (const char* end : { ".tra", ".tp2", ".tpa", ".tph", ".tpp", ".baf", ".d", ".slb", ".ssl" }) {
            if (EndsWithNoCase(name, end))
                return true;
        }
        return false;
    }

}

void WeiduLines(const std::string& name, std::string& data)
{
    if (OnWindows() || !IsWeiduText(name))
        return;
    // Only the \r of a line's end.
    size_t to = 0;
    for (size_t from = 0; from < data.size(); ++from) {
        if (data[from] == '\r' && (from + 1 == data.size() || data[from + 1] == '\n'))
            continue;
        data[to++] = data[from];
    }
    data.resize(to);
}

Result UnpackWeidu(const Iwd2eeSources& sources, const stdfs::path& downloads, Job& job, stdfs::path& program)
{
    const stdfs::path folder = downloads / "weidu";
    const std::string name = sources.weiduProgram.substr(sources.weiduProgram.rfind('/') + 1);
    program = folder / FromUtf8(name);
    UnpackRequest unpack;
    unpack.archive = downloads / FromUtf8(sources.weidu.file);
    unpack.folder = folder;
    unpack.choose = [&](const std::string& entry) { return entry == sources.weiduProgram ? name : std::string(); };
    // Windows keeps a program that has just run, or that a virus scanner
    // reads, for a moment.
    std::error_code ec;
    Result result;
    for (int i = 0; i < 20; ++i) {
        stdfs::remove(program, ec);
        result = Unpack(unpack, "Unpacking WeiDU", job);
        if (!OnWindows() || result.code != Code::WriteFailed)
            break;
        std::this_thread::sleep_for(std::chrono::milliseconds(250));
    }
    if (!result.Good())
        return result;
    if (!IsFile(program))
        return { Code::Refused, sources.weidu.file + " has no " + sources.weiduProgram + " in it." };
    stdfs::permissions(program, stdfs::perms::owner_all, ec);
    return {};
}

std::vector<std::string> WeiduWords(const stdfs::path& game, stdfs::path details, int language, const std::string& script)
{
    // From the game's folder, because WeiDU can't take every letter a player's
    // own folder may have.
    if (const stdfs::path fromGame = details.lexically_relative(game); !fromGame.empty())
        details = fromGame;
    return { "--no-exit-pause", "--skip-at-view", "--noautoupdate", "--language", std::to_string(language), "--log", ToUtf8(details), script };
}

Result PlainOverride(const stdfs::path& game)
{
    std::error_code ec;
    if (!OnWindows()) {
        const std::optional<stdfs::path> folder = FindChild(game, "override");
        if (folder && folder->filename() != "override")
            stdfs::rename(*folder, game / "override", ec);
        if (ec)
            return { Code::WriteFailed, "Can't rename " + ToUtf8(*folder) + " (" + ec.message() + ")." };
    }
    stdfs::create_directories(game / "override", ec);
    return {};
}

}
