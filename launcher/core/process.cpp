#include "launcher/core/process.h"

#include <algorithm>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstring>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#else
#include <csignal>
#include <fcntl.h>
#include <sys/wait.h>
#include <thread>
#include <unistd.h>
#ifdef __linux__
#include <sys/prctl.h>
#endif

extern char** environ;
#endif

namespace launcher {

namespace {

    // How long a program has done nothing: the time it has used stands still,
    // and no program it started runs. One that waits for a key looks so.
    class Idle {
    public:
        // used is the processor time so far, in any unit; below 0 while
        // something else runs for it.
        double Note(int64_t used)
        {
            const auto now = std::chrono::steady_clock::now();
            if (used < 0 || used != m_used)
                m_since = now;
            m_used = used;
            return std::chrono::duration<double>(now - m_since).count();
        }

        void Again() { m_since = std::chrono::steady_clock::now(); }

    private:
        int64_t m_used = -1;
        std::chrono::steady_clock::time_point m_since = std::chrono::steady_clock::now();
    };

}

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

    // One argument the way a Windows program takes its command line apart.
    std::wstring Quoted(const std::wstring& text)
    {
        if (!text.empty() && text.find_first_of(L" \t\"") == std::wstring::npos)
            return text;
        std::wstring quoted = L"\"";
        size_t slashes = 0;
        for (const wchar_t c : text) {
            if (c == L'"')
                quoted.append(slashes + 1, L'\\');
            slashes = c == L'\\' ? slashes + 1 : 0;
            quoted += c;
        }
        quoted.append(slashes, L'\\');
        return quoted + L'"';
    }

    // Whether the group is the program alone. Windows gives every console
    // program a conhost.exe, which is in the group and does nothing by itself.
    bool Alone(HANDLE group, DWORD program)
    {
        struct {
            JOBOBJECT_BASIC_PROCESS_ID_LIST list;
            ULONG_PTR more[63];
        } all = {};
        if (!QueryInformationJobObject(group, JobObjectBasicProcessIdList, &all, sizeof(all), nullptr))
            return false;
        for (DWORD i = 0; i < all.list.NumberOfProcessIdsInList; ++i) {
            const DWORD id = static_cast<DWORD>(all.list.ProcessIdList[i]);
            if (id == program)
                continue;
            const HANDLE process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, id);
            if (process == nullptr)
                continue; // gone by now
            wchar_t path[1024];
            DWORD length = static_cast<DWORD>(sizeof(path) / sizeof(path[0]));
            const bool known = QueryFullProcessImageNameW(process, 0, path, &length) != 0;
            CloseHandle(process);
            if (known && !EqualsNoCase(ToUtf8(stdfs::path(std::wstring(path, length)).filename()), "conhost.exe"))
                return false;
        }
        return true;
    }

    int64_t TimeUsed(HANDLE group, DWORD program)
    {
        JOBOBJECT_BASIC_AND_IO_ACCOUNTING_INFORMATION all = {};
        if (group == nullptr || !QueryInformationJobObject(group, JobObjectBasicAndIoAccountingInformation, &all, sizeof(all), nullptr) || !Alone(group, program))
            return -1;
        // What it read and wrote counts as well: a slow disk isn't a pause.
        return static_cast<int64_t>(all.BasicInfo.TotalUserTime.QuadPart + all.BasicInfo.TotalKernelTime.QuadPart) + static_cast<int64_t>(all.IoInfo.ReadOperationCount + all.IoInfo.WriteOperationCount + all.IoInfo.OtherOperationCount);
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
    HANDLE nothing = INVALID_HANDLE_VALUE;
    HANDLE keyboard = nullptr;
    const bool types = request.job != nullptr && request.type && CreatePipe(&nothing, &keyboard, nullptr, 65536);
    if (!types)
        nothing = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, 0, nullptr);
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
            for (const std::string& argument : request.arguments)
                command += L" " + Quoted(FromUtf8(argument).native());
            std::wstring variables = EnvironmentBlock(request);
            // A helper runs in a group of its own that ends with its handle.
            const HANDLE group = request.job != nullptr ? CreateJobObjectW(nullptr, nullptr) : nullptr;
            if (group != nullptr) {
                JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits = {};
                limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
                SetInformationJobObject(group, JobObjectExtendedLimitInformation, &limits, sizeof(limits));
            }
            PROCESS_INFORMATION process = {};
            // The game is a console program; no console window for it.
            const DWORD flags = CREATE_NO_WINDOW | CREATE_UNICODE_ENVIRONMENT | EXTENDED_STARTUPINFO_PRESENT | (group != nullptr ? CREATE_SUSPENDED : 0);
            if (CreateProcessW(request.program.c_str(), command.data(), nullptr, nullptr, TRUE, flags, variables.data(), request.folder.c_str(), &start.StartupInfo, &process)) {
                end.started = true;
                if (group != nullptr) {
                    AssignProcessToJobObject(group, process.hProcess);
                    ResumeThread(process.hThread);
                }
                Idle idle;
                while (WaitForSingleObject(process.hProcess, request.job != nullptr ? 200 : INFINITE) == WAIT_TIMEOUT) {
                    if (request.watch)
                        request.watch();
                    if (types) {
                        const std::string text = request.type(idle.Note(TimeUsed(group, process.dwProcessId)));
                        DWORD written = 0;
                        if (!text.empty()) {
                            WriteFile(keyboard, text.data(), static_cast<DWORD>(text.size()), &written, nullptr);
                            idle.Again();
                        }
                    }
                    if (request.job->Stopping() && !end.stopped) {
                        end.stopped = true;
                        TerminateJobObject(group, 1);
                        TerminateProcess(process.hProcess, 1);
                    }
                }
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
            if (group != nullptr)
                CloseHandle(group);
            DeleteProcThreadAttributeList(start.lpAttributeList);
        }
    }
    if (file != INVALID_HANDLE_VALUE)
        CloseHandle(file);
    if (nothing != INVALID_HANDLE_VALUE)
        CloseHandle(nothing);
    if (keyboard != nullptr)
        CloseHandle(keyboard);
    return end;
}

