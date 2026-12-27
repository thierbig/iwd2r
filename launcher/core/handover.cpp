#include "launcher/core/handover.h"

#include "launcher/core/copy.h"
#include "launcher/core/json.h"
#include "launcher/core/launcher.h"
#include "launcher/core/process.h"

namespace launcher {

namespace {

    constexpr int kTries = 2;

    // Which launcher was started, and how often without a sign of life.
    stdfs::path TryFile(const stdfs::path& root) { return root / "launcher-try.json"; }

    int Tries(const stdfs::path& root, const Version& version)
    {
        std::string text;
        if (!ReadWholeFile(TryFile(root), text))
            return 0;
        const std::optional<Json> json = Json::Parse(text);
        return json && (*json)["version"].AsText() == version.Text() ? static_cast<int>((*json)["tries"].AsInt()) : 0;
    }

}

std::optional<NewerLauncher> FindNewerLauncher(const stdfs::path& root, const ReleaseSource& source)
{
    const std::vector<InstalledVersion> versions = ListVersions(root / "versions");
    // Only the newest: the one before it may be older than this one.
    if (versions.empty() || !(OwnVersion() < versions.back().version))
        return std::nullopt;
    const InstalledVersion& newest = versions.back();
    std::string text;
    Release release;
    if (!ReadWholeFile(newest.folder / kReleaseList, text))
        return std::nullopt;
    const Result list = ReadRelease(text, source, release);
    if ((!list.Good() && list.code != Code::OldLauncher) || !(release.version == newest.version))
        return std::nullopt;
    const ReleaseFile* file = release.Find(kLauncherName);
    const stdfs::path program = newest.folder / kLauncherName;
    std::string hash;
    if (file == nullptr || !HashFile(program, hash) || hash != file->sha256 || Tries(root, newest.version) >= kTries)
        return std::nullopt;
    return NewerLauncher { newest.version, program };
}

bool HandOver(const NewerLauncher& launcher, const stdfs::path& root)
{
    const int tries = Tries(root, launcher.version) + 1;
    // Without the note a launcher that doesn't work could never be given up.
    if (!WriteFileSafely(TryFile(root), Json::Object().Set("version", launcher.version.Text()).Set("tries", tries).Write()))
        return false;
    return BecomeProgram(launcher.program, { "--folder", ToUtf8(root) }).empty();
}

void LauncherWorks(const stdfs::path& root)
{
    std::error_code ec;
    if (Tries(root, OwnVersion()) > 0)
        stdfs::remove(TryFile(root), ec);
}

}
