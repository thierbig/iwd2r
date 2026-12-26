#include "launcher/core/process.h"

#include <algorithm>
#include <cerrno>
#include <cstring>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#else
#include <csignal>
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>

extern char** environ;
#endif

namespace launcher {

#ifdef _WIN32

namespace {

    std::string LastErrorText()
    {
        const DWORD error = GetLastError();
        wchar_t text[512];
        const DWORD length = FormatMessageW(FORMAT_MESSAGE_FROM_SYSTEM | FORMAT_MESSAGE_IGNORE_INSERTS, nullptr, error, 0, text, static_cast<DWORD>(sizeof(text) / sizeof(text[0])), nullptr);
        return length > 0 ? Trim(ToUtf8(stdfs::path(std::wstring(text, length)))) : "error " + std::to_string(error);
    }

    // Our environment with the request's variables in it, as the double-NUL
    // block CreateProcessW takes.
    std::wstring EnvironmentBlock(const ProcessRequest& request)
    {
        std::vector<std::wstring> entries;
        if (wchar_t* const block = GetEnvironmentStringsW()) {
            for (const wchar_t* entry = block; *entry != L'\0'; entry += std::wcslen(entry) + 1)
                entries.emplace_back(entry);
            FreeEnvironmentStringsW(block);
        }
        for (const auto& variable : request.variables) {
            const std::wstring name = FromUtf8(variable.first).native() + L"=";
            entries.erase(std::remove_if(entries.begin(), entries.end(), [&](const std::wstring& entry) { return _wcsnicmp(entry.c_str(), name.c_str(), name.size()) == 0; }), entries.end());
            entries.push_back(name + FromGamePath(variable.second).native());
        }
        std::sort(entries.begin(), entries.end(), [](const std::wstring& a, const std::wstring& b) { return _wcsicmp(a.c_str(), b.c_str()) < 0; });
        std::wstring text;
        for (const std::wstring& entry : entries)
            text += entry + L'\0';
        return text + L'\0';
    }

    // An inheritable copy of a handle, closed at the end.
    class Inherited {
    public:
        explicit Inherited(HANDLE handle)
        {
            if (handle == nullptr || handle == INVALID_HANDLE_VALUE
                || !DuplicateHandle(GetCurrentProcess(), handle, GetCurrentProcess(), &m_handle, 0, TRUE, DUPLICATE_SAME_ACCESS))
                m_handle = nullptr;
        }
        ~Inherited()
        {
            if (m_handle != nullptr)
                CloseHandle(m_handle);
        }
        Inherited(const Inherited&) = delete;
        Inherited& operator=(const Inherited&) = delete;
        HANDLE get() const { return m_handle; }