std::string BecomeProgram(const stdfs::path& program, const std::vector<std::string>& arguments)
{
    std::wstring command = Quoted(program.native());
    for (const std::string& argument : arguments)
        command += L" " + Quoted(FromUtf8(argument).native());
    STARTUPINFOW start = {};
    start.cb = sizeof(start);
    PROCESS_INFORMATION process = {};
    if (!CreateProcessW(program.c_str(), command.data(), nullptr, nullptr, FALSE, 0, nullptr, nullptr, &start, &process))
        return "error " + std::to_string(GetLastError());
    // The player started us just now; its window should come to the front.
    AllowSetForegroundWindow(process.dwProcessId);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return {};
}

#else

namespace {

    int64_t TimeUsed(pid_t child)
    {
#ifdef __linux__
        const std::string folder = "/proc/" + std::to_string(child);
        std::string text;
        if (ReadWholeFile(folder + "/task/" + std::to_string(child) + "/children", text) && !Trim(text).empty())
            return -1;
        ReadWholeFile(folder + "/stat", text);
        // The fields after the name, which may hold anything: the state is the
        // first, the times are the 12th and the 13th.
        const size_t name = text.rfind(')');
        if (name == std::string::npos)
            return -1;
        char state = 0;
        long long user = 0;
        long long system = 0;
        if (std::sscanf(text.c_str() + name + 1, " %c %*d %*d %*d %*d %*d %*u %*u %*u %*u %*u %lld %lld", &state, &user, &system) != 3 || state != 'S')
            return -1;
        return user + system;
#else
        // Not known: only what it prints tells then.
        (void)child;
        return 0;
#endif
    }

}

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
    std::vector<std::string> words = request.arguments;
    std::vector<char*> arguments { program.data() };
    for (std::string& word : words)
        arguments.push_back(word.data());
    arguments.push_back(nullptr);
    const bool helper = request.job != nullptr;

    const int log = ::open(request.log.c_str(), O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    const int nothing = ::open("/dev/null", O_RDWR | O_CLOEXEC);
    int keyboard[2] = { -1, -1 };
    if (helper && request.type && ::pipe(keyboard) == 0) {
        for (const int side : keyboard)
            ::fcntl(side, F_SETFD, FD_CLOEXEC);
        // Writing to a program that has just ended is no reason to end too.
        ::signal(SIGPIPE, SIG_IGN);
        ::fcntl(keyboard[1], F_SETFL, O_NONBLOCK);
    }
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
            // A helper leads a group of its own, so that its children end
            // with it.
            if (helper) {
                ::setpgid(0, 0);
#ifdef __linux__
                ::prctl(PR_SET_PDEATHSIG, SIGKILL);
#endif
            }
            const int output = log >= 0 ? log : nothing;
            ::dup2(keyboard[0] >= 0 ? keyboard[0] : nothing, 0);
            ::signal(SIGPIPE, SIG_DFL);
            ::dup2(output, 1);
            ::dup2(output, 2);
            if (lock >= 0)
                ::fcntl(lock, F_SETFD, 0);
            if (::chdir(folder.c_str()) == 0)
                ::execve(program.c_str(), arguments.data(), environment.data());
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
            if (!helper) {
                while (::waitpid(child, &status, 0) < 0 && errno == EINTR) { }
            } else {
                Idle idle;
                while (::waitpid(child, &status, WNOHANG) == 0) {
                    std::this_thread::sleep_for(std::chrono::milliseconds(100));
                    if (request.watch)
                        request.watch();
                    if (keyboard[1] >= 0) {
                        const std::string text = request.type(idle.Note(TimeUsed(child)));
                        // Less than a pipe holds, so it goes in one piece.
                        if (!text.empty()) {
                            (void)!::write(keyboard[1], text.data(), text.size());
                            idle.Again();
                        }
                    }
                    if (request.job->Stopping() && !end.stopped) {
                        end.stopped = true;
                        ::kill(-child, SIGKILL);
                        ::kill(child, SIGKILL);
                    }
                }
            }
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
    for (const int side : keyboard) {
        if (side >= 0)
            ::close(side);
    }
    return end;
}

std::string BecomeProgram(const stdfs::path& program, const std::vector<std::string>& arguments)
{
    std::vector<std::string> texts { program.native() };
    texts.insert(texts.end(), arguments.begin(), arguments.end());
    std::vector<char*> list;
    for (std::string& text : texts)
        list.push_back(text.data());
    list.push_back(nullptr);
    std::fflush(nullptr);
    ::execv(program.c_str(), list.data());
    return std::strerror(errno);
}

#endif

}
