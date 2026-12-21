#include "hang_watch.h"

#include <atomic>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <string>
#include <thread>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
// windows.h first: dbghelp.h needs its types.
#include <dbghelp.h>
#else
#include <dirent.h>
#include <execinfo.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/syscall.h>
#include <unistd.h>
#endif

namespace platform::hang_watch {

namespace {

    using Clock = std::chrono::steady_clock;

    // Milliseconds since g_epoch of the last Beat; 0 = none yet (or Stop).
    std::atomic<long long> g_lastBeat { 0 };
    std::atomic<bool> g_stopped { false };
    Clock::time_point g_epoch;
    unsigned g_seconds = 10;
    bool g_test = false;
    // The report folder with its trailing separator; set once by Start,
    // before the thread exists.
    std::string g_dir;

    long long Now()
    {
        // +1: a Beat in the first millisecond must not read as "none yet".
        return std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now() - g_epoch).count() + 1;
    }

    std::string ReportPath(int n, const char* ext)
    {
        return g_dir + "hang-" + std::to_string(n) + ext;
    }

    std::atomic<ReportHook> g_hook { nullptr };

    void RunHook(std::FILE* f)
    {
        if (const ReportHook hook = g_hook.load()) {
            hook(f);
            std::fflush(f);
        }
    }

    void Header(std::FILE* f, int n, long long stalledMs)
    {
        const std::time_t t = std::time(nullptr);
        char when[32] = "";
        std::strftime(when, sizeof(when), "%Y-%m-%d %H:%M:%S", std::localtime(&t));
        std::fprintf(f, "hang %d: the message loop has not come round for %lld ms (threshold %u s), at %s\n", n, stalledMs, g_seconds, when);
    }

#ifdef _WIN32

    using MiniDumpWriteDumpFn = BOOL(WINAPI*)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE, PMINIDUMP_EXCEPTION_INFORMATION,
        PMINIDUMP_USER_STREAM_INFORMATION, PMINIDUMP_CALLBACK_INFORMATION);
    // Loaded by Start: LoadLibrary during the stall could wait on a loader
    // lock the stuck thread holds.
    MiniDumpWriteDumpFn g_writeDump = nullptr;

    void Report(int n, long long stalledMs)
    {
        const std::string txt = ReportPath(n, ".txt");
        const std::string dmp = ReportPath(n, ".dmp");
        std::FILE* f = std::fopen(txt.c_str(), "w");
        std::string result = "no minidump: dbghelp.dll did not load";
        if (g_writeDump != nullptr) {
            const HANDLE h = CreateFileA(dmp.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
            if (h == INVALID_HANDLE_VALUE) {
                result = "no minidump: cannot create " + dmp;
            } else {
                const MINIDUMP_TYPE type = static_cast<MINIDUMP_TYPE>(MiniDumpWithDataSegs | MiniDumpWithIndirectlyReferencedMemory
                    | MiniDumpWithThreadInfo | MiniDumpWithUnloadedModules);
                const BOOL ok = g_writeDump(GetCurrentProcess(), GetCurrentProcessId(), h, type, nullptr, nullptr, nullptr);
                const DWORD err = GetLastError();
                CloseHandle(h);
                result = ok ? "minidump " + dmp : "no minidump: MiniDumpWriteDump failed, error " + std::to_string(err);
            }
        }
        if (f != nullptr) {
            Header(f, n, stalledMs);
            std::fprintf(f, "%s\n", result.c_str());
            RunHook(f);
            std::fclose(f);
        }
        std::fprintf(stderr, "hang: no message loop pass for %lld ms; report %s (%s)\n", stalledMs, txt.c_str(), result.c_str());
        std::fflush(stderr);
    }

#else

    // The handler's target: the report's fd, and the flag it sets when its
    // thread's backtrace is written.
    std::atomic<int> g_fd { -1 };
    std::atomic<int> g_done { 0 };

    void WriteStr(int fd, const char* s)
    {
        size_t len = std::strlen(s);
        while (len > 0) {
            const ssize_t w = ::write(fd, s, len);
            if (w <= 0)
                return;
            s += w;
            len -= static_cast<size_t>(w);
        }
    }

    void WriteDec(int fd, long v)
    {
        char buf[24];
        int i = 23;
        buf[i] = '\0';
        do {
            buf[--i] = static_cast<char>('0' + v % 10);
            v /= 10;
        } while (v != 0 && i > 0);
        WriteStr(fd, buf + i);
    }

    // SIGUSR2, sent by Report to one thread at a time: that thread writes its
    // own backtrace. write(2) and backtrace only (warmed by crash::Install).
    void TraceHandler(int)
    {
        const int saved = errno;
        const int fd = g_fd.load();
        if (fd >= 0) {
            WriteStr(fd, "\nthread ");
            WriteDec(fd, static_cast<long>(::syscall(SYS_gettid)));
            WriteStr(fd, ":\n");
            void* frames[64];
            const int count = ::backtrace(frames, 64);
            ::backtrace_symbols_fd(frames, count, fd);
        }
        g_done.store(1);
        errno = saved;
    }

    void Report(int n, long long stalledMs)
    {
        const std::string txt = ReportPath(n, ".txt");
        std::FILE* f = std::fopen(txt.c_str(), "w");
        if (f == nullptr) {
            std::fprintf(stderr, "hang: no message loop pass for %lld ms; cannot create %s\n", stalledMs, txt.c_str());
            return;
        }
        Header(f, n, stalledMs);
        RunHook(f);
        std::fprintf(f, "backtraces, one thread at a time (the watchdog's own thread left out):\n");
        std::fflush(f);
        const int fd = ::fileno(f);
        g_fd.store(fd);
        const long self = static_cast<long>(::syscall(SYS_gettid));
        if (DIR* dir = ::opendir("/proc/self/task")) {
            while (const dirent* e = ::readdir(dir)) {
                const long tid = std::strtol(e->d_name, nullptr, 10);
                if (tid <= 0 || tid == self)
                    continue;
                g_done.store(0);
                if (::syscall(SYS_tgkill, static_cast<long>(::getpid()), tid, SIGUSR2) != 0)
                    continue;
                int waited = 0;
                while (g_done.load() == 0 && waited < 1000) {
                    std::this_thread::sleep_for(std::chrono::milliseconds(10));
                    waited += 10;
                }
                if (g_done.load() == 0) {
                    WriteStr(fd, "\nthread ");
                    WriteDec(fd, tid);
                    WriteStr(fd, ": no answer within 1 s (SIGUSR2 blocked?)\n");
                }
            }
            ::closedir(dir);
        }
        g_fd.store(-1);
        WriteStr(fd, "\nend of report\n");
        std::fclose(f);
        std::fprintf(stderr, "hang: no message loop pass for %lld ms; backtraces in %s\n", stalledMs, txt.c_str());
        std::fflush(stderr);
    }

#endif

    void Watch()
    {
        const long long threshold = static_cast<long long>(g_seconds) * 1000;
        int reports = 0;
        bool reported = false;
        while (!g_stopped.load()) {
            std::this_thread::sleep_for(std::chrono::milliseconds(250));
            const long long last = g_lastBeat.load();
            if (last == 0 || g_stopped.load())
                continue;
            const long long stalled = Now() - last;
            if (stalled < threshold) {
                reported = false;
                continue;
            }
            if (reported || reports >= kMaxReports)
                continue;
            reported = true;
            Report(++reports, stalled);
        }
    }

}