    private:
        HANDLE m_handle = nullptr;
    };

}

ProcessEnd RunProcess(const ProcessRequest& request)
{
    ProcessEnd end;
    const HANDLE file = CreateFileW(request.log.c_str(), GENERIC_WRITE, FILE_SHARE_READ, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    const HANDLE nothing = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, 0, nullptr);
    {
        const Inherited log(file);
        const Inherited input(nothing);
        const Inherited lock(request.lock != nullptr && request.lock->Holds() ? request.lock->handle() : nullptr);

        // Only these handles go to the child, not every inheritable one.
        std::vector<HANDLE> handles;
        for (const HANDLE handle : { log.get(), input.get(), lock.get() }) {
            if (handle != nullptr)
                handles.push_back(handle);
        }
        SIZE_T size = 0;
        InitializeProcThreadAttributeList(nullptr, 1, 0, &size);
        std::vector<unsigned char> room(size);
        STARTUPINFOEXW start = {};
        start.StartupInfo.cb = sizeof(start);
        start.StartupInfo.dwFlags = STARTF_USESTDHANDLES;
        start.StartupInfo.hStdInput = input.get();
        start.StartupInfo.hStdOutput = log.get();
        start.StartupInfo.hStdError = log.get();
        start.lpAttributeList = reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(room.data());
        if (!InitializeProcThreadAttributeList(start.lpAttributeList, 1, 0, &size)) {
            end.error = LastErrorText();
        } else {
            UpdateProcThreadAttribute(start.lpAttributeList, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST, handles.data(), handles.size() * sizeof(HANDLE), nullptr, nullptr);
            std::wstring command = L"\"" + request.program.native() + L"\"";
            std::wstring variables = EnvironmentBlock(request);
            PROCESS_INFORMATION process = {};
            // The game is a console program; no console window for it.
            const DWORD flags = CREATE_NO_WINDOW | CREATE_UNICODE_ENVIRONMENT | EXTENDED_STARTUPINFO_PRESENT;
            if (CreateProcessW(request.program.c_str(), command.data(), nullptr, nullptr, TRUE, flags, variables.data(), request.folder.c_str(), &start.StartupInfo, &process)) {
                end.started = true;
                WaitForSingleObject(process.hProcess, INFINITE);
                DWORD code = 0;
                GetExitCodeProcess(process.hProcess, &code);
                CloseHandle(process.hThread);
                CloseHandle(process.hProcess);
                end.exitCode = static_cast<int>(code);
                // An unhandled exception's code is the exit code; closing
                // the console or the session gives the last one.
                end.crashed = code >= 0xC0000000u && code != 0xC000013Au;
                if (end.crashed) {
                    char text[32];
                    std::snprintf(text, sizeof(text), "error 0x%08lX", static_cast<unsigned long>(code));
                    end.how = text;
                }
            } else {
                end.error = LastErrorText();
            }
            DeleteProcThreadAttributeList(start.lpAttributeList);
        }
    }
    if (file != INVALID_HANDLE_VALUE)
        CloseHandle(file);
    if (nothing != INVALID_HANDLE_VALUE)
        CloseHandle(nothing);
    return end;
}

#else

ProcessEnd RunProcess(const ProcessRequest& request)
{
    ProcessEnd end;
    // Everything is made ready before the fork: after it the child of a
    // program with threads may only make system calls.
    std::vector<std::string> entries;
    for (char** entry = environ; *entry != nullptr; ++entry) {
        const std::string text = *entry;
        const std::string name = text.substr(0, text.find('='));
        const bool replaced = std::any_of(request.variables.begin(), request.variables.end(), [&](const auto& variable) { return variable.first == name; });
        if (!replaced)
            entries.push_back(text);
    }
    for (const auto& variable : request.variables)
        entries.push_back(variable.first + "=" + variable.second);
    std::vector<char*> environment;
    for (std::string& entry : entries)
        environment.push_back(entry.data());
    environment.push_back(nullptr);
    std::string program = request.program.native();
    const std::string folder = request.folder.native();
    char* const arguments[] = { program.data(), nullptr };

    const int log = ::open(request.log.c_str(), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    const int nothing = ::open("/dev/null", O_RDWR | O_CLOEXEC);
    const int lock = request.lock != nullptr && request.lock->Holds() ? request.lock->handle() : -1;
    // Tells us when exec fails: it closes by itself when exec works.
    int report[2] = { -1, -1 };
    if (::pipe(report) != 0) {
        end.error = std::strerror(errno);
    } else {
        ::fcntl(report[0], F_SETFD, FD_CLOEXEC);
        ::fcntl(report[1], F_SETFD, FD_CLOEXEC);
        const pid_t child = ::fork();
        if (child == 0) {
            const int output = log >= 0 ? log : nothing;
            ::dup2(nothing, 0);
            ::dup2(output, 1);
            ::dup2(output, 2);
            if (lock >= 0)
                ::fcntl(lock, F_SETFD, 0);
            if (::chdir(folder.c_str()) == 0)
                ::execve(program.c_str(), arguments, environment.data());
            const int error = errno;
            const ssize_t sent = ::write(report[1], &error, sizeof(error));
            ::_exit(sent == static_cast<ssize_t>(sizeof(error)) ? 127 : 126);
        }
        ::close(report[1]);
        if (child < 0) {
            end.error = std::strerror(errno);
        } else {
            int error = 0;
            ssize_t got = 0;
            do
                got = ::read(report[0], &error, sizeof(error));
            while (got < 0 && errno == EINTR);
            int status = 0;
            while (::waitpid(child, &status, 0) < 0 && errno == EINTR) { }
            if (got == static_cast<ssize_t>(sizeof(error))) {
                end.error = std::strerror(error);
            } else {
                end.started = true;
                if (WIFSIGNALED(status)) {
                    const int signal = WTERMSIG(status);
                    end.exitCode = 128 + signal;
                    // Someone asking it to end is not a crash.
                    end.crashed = signal != SIGTERM && signal != SIGINT && signal != SIGHUP && signal != SIGKILL;
                    end.how = "signal " + std::to_string(signal);
                } else {
                    end.exitCode = WEXITSTATUS(status);
                }
            }
        }
        ::close(report[0]);
    }
    if (log >= 0)
        ::close(log);
    if (nothing >= 0)
        ::close(nothing);
    return end;
}

#endif

}
