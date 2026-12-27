#include "launcher/core/system.h"

#include "launcher/core/game_check.h"
#include "launcher/core/json.h"

#include <algorithm>
#include <cstdlib>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#else
#include <sys/utsname.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
#endif

namespace launcher {

namespace {

    // Wine prefixes below folder, one per child: <folder>/<name>/drive_c and
    // <folder>/<name>/pfx/drive_c.
    void AddPrefixes(const stdfs::path& folder, std::vector<stdfs::path>& shelves)
    {
        for (const std::string& name : ListNames(folder)) {
            for (const stdfs::path& drive : { folder / FromUtf8(name) / "drive_c", folder / FromUtf8(name) / "pfx" / "drive_c" }) {
                if (!IsFolder(drive))
                    continue;
                for (const stdfs::path& shelf : DriveShelves(drive))
                    shelves.push_back(shelf);
            }
        }
    }

#ifdef _WIN32

    std::wstring Variable(const wchar_t* name)
    {
        const DWORD length = GetEnvironmentVariableW(name, nullptr, 0);
        if (length == 0)
            return {};
        std::wstring value(length, L'\0');
        value.resize(GetEnvironmentVariableW(name, value.data(), length));
        return value;
    }

    // The "path" value of every game below GOG.com\Games.
    void AddGogEntries(HKEY root, const wchar_t* key, REGSAM view, std::vector<stdfs::path>& folders)
    {
        HKEY games = nullptr;
        if (RegOpenKeyExW(root, key, 0, KEY_READ | view, &games) != ERROR_SUCCESS)
            return;
        for (DWORD index = 0;; ++index) {
            wchar_t name[256];
            DWORD length = static_cast<DWORD>(sizeof(name) / sizeof(name[0]));
            const LSTATUS status = RegEnumKeyExW(games, index, name, &length, nullptr, nullptr, nullptr, nullptr);
            if (status == ERROR_NO_MORE_ITEMS)
                break;
            if (status != ERROR_SUCCESS)
                continue;
            HKEY game = nullptr;
            if (RegOpenKeyExW(games, name, 0, KEY_READ | view, &game) != ERROR_SUCCESS)
                continue;
            wchar_t path[2048];
            DWORD size = static_cast<DWORD>(sizeof(path) - sizeof(path[0]));
            DWORD type = 0;
            if (RegQueryValueExW(game, L"path", nullptr, &type, reinterpret_cast<BYTE*>(path), &size) == ERROR_SUCCESS && type == REG_SZ) {
                path[size / sizeof(path[0])] = L'\0';
                folders.emplace_back(path);
            }
            RegCloseKey(game);
        }
        RegCloseKey(games);
    }

    class ThisComputer : public System {
    public:
        std::vector<stdfs::path> NamedGames() override
        {
            std::vector<stdfs::path> folders;
            AddGogEntries(HKEY_LOCAL_MACHINE, L"SOFTWARE\\GOG.com\\Games", KEY_WOW64_32KEY, folders);
            AddGogEntries(HKEY_LOCAL_MACHINE, L"SOFTWARE\\GOG.com\\Games", KEY_WOW64_64KEY, folders);
            AddGogEntries(HKEY_CURRENT_USER, L"SOFTWARE\\GOG.com\\Games", 0, folders);
            return folders;
        }

        std::vector<stdfs::path> GameShelves() override
        {
            std::vector<stdfs::path> shelves;
            const DWORD drives = GetLogicalDrives();
            for (int i = 2; i < 26; ++i) {
                if ((drives & (1u << i)) == 0)
                    continue;
                const std::wstring root = std::wstring(1, static_cast<wchar_t>(L'A' + i)) + L":\\";
                // Network drives may take many seconds to answer.
                if (GetDriveTypeW(root.c_str()) != DRIVE_FIXED)
                    continue;
                for (const stdfs::path& shelf : DriveShelves(root))
                    shelves.push_back(shelf);
            }
            return shelves;
        }

