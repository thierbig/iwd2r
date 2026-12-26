// The launcher's folder and everything it does there: install, repair, start
// the game, settings, the crash report. No window: the window and the
// unattended runs call this.
//
//   versions/1.0.3/      the game program, one folder per version
//   games/vanilla/       the copy of the player's game
//   games/vanilla.files  what was copied, with sizes and hashes
//   logs/, reports/      what the game printed, saved crash reports
//   settings.json        the choices made
//   state.json           how far the installation is, the last run
#pragma once

#include "launcher/core/copy.h"
#include "launcher/core/game_check.h"
#include "launcher/core/job.h"
#include "launcher/core/lock.h"
#include "launcher/core/result.h"
#include "launcher/core/settings.h"
#include "launcher/core/system.h"
#include "launcher/core/version.h"

#include <optional>
#include <string>

namespace launcher {

enum class CopyState { None,
    Unfinished,
    Ready };

struct InstallRequest {
    std::string source; // the player's game, UTF-8
    bool withSaves = false;
    bool allowMods = false; // the player knows it has mods
    Settings settings;
    // A new copy takes the game's own auto-pause from the player's INI
    // unless the player chose some.
    bool keepPause = true;
};

struct LastRun {
    std::string started; // TimeStamp(); empty when the game never ran
    std::string log; // UTF-8 path
    int exitCode = 0;
    bool crashed = false;
    std::string how; // "signal 11"
    std::string report; // where the player saved the report, if he did
    bool seen = false; // the player was told about this crash
};

class Launcher {
public:
    Launcher(stdfs::path root, System& system);

    // Makes the folder, takes its lock (one launcher at a time) and reads
    // what is there. Everything else needs this first.
    Result Open();

    const stdfs::path& Root() const { return m_root; }
    stdfs::path GameFolder() const { return m_root / "games" / "vanilla"; }

    CopyState State() const { return m_state; }
    const std::string& Source() const { return m_source; }
    bool WithSaves() const { return m_withSaves; }
    bool Modded() const { return m_modded; }
    const LastRun& Last() const { return m_last; }

    // The program to add to versions/ when it differs from what is there: the
    // one that came with the launcher. Empty for none.
    void SetBundledProgram(const stdfs::path& program) { m_bundled = program; }
    void SetDesktop(const ScreenSize& desktop) { m_desktop = desktop; }
    // The version Play starts, or nothing.
    std::optional<InstalledVersion> PlayedVersion() const;

    // The saved choices, with what the game's INI says now on top.
    Settings CurrentSettings() const;
    Result SaveSettings(const Settings& settings);

    // Copies the game, or goes on with an unfinished copy. On a finished one
    // it only adds what is missing.
    Result Install(const InstallRequest& request, Job& job);
    Result Repair(Job& job, RepairReport& report);
    // Starts the game and waits until it has ended.
    Result Play(Job& job);

    // Writes the last run's report to reports/ and says where.
    Result SaveReport(std::string& path);
    void CrashSeen();

private:
    stdfs::path ListFile() const { return m_root / "games" / "vanilla.files"; }
    stdfs::path IniPath() const;
    Result WriteIni(const Settings& settings) const;
    Result TakeGameLock(FileLock& lock) const;
    Result AddProgram();
    bool SaveState() const;
    void ReadState();
    void DropOldLogs() const;

    stdfs::path m_root;
    System& m_system;
    FileLock m_lock;
    stdfs::path m_bundled;
    ScreenSize m_desktop;

    CopyState m_state = CopyState::None;
    std::string m_source;
    bool m_withSaves = false;
    bool m_modded = false;
    std::string m_version;
    LastRun m_last;
    Json m_settings = Json::Object();
};

// The launcher's own version, which is also the bundled program's.
Version OwnVersion();
std::string OwnVersionText(); // "iwd2r 0.1.0 1a2b3c4"

// Where the launcher works: the folder it lies in when its settings are
// there, the folder the player chose, or DefaultRoot().
stdfs::path ChosenRoot();
Result RememberRoot(const stdfs::path& root);

// The iwd2r program beside the launcher, or empty.
stdfs::path BundledProgram();

}