unsigned ParseSeconds(const char* value)
{
    if (value == nullptr || *value == '\0')
        return 10;
    char* end = nullptr;
    const long v = std::strtol(value, &end, 10);
    if (*end != '\0' || v < 0 || v > 3600)
        return 10;
    return static_cast<unsigned>(v);
}

void SetReportHook(ReportHook hook)
{
    g_hook.store(hook);
}

void Start()
{
    g_seconds = ParseSeconds(std::getenv("IWD2R_HANG_SECONDS"));
    if (g_seconds == 0)
        return;
    const char* test = std::getenv("IWD2R_HANG_TEST");
    g_test = test != nullptr && std::strcmp(test, "1") == 0;
    const char* dir = std::getenv("IWD2R_SHOT_DIR");
    if (dir != nullptr && *dir != '\0') {
        g_dir = dir;
        const char last = g_dir.back();
        if (last != '/' && last != '\\')
            g_dir += '/';
    }
    g_epoch = Clock::now();
#ifdef _WIN32
    if (const HMODULE dbghelp = LoadLibraryA("dbghelp.dll"))
        g_writeDump = reinterpret_cast<MiniDumpWriteDumpFn>(reinterpret_cast<void*>(GetProcAddress(dbghelp, "MiniDumpWriteDump")));
#else
    struct sigaction sa = {};
    sa.sa_handler = TraceHandler;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = SA_RESTART;
    sigaction(SIGUSR2, &sa, nullptr);
#endif
    std::thread(Watch).detach();
}

void Beat()
{
    if (g_seconds == 0 || g_stopped.load(std::memory_order_relaxed))
        return;
    const long long now = Now();
    if (g_test) {
        static long long first = 0;
        static bool slept = false;
        if (first == 0)
            first = now;
        else if (!slept && now - first >= 2000) {
            slept = true;
            std::this_thread::sleep_for(std::chrono::seconds(2 * g_seconds));
        }
    }
    g_lastBeat.store(Now(), std::memory_order_relaxed);
}

void Stop()
{
    g_stopped.store(true);
    g_lastBeat.store(0);
}

}