        uint64_t FreeSpace(const stdfs::path& folder) override;
        Http& Web() override { return *m_web; }

    private:
        std::unique_ptr<Http> m_web = RealHttp();
    };

#else

    class ThisComputer : public System {
    public:
        std::vector<stdfs::path> NamedGames() override
        {
            return HeroicGames(HomeFolder());
        }

        std::vector<stdfs::path> GameShelves() override
        {
            std::vector<stdfs::path> shelves = HomeShelves(HomeFolder());
            // Windows' drives, as WSL shows them.
            for (const std::string& name : ListNames("/mnt")) {
                if (name.size() != 1)
                    continue;
                for (const stdfs::path& shelf : DriveShelves(stdfs::path("/mnt") / name))
                    shelves.push_back(shelf);
            }
            return shelves;
        }

        uint64_t FreeSpace(const stdfs::path& folder) override;
        Http& Web() override { return *m_web; }

    private:
        std::unique_ptr<Http> m_web = RealHttp();
    };

#endif

    uint64_t ThisComputer::FreeSpace(const stdfs::path& folder)
    {
        std::error_code ec;
        stdfs::path existing = stdfs::absolute(folder, ec);
        while (!stdfs::exists(existing, ec) && existing.has_relative_path())
            existing = existing.parent_path();
        const stdfs::space_info room = stdfs::space(existing, ec);
        return ec ? 0 : static_cast<uint64_t>(room.available);
    }

}

std::unique_ptr<System> RealSystem()
{
    return std::make_unique<ThisComputer>();
}

std::vector<stdfs::path> DriveShelves(const stdfs::path& drive)
{
    std::vector<stdfs::path> shelves;
    for (const char* place : { "GOG Games", "Games", "GOG Galaxy/Games", "Program Files (x86)/GOG Galaxy/Games", "Program Files/GOG Galaxy/Games",
             "Program Files (x86)/GOG.com", "Program Files (x86)/Black Isle", "Program Files/Black Isle", "Program Files (x86)", "Program Files" })
        shelves.push_back(drive / FromUtf8(place));
    // The game may also lie at the top of the drive.
    shelves.push_back(drive);
    return shelves;
}

std::vector<stdfs::path> HomeShelves(const stdfs::path& home)
{
    if (home.empty())
        return {};
    std::vector<stdfs::path> shelves {
        home / "GOG Games", // GOG's Linux installers, Minigalaxy
        home / "Games", // Lutris, Heroic
        home / "Games" / "Heroic",
        home / ".local" / "share" / "Steam" / "steamapps" / "common",
        home / ".steam" / "steam" / "steamapps" / "common",
        home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam" / "steamapps" / "common",
        home / "Applications", // macOS
        home,
    };
    for (const stdfs::path& shelf : DriveShelves(home / ".wine" / "drive_c"))
        shelves.push_back(shelf);
    for (const stdfs::path& prefixes : {
             home / "Games", // Lutris: ~/Games/<name>/drive_c
             home / "Games" / "Heroic" / "Prefixes",
             home / "Games" / "Heroic" / "Prefixes" / "default",
             home / ".local" / "share" / "wineprefixes",
             home / ".local" / "share" / "bottles" / "bottles",
             home / ".var" / "app" / "com.usebottles.bottles" / "data" / "bottles" / "bottles",
             home / ".PlayOnLinux" / "wineprefix",
             home / ".local" / "share" / "Steam" / "steamapps" / "compatdata",
             home / ".steam" / "steam" / "steamapps" / "compatdata",
             home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam" / "steamapps" / "compatdata",
         })
        AddPrefixes(prefixes, shelves);
    return shelves;
}

std::vector<stdfs::path> HeroicGames(const stdfs::path& home)
{
    std::vector<stdfs::path> folders;
    for (const stdfs::path& config : {
             home / ".config" / "heroic",
             home / ".var" / "app" / "com.heroicgameslauncher.hgl" / "config" / "heroic",
             home / "Library" / "Application Support" / "heroic",
         }) {
        std::string text;
        if (!ReadWholeFile(config / "gog_store" / "installed.json", text))
            continue;
        const std::optional<Json> list = Json::Parse(text);
        if (!list)
            continue;
        for (const Json& game : (*list)["installed"].Items()) {
            const std::string folder = game["install_path"].AsText();
            if (!folder.empty())
                folders.push_back(FromUtf8(folder));
        }
    }
    return folders;
}

std::vector<stdfs::path> FindGames(System& system)
{
    std::vector<stdfs::path> games;
    std::vector<stdfs::path> seen;
    const auto add = [&](const stdfs::path& folder) {
        if (!LooksLikeGame(folder))
            return;
        std::error_code ec;
        const stdfs::path real = stdfs::weakly_canonical(folder, ec);
        for (const stdfs::path& other : seen) {
            if (other == real || EqualsNoCase(ToUtf8(other), ToUtf8(real)))
                return;
        }
        seen.push_back(real);
        games.push_back(folder);
    };
    for (const stdfs::path& folder : system.NamedGames())
        add(folder);
    for (const stdfs::path& shelf : system.GameShelves()) {
        for (const std::string& name : ListNames(shelf)) {
            const stdfs::path child = shelf / FromUtf8(name);
            if (!name.empty() && name[0] != '.' && IsFolder(child))
                add(child);
        }
    }
    return games;
}

stdfs::path HomeFolder()
{
#ifdef _WIN32
    return stdfs::path(Variable(L"USERPROFILE"));
#else
    const char* home = std::getenv("HOME");
    return home != nullptr ? stdfs::path(home) : stdfs::path();
#endif
}

stdfs::path DefaultRoot()
{
#ifdef _WIN32
    const std::wstring local = Variable(L"LOCALAPPDATA");
    return (local.empty() ? HomeFolder() : stdfs::path(local)) / L"iwd2r";
#elif defined(__APPLE__)
    return HomeFolder() / "Library" / "Application Support" / "iwd2r";
#else
    // Not "iwd2r": the project's own tools keep their data there.
    const char* data = std::getenv("XDG_DATA_HOME");
    return (data != nullptr && *data == '/' ? stdfs::path(data) : HomeFolder() / ".local" / "share") / "iwd2r-launcher";
#endif
}

stdfs::path OwnProgram()
{
#ifdef _WIN32
    std::wstring name(32768, L'\0');
    name.resize(GetModuleFileNameW(nullptr, name.data(), static_cast<DWORD>(name.size())));
    return stdfs::path(name);
#elif defined(__APPLE__)
    char name[4096];
    uint32_t size = sizeof(name);
    std::error_code ec;
    return _NSGetExecutablePath(name, &size) == 0 ? stdfs::weakly_canonical(name, ec) : stdfs::path();
#else
    std::error_code ec;
    return stdfs::read_symlink("/proc/self/exe", ec);
#endif
}

std::string SystemName()
{
#ifdef _WIN32
    // GetVersionEx answers for old Windows versions; ntdll tells the truth.
    OSVERSIONINFOW info = {};
    info.dwOSVersionInfoSize = sizeof(info);
    using RtlGetVersionFn = LONG(WINAPI*)(OSVERSIONINFOW*);
    const HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
    const RtlGetVersionFn version = ntdll != nullptr ? reinterpret_cast<RtlGetVersionFn>(reinterpret_cast<void*>(GetProcAddress(ntdll, "RtlGetVersion"))) : nullptr;
    if (version == nullptr || version(&info) != 0)
        return "Windows";
    return "Windows " + std::to_string(info.dwMajorVersion) + "." + std::to_string(info.dwMinorVersion) + "." + std::to_string(info.dwBuildNumber);
#else
    utsname name = {};
    if (uname(&name) != 0)
        return "unknown";
    return std::string(name.sysname) + " " + name.release + " " + name.machine;
#endif
}

}
