// The versions of the game program: the one that came with the launcher, the
// released ones, and changing between them.
#include "launcher/core/launcher.h"

#include "launcher/core/copy.h"
#include "launcher/core/download.h"
#include "launcher/core/save_format.h"
#include "launcher/core/unzip.h"

#include <algorithm>

namespace launcher {

namespace {

    // In a version that came with the launcher: what its list says of a
    // released one.
    constexpr char kAbout[] = "about.json";
    constexpr char kNew[] = ".new";
    constexpr char kOld[] = ".old";
    // The names of our archives start with this.
    constexpr char kArchive[] = "iwd2r-";

    void MakeStartable(const stdfs::path& program)
    {
#ifdef _WIN32
        (void)program;
#else
        std::error_code ec;
        stdfs::permissions(program, stdfs::perms::owner_all | stdfs::perms::group_read | stdfs::perms::group_exec | stdfs::perms::others_read | stdfs::perms::others_exec, ec);
#endif
    }

    // The version a folder like "1.0.4.new" belongs to.
    bool IsLeftover(const std::string& name)
    {
        for (const std::string end : { kNew, kOld }) {
            if (EndsWithNoCase(name, end) && Version::Parse(name.substr(0, name.size() - end.size())))
                return true;
        }
        return false;
    }

    // Folders of an update that ended in the middle.
    void DropLeftovers(const stdfs::path& versions)
    {
        for (const std::string& name : ListNames(versions)) {
            std::error_code ec;
            if (IsLeftover(name))
                stdfs::remove_all(versions / FromUtf8(name), ec);
        }
    }

}

Launcher::Bundled Launcher::BundledUse() const
{
    // The launcher of a released version lies beside a program that is
    // installed already.
    if (m_bundled.empty() || IsInside(m_bundled, m_root / "versions"))
        return Bundled::Ignored;
    const std::vector<InstalledVersion> versions = ListVersions(m_root / "versions");
    for (const InstalledVersion& version : versions) {
        if (version.version == OwnVersion())
            return IsFile(version.folder / kReleaseList) ? Bundled::Ignored : Bundled::Refreshed;
    }
    return versions.empty() || versions.back().version < OwnVersion() ? Bundled::Added : Bundled::Ignored;
}

Result Launcher::AddProgram()
{
    const Bundled use = BundledUse();
    if (use == Bundled::Ignored)
        return {};
    const Version version = OwnVersion();
    if (const Result result = AddVersion(m_root / "versions", version, m_bundled); !result.Good())
        return result;
    const stdfs::path about = m_root / "versions" / version.Text() / kAbout;
    const std::string text = Json::Object().Set("save_format", kSaveFormat).Write();
    std::string there;
    if (!ReadWholeFile(about, there) || there != text)
        (void)WriteFileSafely(about, text); // without it Go back warns once too often
    const std::vector<InstalledVersion> versions = ListVersions(m_root / "versions");
    const bool known = std::any_of(versions.begin(), versions.end(), [&](const InstalledVersion& other) { return other.version.Text() == m_version; });
    if (use == Bundled::Added || !known) {
        if (m_version != version.Text())
            m_versionBefore = m_version;
        m_version = version.Text();
        SaveState();
        DropOldVersions();
    }
    return {};
}

Result Launcher::CheckVersion(const InstalledVersion& version, Release& release, Job* job) const
{
    std::string text;
    if (!IsFile(version.folder / kReleaseList))
        return {};
    ReadWholeFile(version.folder / kReleaseList, text);
    const Result list = ReadRelease(text, m_releases, release);
    // A version that a newer launcher installed is good all the same.
    if ((!list.Good() && list.code != Code::OldLauncher) || !(release.version == version.version) || release.files.empty())
        return { Code::Damaged, "Version " + version.version.Text() + "'s list of files isn't as it was released." };
    return CheckRelease(release, version.folder, job);
}

Result Launcher::CheckProgram(Job& job) const
{
    const std::optional<InstalledVersion> version = PlayedVersion();
    if (!version)
        return {};
    job.Begin("Checking iwd2r " + version->version.Text(), 0);
    Release release;
    return CheckVersion(*version, release, &job);
}

int Launcher::SaveFormat(const InstalledVersion& version) const
{
    std::string text;
    if (ReadWholeFile(version.folder / kReleaseList, text)) {
        Release release;
        const Result list = ReadRelease(text, m_releases, release);
        return (list.Good() || list.code == Code::OldLauncher) && !release.files.empty() ? release.saveFormat : -1;
    }
    if (!ReadWholeFile(version.folder / kAbout, text))
        return -1;
    const std::optional<Json> json = Json::Parse(text);
    return json ? static_cast<int>((*json)["save_format"].AsInt(-1)) : -1;
}

Result Launcher::LookForUpdate(Job& job, Release& release) const
{
    if (!HasReleases())
        return { Code::NoUpdate, "Updates come with the first release." };
    const Result result = FetchRelease(m_releases, m_system, job, release);
    if (!result.Good() && result.code != Code::OldLauncher)
        return result;
    // Before the first installation, which brings this launcher's own version.
    if (State(Game::Vanilla) == CopyState::None && State(Game::Iwd2ee) == CopyState::None && !(OwnVersion() < release.version))
        return { Code::NoUpdate, "Up to date." };
    for (const InstalledVersion& installed : ListVersions(m_root / "versions")) {
        // An older one is never offered, not even a signed one. The same one
        // is when the installed one is damaged.
        Release there;
        if (release.version < installed.version || (release.version == installed.version && CheckVersion(installed, there, &job).Good()))
            return { Code::NoUpdate, "Up to date." };
    }
    if (job.Stopping())
        return { Code::Stopped, "Stopped." };
    return result;
}

Result Launcher::Update(const Release& release, Job& job)
{
    const std::string name = "version " + release.version.Text();
    FileLock locks[2];
    if (const Result result = TakeGameLocks(locks); !result.Good())
        return result;
    // Once more from its signed text: only that is to be trusted.
    Release sure;
    if (const Result result = ReadRelease(release.text, m_releases, sure); !result.Good())
        return result;
    const std::optional<InstalledVersion> before = PlayedVersion();
    for (const InstalledVersion& installed : ListVersions(m_root / "versions")) {
        Release there;
        if (sure.version < installed.version || (sure.version == installed.version && CheckVersion(installed, there).Good()))
            return { Code::NoUpdate, "There is no newer version than the installed one." };
    }

    const stdfs::path versions = m_root / "versions";
    const stdfs::path target = versions / sure.version.Text();
    stdfs::path fresh = target;
    fresh += kNew;
    stdfs::path old = target;
    old += kOld;
    std::error_code ec;
    stdfs::create_directories(versions, ec);
    DropLeftovers(versions);
    // Parts of an archive nobody asks for any more.
    for (const std::string& file : ListNames(m_root / "downloads")) {
        if (StartsWithNoCase(file, kArchive) && file != sure.archive.name && file != sure.archive.name + ".part")
            stdfs::remove(m_root / "downloads" / FromUtf8(file), ec);
    }

    const uint64_t room = m_system.FreeSpace(m_root);
    const uint64_t needed = sure.archive.size + sure.Bytes();
    if (room < needed)
        return { Code::NoSpace, "Not enough room on this disk for " + name + ": " + SizeText(needed) + " are needed, " + SizeText(room) + " are free." };
    Download download;
    download.name = name;
    download.page = m_releases.page;
    download.url = ReleaseUrl(m_releases, sure, sure.archive.name);
    download.file = sure.archive.name;
    download.size = sure.archive.size;
    download.sha256 = sure.archive.sha256;
    if (const Result result = Fetch(download, m_root / "downloads", m_system, job); !result.Good())
        return result.code == Code::Refused ? Result { Code::Refused, "The file from " + m_releases.page + " isn't the one that was signed for " + name + ", so it wasn't used." } : result;

    const auto giveUp = [&](const Result& result) {
        std::error_code gone;
        stdfs::remove_all(fresh, gone);
        return result;
    };
    UnpackRequest unpack;
    unpack.archive = m_root / "downloads" / FromUtf8(sure.archive.name);
    unpack.folder = fresh;
    bool more = false;
    unpack.choose = [&](const std::string& entry) {
        const std::string name = NameInVersion(entry);
        more = more || sure.Find(name) == nullptr;
        return name;
    };
    if (const Result result = Unpack(unpack, "Unpacking " + name, job); !result.Good())
        return giveUp(result);
    if (more)
        return giveUp({ Code::Refused, "The archive of " + name + " holds files that aren't on its list, so it wasn't used." });
    job.Begin("Checking " + name, sure.Bytes());
    if (const Result result = CheckRelease(sure, fresh, &job); !result.Good())
        return giveUp(result.code == Code::Stopped ? Result { Code::Stopped, "Stopped. You keep the version you have." } : result);
    if (!WriteFileSafely(fresh / kReleaseList, sure.text))
        return giveUp({ Code::WriteFailed, "Can't write in " + ToUtf8(fresh) + "." });
    std::vector<stdfs::path> files;
    for (const ReleaseFile& file : sure.files)
        files.push_back(fresh / FromUtf8(file.name));
    for (const char* program : { kProgramName, kLauncherName })
        MakeStartable(fresh / program);
    // Everything is on the disk before it gets its name.
    FlushFolder(fresh, files);

    // A power cut between any two of these steps leaves a version that
    // plays: the old one until state.json names the new one.
    job.Begin("Switching to " + name, 0, false);
    if (IsFolder(target) && !RenameFolder(target, old, ec)) // a damaged one of the same number
        return giveUp({ Code::WriteFailed, "Can't move " + ToUtf8(target) + " aside. Try again." });
    job.At("away");
    if (!RenameFolder(fresh, target, ec))
        return giveUp({ Code::WriteFailed, "Can't write " + ToUtf8(target) + ". Try again." });
    FlushFolder(versions, {});
    job.At("in place");
    const std::string oldBefore = m_versionBefore;
    const std::string oldVersion = m_version;
    if (before && !(before->version == sure.version))
        m_versionBefore = before->version.Text();
    m_version = sure.version.Text();
    if (!SaveState()) {
        m_version = oldVersion;
        m_versionBefore = oldBefore;
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    }
    job.At("switched");
    stdfs::remove(unpack.archive, ec);
    DropLeftovers(versions);
    DropOldVersions();
    return {};
}

std::optional<InstalledVersion> Launcher::OtherVersion() const
{
    const std::optional<InstalledVersion> played = PlayedVersion();
    std::optional<InstalledVersion> other;
    for (const InstalledVersion& version : ListVersions(m_root / "versions")) {
        if (played && version.version == played->version)
            continue;
        if (!other || version.version.Text() == m_versionBefore || other->version.Text() != m_versionBefore)
            other = version;
    }
    return other;
}

bool Launcher::SavesMayNotLoad() const
{
    const std::optional<InstalledVersion> played = PlayedVersion();
    const std::optional<InstalledVersion> other = OtherVersion();
    if (!played || !other || !(other->version < played->version))
        return false;
    const int format = SaveFormat(*other);
    return format < 0 || format != SaveFormat(*played);
}

Result Launcher::SwitchVersion(Job& job)
{
    FileLock locks[2];
    if (const Result result = TakeGameLocks(locks); !result.Good())
        return result;
    const std::optional<InstalledVersion> played = PlayedVersion();
    const std::optional<InstalledVersion> other = OtherVersion();
    if (!other)
        return { Code::NoProgram, "There is no other version to go to." };
    job.Begin("Checking version " + other->version.Text(), 0);
    Release release;
    if (const Result result = CheckVersion(*other, release, &job); !result.Good())
        return result;
    const std::string oldBefore = m_versionBefore;
    const std::string oldVersion = m_version;
    m_versionBefore = played ? played->version.Text() : std::string();
    m_version = other->version.Text();
    if (!SaveState()) {
        m_version = oldVersion;
        m_versionBefore = oldBefore;
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    }
    return {};
}

void Launcher::DropOldVersions() const
{
    for (const InstalledVersion& version : ListVersions(m_root / "versions")) {
        const std::string text = version.version.Text();
        // Not under the feet of the launcher that is running from it.
        if (text == m_version || text == m_versionBefore || IsInside(OwnProgram(), version.folder))
            continue;
        stdfs::path old = version.folder;
        old += kOld;
        std::error_code ec;
        stdfs::rename(version.folder, old, ec);
        if (!ec)
            stdfs::remove_all(old, ec);
    }
}

}
