#include "launcher/core/files.h"

#include <algorithm>
#include <chrono>
#include <cstring>
#include <ctime>
#include <system_error>
#include <thread>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <io.h>
#else
#include <fcntl.h>
#include <unistd.h>
#endif

namespace launcher {

stdfs::path FromUtf8(const std::string& text)
{
#ifdef _WIN32
    if (text.empty())
        return {};
    const int size = static_cast<int>(text.size());
    const int length = MultiByteToWideChar(CP_UTF8, 0, text.data(), size, nullptr, 0);
    std::wstring wide(static_cast<size_t>(length), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, text.data(), size, wide.data(), length);
    return stdfs::path(wide);
#else
    return stdfs::path(text);
#endif
}

std::string ToUtf8(const stdfs::path& path)
{
#ifdef _WIN32
    const std::wstring& wide = path.native();
    if (wide.empty())
        return {};
    const int size = static_cast<int>(wide.size());
    const int length = WideCharToMultiByte(CP_UTF8, 0, wide.data(), size, nullptr, 0, nullptr, nullptr);
    std::string text(static_cast<size_t>(length), '\0');
    WideCharToMultiByte(CP_UTF8, 0, wide.data(), size, text.data(), length, nullptr, nullptr);
    return text;
#else
    return path.native();
#endif
}

std::string ToUtf8Generic(const stdfs::path& path)
{
    std::string text = ToUtf8(path);
#ifdef _WIN32
    std::replace(text.begin(), text.end(), '\\', '/');
#endif
    return text;
}

std::string LowerAscii(std::string text)
{
    for (char& c : text) {
        if (c >= 'A' && c <= 'Z')
            c = static_cast<char>(c - 'A' + 'a');
    }
    return text;
}

bool EqualsNoCase(const std::string& a, const std::string& b)
{
    return a.size() == b.size() && LowerAscii(a) == LowerAscii(b);
}

bool StartsWithNoCase(const std::string& text, const std::string& start)
{
    return text.size() >= start.size() && EqualsNoCase(text.substr(0, start.size()), start);
}

bool EndsWithNoCase(const std::string& text, const std::string& end)
{
    return text.size() >= end.size() && EqualsNoCase(text.substr(text.size() - end.size()), end);
}

std::string Trim(const std::string& text)
{
    const char* blanks = " \t\r\n\v\f";
    const size_t first = text.find_first_not_of(blanks);
    if (first == std::string::npos)
        return {};
    return text.substr(first, text.find_last_not_of(blanks) - first + 1);
}

std::vector<std::string> ListNames(const stdfs::path& folder)
{
    std::vector<std::string> names;
    std::error_code ec;
    stdfs::directory_iterator it(folder, stdfs::directory_options::skip_permission_denied, ec);
    for (const stdfs::directory_iterator end; !ec && it != end; it.increment(ec))
        names.push_back(ToUtf8(it->path().filename()));
    std::sort(names.begin(), names.end());
    return names;
}

std::optional<stdfs::path> FindChild(const stdfs::path& folder, const std::string& name)
{
    std::optional<stdfs::path> found;
    for (const std::string& entry : ListNames(folder)) {
        if (entry == name)
            return folder / FromUtf8(entry);
        if (!found && EqualsNoCase(entry, name))
            found = folder / FromUtf8(entry);
    }
    return found;
}

bool IsFile(const stdfs::path& path)
{
    std::error_code ec;
    return stdfs::is_regular_file(path, ec);
}

bool IsFolder(const stdfs::path& path)
{
    std::error_code ec;
    return stdfs::is_directory(path, ec);
}

bool IsInside(const stdfs::path& inner, const stdfs::path& outer)
{
    std::error_code ec;
    const stdfs::path a = stdfs::weakly_canonical(stdfs::absolute(inner, ec), ec);
    if (ec)
        return false;
    const stdfs::path b = stdfs::weakly_canonical(stdfs::absolute(outer, ec), ec);
    if (ec)
        return false;
    auto ai = a.begin();
    for (auto bi = b.begin(); bi != b.end(); ++bi) {
        if (bi->empty())
            continue; // a trailing separator
        if (ai == a.end())
            return false;
#ifdef _WIN32
        if (!EqualsNoCase(ToUtf8(*ai), ToUtf8(*bi)))
            return false;
#else
        if (*ai != *bi)
            return false;
#endif
        ++ai;
    }
    return true;
}

FilePtr OpenFile(const stdfs::path& path, const char* mode)
{
#ifdef _WIN32
    std::wstring wide;
    for (const char* c = mode; *c != '\0'; ++c)
        wide += static_cast<wchar_t>(*c);
    return FilePtr(_wfopen(path.c_str(), wide.c_str()));
#else
    return FilePtr(std::fopen(path.c_str(), mode));
#endif
}

bool FlushToDisk(std::FILE* file)
{
    if (std::fflush(file) != 0)
        return false;
#ifdef _WIN32
    return _commit(_fileno(file)) == 0;
#else
    return ::fsync(::fileno(file)) == 0;
#endif
}

bool ReadWholeFile(const stdfs::path& path, std::string& data, uint64_t limit)
{
    data.clear();
    const FilePtr file = OpenFile(path, "rb");
    if (!file)
        return false;
    char buffer[16384];
    while (data.size() < limit) {
        const size_t n = std::fread(buffer, 1, sizeof(buffer), file.get());
        if (n == 0)
            break;
        data.append(buffer, n);
    }
    if (data.size() > limit)
        data.resize(static_cast<size_t>(limit));
    return std::ferror(file.get()) == 0;
}

bool PutFileInPlace(const stdfs::path& from, const stdfs::path& to)
{
#ifdef _WIN32
    // A virus scanner likes to hold a file that has just been written.
    for (int i = 0; i < 20; ++i) {
        if (MoveFileExW(from.c_str(), to.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != 0)
            return true;
        const DWORD error = GetLastError();
        if (error != ERROR_ACCESS_DENIED && error != ERROR_SHARING_VIOLATION && error != ERROR_LOCK_VIOLATION)
            return false;
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
    return false;
#else
    std::error_code ec;
    stdfs::rename(from, to, ec);
    return !ec;
#endif
}

bool WriteFileSafely(const stdfs::path& path, const std::string& data)
{
    stdfs::path fresh = path;
    fresh += ".new";
    {
        const FilePtr file = OpenFile(fresh, "wb");
        if (!file)
            return false;
        if (std::fwrite(data.data(), 1, data.size(), file.get()) != data.size() || !FlushToDisk(file.get()))
            return false;
    }
    if (!PutFileInPlace(fresh, path))
        return false;
#ifndef _WIN32
    // The rename itself has to reach the disk too.
    const int folder = ::open(path.parent_path().c_str(), O_RDONLY);
    if (folder >= 0) {
        ::fsync(folder);
        ::close(folder);
    }
#endif
    return true;
}

bool RenameFolder(const stdfs::path& from, const stdfs::path& to, std::error_code& ec)
{
    for (int i = 0; i < 20; ++i) {
        stdfs::rename(from, to, ec);
        if (!ec)
            return true;
        std::this_thread::sleep_for(std::chrono::milliseconds(250));
    }
    return false;
}

void FlushFolder(const stdfs::path& folder, const std::vector<stdfs::path>& files)
{
#ifdef __linux__
    (void)files;
    const int handle = ::open(folder.c_str(), O_RDONLY);
    if (handle >= 0) {
        ::syncfs(handle);
        ::close(handle);
    }
#elif defined(_WIN32)
    (void)folder;
    for (const stdfs::path& path : files) {
        const HANDLE handle = CreateFileW(path.c_str(), GENERIC_WRITE, FILE_SHARE_READ, nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (handle != INVALID_HANDLE_VALUE) {
            FlushFileBuffers(handle);
            CloseHandle(handle);
        }
    }
#else
    (void)folder;
    (void)files;
    ::sync();
#endif
}

#ifdef _WIN32
namespace {

    std::optional<std::string> ToAnsi(const std::wstring& wide)
    {
        if (wide.empty())
            return std::string();
        const int size = static_cast<int>(wide.size());
        BOOL lost = FALSE;
        // A machine set to UTF-8 as its code page takes neither the flag nor
        // the pointer, and loses nothing.
        const bool utf8 = GetACP() == CP_UTF8;
        const DWORD flags = utf8 ? 0 : WC_NO_BEST_FIT_CHARS;
        const int length = WideCharToMultiByte(CP_ACP, flags, wide.data(), size, nullptr, 0, nullptr, utf8 ? nullptr : &lost);
        if (length <= 0 || lost)
            return std::nullopt;
        std::string text(static_cast<size_t>(length), '\0');
        WideCharToMultiByte(CP_ACP, flags, wide.data(), size, text.data(), length, nullptr, nullptr);
        return text;
    }

}
#endif

std::optional<std::string> ToGamePath(const stdfs::path& path)
{
#ifdef _WIN32
    if (std::optional<std::string> text = ToAnsi(path.native()))
        return text;
    wchar_t shortName[MAX_PATH * 4];
    const DWORD room = static_cast<DWORD>(sizeof(shortName) / sizeof(shortName[0]));
    const DWORD length = GetShortPathNameW(path.c_str(), shortName, room);
    if (length == 0 || length >= room)
        return std::nullopt;
    return ToAnsi(std::wstring(shortName, length));
#else
    return path.native();
#endif
}

stdfs::path FromGamePath(const std::string& text)
{
#ifdef _WIN32
    if (text.empty())
        return {};
    const int size = static_cast<int>(text.size());
    const int length = MultiByteToWideChar(CP_ACP, 0, text.data(), size, nullptr, 0);
    std::wstring wide(static_cast<size_t>(length), L'\0');
    MultiByteToWideChar(CP_ACP, 0, text.data(), size, wide.data(), length);
    return stdfs::path(wide);
#else
    return stdfs::path(text);
#endif
}

std::string TimeStamp()
{
    const std::time_t now = std::chrono::system_clock::to_time_t(std::chrono::system_clock::now());
    std::tm local = {};
#ifdef _WIN32
    localtime_s(&local, &now);
#else
    localtime_r(&now, &local);
#endif
    char text[32];
    std::strftime(text, sizeof(text), "%Y%m%d-%H%M%S", &local);
    return text;
}

std::string SizeText(uint64_t bytes)
{
    char text[32];
    if (bytes >= 1000u * 1000u * 1000u)
        std::snprintf(text, sizeof(text), "%.1f GB", static_cast<double>(bytes) / 1e9);
    else if (bytes >= 1000u * 1000u)
        std::snprintf(text, sizeof(text), "%.0f MB", static_cast<double>(bytes) / 1e6);
    else
        std::snprintf(text, sizeof(text), "%.0f KB", static_cast<double>(bytes) / 1e3);
    return text;
}

}
