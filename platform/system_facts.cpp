#include "platform/system_facts.h"

#ifdef _WIN32
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <pwd.h>
#include <sys/utsname.h>
#include <unistd.h>
#endif

#include <cstdlib>
#include <fstream>
#include <vector>

namespace platform::system_facts {

namespace {

    void Add(std::vector<std::string>& to, const std::string& text)
    {
        if (!text.empty())
            to.push_back(text);
    }

#ifdef _WIN32

    std::string Utf8(const wchar_t* text)
    {
        char out[4096] = "";
        WideCharToMultiByte(CP_UTF8, 0, text, -1, out, sizeof(out), nullptr, nullptr);
        out[sizeof(out) - 1] = '\0';
        return out;
    }

    std::wstring Variable(const wchar_t* name)
    {
        wchar_t text[2048] = L"";
        const DWORD n = GetEnvironmentVariableW(name, text, 2048);
        return n > 0 && n < 2048 ? text : L"";
    }

#else

    std::string Variable(const char* name)
    {
        const char* const text = std::getenv(name);
        return text ? text : "";
    }

#endif

}

std::string System()
{
#ifdef _WIN32
    // GetVersionEx answers for old Windows versions; ntdll tells the truth.
    std::string name = "Windows";
    const HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
    if (ntdll == nullptr)
        return name;
    OSVERSIONINFOW info = {};
    info.dwOSVersionInfoSize = sizeof(info);
    using VersionFn = LONG(WINAPI*)(OSVERSIONINFOW*);
    const VersionFn version = reinterpret_cast<VersionFn>(reinterpret_cast<void*>(GetProcAddress(ntdll, "RtlGetVersion")));
    if (version != nullptr && version(&info) == 0)
        name += " " + std::to_string(info.dwMajorVersion) + "." + std::to_string(info.dwMinorVersion) + "." + std::to_string(info.dwBuildNumber);
    if (GetProcAddress(ntdll, "wine_get_version") != nullptr)
        name += " (Wine)";
    return name;
#else
    utsname name = {};
    if (uname(&name) != 0)
        return "unknown";
    std::string text = std::string(name.sysname) + " " + name.release + " " + name.machine;
    std::ifstream release("/etc/os-release");
    const std::string key = "PRETTY_NAME=";
    for (std::string line; std::getline(release, line);) {
        if (line.compare(0, key.size(), key) != 0)
            continue;
        line.erase(0, key.size());
        if (line.size() >= 2 && line.front() == '"' && line.back() == '"')
            line = line.substr(1, line.size() - 2);
        text += ", " + line;
    }
    return text;
#endif
}

std::string GraphicsCards()
{
    std::string cards;
#ifdef _WIN32
    DISPLAY_DEVICEW device = {};
    device.cb = sizeof(device);
    for (DWORD i = 0; EnumDisplayDevicesW(nullptr, i, &device, 0); i++) {
        const std::string name = Utf8(device.DeviceString);
        // One entry for each output of a card.
        if (!name.empty() && cards.find(name) == std::string::npos)
            cards += (cards.empty() ? "" : ", ") + name;
        device.cb = sizeof(device);
    }
#endif
    return cards;
}

bug_report::Private Names()
{
    bug_report::Private names;
#ifdef _WIN32
    const std::wstring home = Variable(L"USERPROFILE");
    Add(names.homes, Utf8(home.c_str()));
    wchar_t text[2048] = L"";
    DWORD n = GetShortPathNameW(home.c_str(), text, 2048);
    if (n > 0 && n < 2048)
        Add(names.homes, Utf8(text));
    Add(names.accounts, Utf8(Variable(L"USERNAME").c_str()));
    n = 2048;
    if (GetUserNameW(text, &n))
        Add(names.accounts, Utf8(text));
#else
    Add(names.homes, Variable("HOME"));
    Add(names.accounts, Variable("USER"));
    if (const passwd* const user = getpwuid(getuid())) {
        Add(names.homes, user->pw_dir ? user->pw_dir : "");
        Add(names.accounts, user->pw_name ? user->pw_name : "");
    }
#endif
    // The folder is often named after the account.
    for (const std::string& path : names.homes) {
        const size_t slash = path.find_last_of("/\\");
        if (slash != std::string::npos)
            Add(names.accounts, path.substr(slash + 1));
    }
    return names;
}

}
