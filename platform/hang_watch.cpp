#include "hang_watch.h"
#include "platform/affinity.h"

#include <atomic>
#include <cerrno>
#include <chrono>
#include <cstdint>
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
#elif defined(__APPLE__)
#include <execinfo.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <pthread.h>
#include <pthread/stack_np.h>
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
    // The same for the AI thread's loop.
    std::atomic<long long> g_lastAiBeat { 0 };
    std::atomic<bool> g_stopped { false };
    Clock::time_point g_epoch;
    unsigned g_seconds = 10;
    // IWD2R_HANG_TEST: 0 none, 1 the message loop, 2 the AI thread.
    int g_test = 0;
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
    std::atomic<BusyHook> g_aiBusy { nullptr };

    // What stalled, for the report's first line and for stderr.
    struct Stalled {
        const char* report;
        const char* log;
    };
    constexpr Stalled kMessageLoop { "the message loop has not come round", "no message loop pass" };
    constexpr Stalled kAiThread { "the AI thread has not finished an update", "no AI thread pass" };

    void RunHook(std::FILE* f)
    {
        if (const ReportHook hook = g_hook.load()) {
            hook(f);
            std::fflush(f);
        }
    }

    void Header(std::FILE* f, int n, const Stalled& what, long long stalledMs)
    {
        const std::time_t t = std::time(nullptr);
        char when[32] = "";
        std::strftime(when, sizeof(when), "%Y-%m-%d %H:%M:%S", std::localtime(&t));
        std::fprintf(f, "hang %d: %s for %lld ms (threshold %u s), at %s\n", n, what.report, stalledMs, g_seconds, when);
    }

#ifdef _WIN32

    // The minidump is written by a second copy of the program (DumpCommand):
    // MiniDumpWriteDump stops every thread of the game, and inside the game it
    // would then wait for a heap or loader lock that one of them holds, so a
    // stall that would have passed became a freeze.
    constexpr DWORD kDumpMs = 60000;

    std::string WriteDump(const std::string& dmp)
    {
        SECURITY_ATTRIBUTES inherit = { sizeof(inherit), nullptr, TRUE };
        const HANDLE file = CreateFileA(dmp.c_str(), GENERIC_WRITE, 0, &inherit, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (file == INVALID_HANDLE_VALUE)
            return "no minidump: cannot create " + dmp;
        wchar_t exe[1024];
        const DWORD length = GetModuleFileNameW(nullptr, exe, 1024);
        STARTUPINFOW start = {};
        start.cb = sizeof(start);
        PROCESS_INFORMATION process = {};
        std::wstring command = L"iwd2r " + std::wstring(kDumpArgument, kDumpArgument + std::strlen(kDumpArgument)) + L" " + std::to_wstring(GetCurrentProcessId()) + L" "
            + std::to_wstring(reinterpret_cast<std::uintptr_t>(file));
        const bool started = length > 0 && length < 1024 && CreateProcessW(exe, command.data(), nullptr, nullptr, TRUE, CREATE_NO_WINDOW, nullptr, nullptr, &start, &process);
        const DWORD error = GetLastError();
        CloseHandle(file);
        if (!started)
            return "no minidump: the program that writes it did not start, error " + std::to_string(error);
        DWORD code = 1;
        if (WaitForSingleObject(process.hProcess, kDumpMs) == WAIT_OBJECT_0)
            GetExitCodeProcess(process.hProcess, &code);
        else
            TerminateProcess(process.hProcess, 1);
        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);
        return code == 0 ? "minidump " + dmp : "no minidump: error " + std::to_string(code);
    }

    void Report(int n, const Stalled& what, long long stalledMs)
    {
        const std::string txt = ReportPath(n, ".txt");
        std::FILE* f = std::fopen(txt.c_str(), "w");
        if (f != nullptr) {
            Header(f, n, what, stalledMs);
            RunHook(f);
        }
        const std::string result = WriteDump(ReportPath(n, ".dmp"));
        if (f != nullptr) {
            std::fprintf(f, "%s\n", result.c_str());
            std::fclose(f);
        }
        std::fprintf(stderr, "hang: %s for %lld ms; report %s (%s)\n", what.log, stalledMs, txt.c_str(), result.c_str());
        std::fflush(stderr);
    }

#else

