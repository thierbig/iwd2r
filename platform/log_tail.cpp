#include "platform/log_tail.h"

#ifdef _WIN32
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <share.h>
#include <windows.h>
#else
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

#include <algorithm>
#include <cstdio>
#include <iostream>
#include <mutex>
#include <streambuf>
#include <vector>

namespace platform::log_tail {

namespace {

    std::string Gap(size_t bytes)
    {
        return "\n[... " + std::to_string(bytes) + " characters left out ...]\n";
    }

#ifndef _WIN32

    // What went by, on its way to the terminal: the start for good, then a ring.
    constexpr size_t kStart = 64 * 1024;
    constexpr size_t kRing = 256 * 1024;

    struct Kept {
        std::mutex mutex;
        std::string start;
        std::string ring; // the bytes after start, the oldest at `at`
        size_t at = 0;
        size_t lost = 0;

        void Add(const char* data, size_t size)
        {
            const std::lock_guard<std::mutex> lock(mutex);
            const size_t head = std::min(size, kStart - std::min(kStart, start.size()));
            start.append(data, head);
            for (size_t i = head; i < size; i++) {
                if (ring.size() < kRing) {
                    ring += data[i];
                } else {
                    ring[at] = data[i];
                    at = (at + 1) % kRing;
                    lost++;
                }
            }
        }

        std::string All()
        {
            const std::lock_guard<std::mutex> lock(mutex);
            return start + (lost > 0 ? Gap(lost) : std::string()) + ring.substr(at) + ring.substr(0, at);
        }
    };

    Kept* g_kept = nullptr; // for the rest of the process

    // Straight to the terminal, as the unbuffered stderr writes.
    long Pass(const char* data, size_t size)
    {
        size_t done = 0;
        while (done < size) {
            const ssize_t n = ::write(STDERR_FILENO, data + done, size - done);
            if (n <= 0)
                break;
            done += static_cast<size_t>(n);
        }
        g_kept->Add(data, size);
        return static_cast<long>(size);
    }

#if defined(__APPLE__)
    int Write(void*, const char* data, int size) { return static_cast<int>(Pass(data, static_cast<size_t>(size))); }
#elif defined(__GLIBC__)
    ssize_t Write(void*, const char* data, size_t size) { return Pass(data, size); }
#endif

    // std::cerr keeps the stream it started with.
    class CerrBuffer : public std::streambuf {
        int_type overflow(int_type c) override
        {
            if (!traits_type::eq_int_type(c, traits_type::eof())) {
                const char one = traits_type::to_char_type(c);
                Pass(&one, 1);
            }
            return traits_type::not_eof(c);
        }
        std::streamsize xsputn(const char* data, std::streamsize size) override
        {
            return Pass(data, static_cast<size_t>(size));
        }
    };

    // The path of the regular file stderr goes to; empty for anything else.
    std::string FilePath()
    {
        struct stat info = {};
        if (::fstat(STDERR_FILENO, &info) != 0 || !S_ISREG(info.st_mode))
            return {};
        char path[4096] = "";
#ifdef __APPLE__
        return ::fcntl(STDERR_FILENO, F_GETPATH, path) == 0 ? path : "";
#else
        const ssize_t n = ::readlink("/proc/self/fd/2", path, sizeof(path) - 1);
        return n > 0 ? std::string(path, static_cast<size_t>(n)) : std::string();
#endif
    }

#else

    // The text of a console window that is the game's own. One it shares with
    // a shell may show other things than the game's.
    std::string OwnConsole()
    {
        DWORD ids[2];
        if (GetConsoleProcessList(ids, 2) != 1)
            return {};
        const HANDLE out = GetStdHandle(STD_ERROR_HANDLE);
        CONSOLE_SCREEN_BUFFER_INFO info;
        if (!GetConsoleScreenBufferInfo(out, &info) || info.dwSize.X <= 0)
            return {};
        std::string text;
        std::vector<wchar_t> row(static_cast<size_t>(info.dwSize.X));
        for (SHORT y = 0; y <= info.dwCursorPosition.Y; y++) {
            DWORD got = 0;
            if (!ReadConsoleOutputCharacterW(out, row.data(), static_cast<DWORD>(row.size()), COORD { 0, y }, &got))
                break;
            while (got > 0 && row[got - 1] == L' ')
                got--;
            char line[8192];
            const int n = got > 0 ? WideCharToMultiByte(CP_UTF8, 0, row.data(), static_cast<int>(got), line, sizeof(line), nullptr, nullptr) : 0;
            text.append(line, static_cast<size_t>(n));
            text += '\n';
        }
        return text;
    }

#endif

    // Both ends of a file that is still being written.
    bool ReadEnds(std::FILE* file, size_t first, size_t last, std::string* out)
    {
        if (std::fseek(file, 0, SEEK_END) != 0)
            return false;
        const long end = std::ftell(file);
        if (end < 0)
            return false;
        const size_t size = static_cast<size_t>(end);
        const auto part = [&](size_t from, size_t count) {
            std::string text(count, '\0');
            if (std::fseek(file, static_cast<long>(from), SEEK_SET) != 0)
                return std::string();
            text.resize(std::fread(text.data(), 1, count, file));
            return text;
        };
        if (size <= first + last)
            *out = part(0, size);
        else
            *out = part(0, first) + Gap(size - first - last) + part(size - last, last);
        return true;
    }

}

void Start()
{
#if defined(__APPLE__) || defined(__GLIBC__)
    if (g_kept || !FilePath().empty())
        return;
    g_kept = new Kept;
#ifdef __APPLE__
    std::FILE* const kept = funopen(nullptr, nullptr, &Write, nullptr, nullptr);
#else
    std::FILE* const kept = fopencookie(nullptr, "w", cookie_io_functions_t { nullptr, &Write, nullptr, nullptr });
#endif
    if (!kept)
        return;
    std::setvbuf(kept, nullptr, _IONBF, 0);
    stderr = kept;
    std::cerr.rdbuf(new CerrBuffer);
#endif
}

std::string Ends(const std::string& text, size_t first, size_t last)
{
    if (text.size() <= first + last)
        return text;
    return text.substr(0, first) + Gap(text.size() - first - last) + text.substr(text.size() - last);
}

std::string Read(size_t first, size_t last, std::string* why)
{
    std::string text;
    std::FILE* file = nullptr;
#ifdef _WIN32
    const HANDLE out = GetStdHandle(STD_ERROR_HANDLE);
    if (GetFileType(out) == FILE_TYPE_DISK) {
        wchar_t path[2048];
        const DWORD n = GetFinalPathNameByHandleW(out, path, 2048, FILE_NAME_NORMALIZED);
        // The writer has it open: shared reading only.
        if (n > 0 && n < 2048)
            file = _wfsopen(path, L"rb", _SH_DENYNO);
    } else {
        text = OwnConsole();
    }
#else
    if (g_kept)
        text = g_kept->All();
    else if (const std::string path = FilePath(); !path.empty())
        file = std::fopen(path.c_str(), "rb");
#endif
    if (file) {
        const bool read = ReadEnds(file, first, last, &text);
        std::fclose(file);
        if (read && !text.empty())
            return text;
    }
    if (text.empty() && why)
        *why = "not kept: the game printed into a window or program of its own";
    return Ends(text, first, last);
}

}
