#include "launcher/core/gog_installer.h"

#include "launcher/core/game_check.h"
#include "launcher/core/process.h"

namespace launcher {

namespace {

    constexpr char kTool[] = "innoextract";
    // What GOG's installer puts into the game's folder at its end, from
    // __support/app (tools/oracle.py, GOG_SUPPORT).
    const char* const kSupport[] = { "IWD2.exe", "icewind2.ini", "Keymap.ini", "Party.ini" };

}

stdfs::path InstallerTool(const stdfs::path& program)
{
    const stdfs::path tool = program.parent_path() / kTool;
    return !program.empty() && IsFile(tool) ? tool : stdfs::path();
}

bool IsGogInstaller(const stdfs::path& file)
{
    const std::string name = ToUtf8(file.filename());
    if (!StartsWithNoCase(name, "setup_icewind_dale_2") || !EndsWithNoCase(name, ".exe"))
        return false;
    const auto data = OpenFile(file, "rb");
    char first[2] = {};
    return data != nullptr && std::fread(first, 1, 2, data.get()) == 2 && first[0] == 'M' && first[1] == 'Z';
}

Result Unpack(const UnpackInstaller& request, Job& job)
{
    if (!IsGogInstaller(request.installer))
        return { Code::NotAGame, "This isn't GOG's installer of Icewind Dale II. Its name starts with setup_icewind_dale_2 and ends with .exe." };
    std::error_code ec;
    stdfs::path fresh = request.folder;
    fresh += ".new";
    stdfs::remove_all(fresh, ec);
    stdfs::create_directories(fresh, ec);
    stdfs::create_directories(request.log.parent_path(), ec);
    if (!IsFolder(fresh))
        return { Code::WriteFailed, "Can't write in " + ToUtf8(request.folder.parent_path()) + "." };
    const auto giveUp = [&](const Result& result) {
        std::error_code gone;
        stdfs::remove_all(fresh, gone);
        return result;
    };

    // One that came with an update has lost the mark of a program.
    stdfs::permissions(request.tool, stdfs::perms::owner_exec, stdfs::perm_options::add, ec);
    ProcessRequest run;
    run.program = request.tool;
    run.arguments = { "--extract", "--progress=0", "--color=0", "--output-dir", ToUtf8(fresh), ToUtf8(stdfs::absolute(request.installer, ec)) };
    run.folder = fresh;
    run.log = request.log;
    run.job = &job;
    job.Begin("Unpacking GOG's installer", 0);
    const ProcessEnd end = RunProcess(run);
    if (end.stopped || job.Stopping())
        return giveUp({ Code::Stopped, "Stopped." });
    if (!end.started)
        return giveUp({ Code::ReadFailed, "Can't start " + std::string(kTool) + ": " + end.error });
    if (end.exitCode != 0)
        return giveUp({ Code::Incomplete, "The installer can't be unpacked. Is its .bin file beside it, and did both download to the end?" });

    // Newer versions of GOG's installer have everything in "app".
    stdfs::path game = fresh;
    if (const std::optional<stdfs::path> app = FindChild(fresh, "app"); app && FindChild(*app, "CHITIN.KEY"))
        game = *app;
    const stdfs::path support = game / "__support" / "app";
    for (const char* name : kSupport) {
        if (!IsFile(support / name))
            continue;
        const std::optional<stdfs::path> there = FindChild(game, name);
        stdfs::rename(support / name, there ? *there : game / name, ec);
        if (ec)
            return giveUp({ Code::WriteFailed, "Can't write " + std::string(name) + " (" + ec.message() + ")." });
    }
    if (!LooksLikeGame(game))
        return giveUp({ Code::NotAGame, "There is no Icewind Dale II in this installer." });
    stdfs::remove_all(request.folder, ec);
    if (!RenameFolder(game, request.folder, ec))
        return giveUp({ Code::WriteFailed, "Can't write " + ToUtf8(request.folder) + "." });
    return giveUp({});
}

}