#ifdef __APPLE__
    constexpr int kMaxFrames = 64;

    // A leaf can have no frame of its own. Always keep the interrupted PC.
    // On both Mac ABIs the frame points at the previous FP and saved return
    // address. Read through Mach so a bad frame just ends this backtrace.
    int Capture(thread_t thread, void* (&frames)[kMaxFrames]) noexcept
    {
#if defined(__arm64__)
        arm_thread_state64_t state;
        mach_msg_type_number_t size = ARM_THREAD_STATE64_COUNT;
        if (thread_get_state(thread, ARM_THREAD_STATE64, reinterpret_cast<thread_state_t>(&state), &size) != KERN_SUCCESS || size != ARM_THREAD_STATE64_COUNT)
            return 0;
        uintptr_t fp = arm_thread_state64_get_fp(state);
        const uintptr_t sp = arm_thread_state64_get_sp(state);
        frames[0] = reinterpret_cast<void*>(arm_thread_state64_get_pc(state));
#else
        x86_thread_state64_t state;
        mach_msg_type_number_t size = x86_THREAD_STATE64_COUNT;
        if (thread_get_state(thread, x86_THREAD_STATE64, reinterpret_cast<thread_state_t>(&state), &size) != KERN_SUCCESS || size != x86_THREAD_STATE64_COUNT)
            return 0;
        uintptr_t fp = state.__rbp;
        const uintptr_t sp = state.__rsp;
        frames[0] = reinterpret_cast<void*>(state.__rip);
#endif
        int count = 1;
        while (count < kMaxFrames && fp >= sp && fp % alignof(uintptr_t) == 0) {
            alignas(16) uintptr_t record[2];
            mach_vm_size_t copied = 0;
            if (mach_vm_read_overwrite(mach_task_self(), fp, sizeof(record), reinterpret_cast<mach_vm_address_t>(record), &copied) != KERN_SUCCESS || copied != sizeof(record))
                break;
            uintptr_t pc;
            const uintptr_t next = pthread_stack_frame_decode_np(reinterpret_cast<uintptr_t>(record), &pc);
            if (!pc)
                break;
            frames[count++] = reinterpret_cast<void*>(pc);
            if (next <= fp)
                break;
            fp = next;
        }
        return count;
    }

    void TraceThread(std::FILE* f, thread_t thread)
    {
        std::fprintf(f, "\nthread %u (Mach port):\n", thread);
        std::fflush(f);
        void* frames[kMaxFrames];
        const kern_return_t suspended = thread_suspend(thread);
        if (suspended != KERN_SUCCESS) {
            std::fprintf(f, "thread_suspend failed: %d\n", suspended);
            return;
        }
        // The stopped thread may own a loader, stdio or heap lock.
        // Only collect addresses until we have resumed it.
        const int n = Capture(thread, frames);
        const kern_return_t resumed = thread_resume(thread);
        if (resumed != KERN_SUCCESS) {
            std::fprintf(f, "thread_resume failed: %d\n", resumed);
            return;
        }
        if (n)
            backtrace_symbols_fd(frames, n, fileno(f));
        else
            std::fprintf(f, "thread_get_state failed\n");
    }

    void TraceThreads(std::FILE* f)
    {
        thread_act_array_t threads = nullptr;
        mach_msg_type_number_t count = 0;
        const kern_return_t result = task_threads(mach_task_self(), &threads, &count);
        if (result != KERN_SUCCESS) {
            std::fprintf(f, "task_threads failed: %d\n", result);
            return;
        }
        // task_threads gives us a send right per thread, even for ourselves.
        // A thread can exit after enumeration. Its port then becomes a dead
        // name, so a failed suspend cannot target a replacement thread.
        const thread_t self = pthread_mach_thread_np(pthread_self());
        const auto deadline = Clock::now() + std::chrono::seconds(1);
        for (mach_msg_type_number_t i = 0; i < count; ++i) {
            if (Clock::now() >= deadline) {
                std::fprintf(f, "thread list truncated after 1 s\n");
                break;
            }
            if (threads[i] != self)
                TraceThread(f, threads[i]);
        }
        for (mach_msg_type_number_t i = 0; i < count; ++i)
            mach_port_deallocate(mach_task_self(), threads[i]);
        mach_vm_deallocate(mach_task_self(), reinterpret_cast<mach_vm_address_t>(threads), count * sizeof(*threads));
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
#endif

    void Report(int n, const Stalled& what, long long stalledMs)
    {
        const std::string txt = ReportPath(n, ".txt");
        std::FILE* f = std::fopen(txt.c_str(), "w");
        if (f == nullptr) {
            std::fprintf(stderr, "hang: %s for %lld ms; cannot create %s\n", what.log, stalledMs, txt.c_str());
            return;
        }
        Header(f, n, what, stalledMs);
        RunHook(f);
        std::fprintf(f, "backtraces, one thread at a time (the watchdog's own thread left out):\n");
        std::fflush(f);
#ifdef __APPLE__
        TraceThreads(f);
        std::fprintf(f, "\nend of report\n");
#else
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
#endif
        std::fclose(f);
        std::fprintf(stderr, "hang: %s for %lld ms; backtraces in %s\n", what.log, stalledMs, txt.c_str());
        std::fflush(stderr);
    }

#endif

    // The AI thread's half of a watch pass; `gap` is how long ago the last pass
    // was. True when the AI thread has just reached the threshold.
    bool AiStalled(long long threshold, long long gap, long long& stalled)
    {
        // One report per stall; its length counts from the last beat, or from
        // the last moment with an excuse.
        static bool reported = false;
        static long long excused = 0;
        const long long beat = g_lastAiBeat.load();
        if (beat == 0)
            return false;
        const long long now = Now();
        const BusyHook busy = g_aiBusy.load();
        const long long mainBeat = g_lastBeat.load();
        // 2 s without a pass here: the whole process stood still (a suspended
        // computer, a debugger). A message loop that stands still has its own
        // report, and the AI thread may only be waiting for it.
        if (gap > 2000 || mainBeat == 0 || now - mainBeat > 1000 || (busy != nullptr && busy()))
            excused = now;
        stalled = now - (beat > excused ? beat : excused);
        if (stalled < threshold) {
            reported = false;
            return false;
        }
        if (reported)
            return false;
        reported = true;
        return true;
    }

    void Watch()
    {
        const long long threshold = static_cast<long long>(g_seconds) * 1000;
        int reports = 0;
        bool reported = false;
        long long lastPass = Now();
        while (!g_stopped.load()) {
            std::this_thread::sleep_for(std::chrono::milliseconds(250));
            const long long pass = Now();
            long long aiStalled = 0;
            if (g_test != 1 && reports < kMaxReports && AiStalled(threshold, pass - lastPass, aiStalled) && !g_stopped.load())
                Report(++reports, kAiThread, aiStalled);
            lastPass = Now();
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
            Report(++reports, kMessageLoop, stalled);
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

bool DumpCommand([[maybe_unused]] int argc, [[maybe_unused]] char** argv, [[maybe_unused]] int* pExitCode)
{
#ifdef _WIN32
    if (argc != 4 || std::strcmp(argv[1], kDumpArgument) != 0)
        return false;
    const DWORD pid = std::strtoul(argv[2], nullptr, 10);
    const HANDLE file = reinterpret_cast<HANDLE>(static_cast<std::uintptr_t>(std::strtoull(argv[3], nullptr, 10)));
    using WriteFn = BOOL(WINAPI*)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE, PMINIDUMP_EXCEPTION_INFORMATION, PMINIDUMP_USER_STREAM_INFORMATION, PMINIDUMP_CALLBACK_INFORMATION);
    const HMODULE dbghelp = LoadLibraryA("dbghelp.dll");
    const auto write = dbghelp == nullptr ? nullptr : reinterpret_cast<WriteFn>(reinterpret_cast<void*>(GetProcAddress(dbghelp, "MiniDumpWriteDump")));
    const HANDLE game = OpenProcess(PROCESS_ALL_ACCESS, FALSE, pid);
    const MINIDUMP_TYPE type = static_cast<MINIDUMP_TYPE>(MiniDumpWithDataSegs | MiniDumpWithIndirectlyReferencedMemory
        | MiniDumpWithThreadInfo | MiniDumpWithUnloadedModules);
    *pExitCode = 0;
    if (write == nullptr || game == nullptr || !write(game, pid, file, type, nullptr, nullptr, nullptr)) {
        const DWORD error = GetLastError();
        *pExitCode = error == 0 ? 1 : static_cast<int>(error);
    }
    return true;
#else
    return false;
#endif
}

void SetReportHook(ReportHook hook)
{
    g_hook.store(hook);
}

void SetAiBusyHook(BusyHook hook)
{
    g_aiBusy.store(hook);
}

void Start()
{
    g_seconds = ParseSeconds(std::getenv("IWD2R_HANG_SECONDS"));
    if (g_seconds == 0)
        return;
    const char* test = std::getenv("IWD2R_HANG_TEST");
    if (test != nullptr && (std::strcmp(test, "1") == 0 || std::strcmp(test, "2") == 0))
        g_test = *test - '0';
    const char* dir = std::getenv("IWD2R_SHOT_DIR");
    if (dir != nullptr && *dir != '\0') {
        g_dir = dir;
        const char last = g_dir.back();
        if (last != '/' && last != '\\')
            g_dir += '/';
    }
    g_epoch = Clock::now();
#if !defined(_WIN32) && !defined(__APPLE__)
    struct sigaction sa = {};
    sa.sa_handler = TraceHandler;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = SA_RESTART;
    sigaction(SIGUSR2, &sa, nullptr);
#endif
    std::thread([] {
        RunAnywhere();
        Watch();
    }).detach();
}

namespace {

    // The heartbeat the test mode stops: only one thread ever comes here.
    void TestStall()
    {
        static long long first = 0;
        static bool slept = false;
        const long long now = Now();
        if (first == 0)
            first = now;
        else if (!slept && now - first >= 2000) {
            slept = true;
            std::this_thread::sleep_for(std::chrono::seconds(2 * g_seconds));
        }
    }

}

void Beat()
{
    if (g_seconds == 0 || g_stopped.load(std::memory_order_relaxed))
        return;
    if (g_test == 1)
        TestStall();
    g_lastBeat.store(Now(), std::memory_order_relaxed);
}

void BeatAi()
{
    if (g_seconds == 0 || g_stopped.load(std::memory_order_relaxed))
        return;
    if (g_test == 2)
        TestStall();
    g_lastAiBeat.store(Now(), std::memory_order_relaxed);
}

void StopAi()
{
    g_lastAiBeat.store(0);
}

void Stop()
{
    g_stopped.store(true);
    g_lastBeat.store(0);
}

}
