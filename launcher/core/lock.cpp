#include "launcher/core/lock.h"

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <sys/file.h>
#include <unistd.h>
#endif

namespace launcher {

#ifdef _WIN32

FileLock::Answer FileLock::Take(const stdfs::path& path)
{
    Release();
    // Opened without sharing: a second open fails until the last copy of the
    // handle, a child's included, is closed.
    const HANDLE file = CreateFileW(path.c_str(), GENERIC_READ | GENERIC_WRITE, 0, nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE)
        return GetLastError() == ERROR_SHARING_VIOLATION ? Answer::Held : Answer::Failed;
    m_handle = file;
    m_held = true;
    return Answer::Taken;
}

void FileLock::Release()
{
    if (m_held)
        CloseHandle(m_handle);
    m_handle = nullptr;
    m_held = false;
}

#else

FileLock::Answer FileLock::Take(const stdfs::path& path)
{
    Release();
    const int file = ::open(path.c_str(), O_RDWR | O_CREAT | O_CLOEXEC, 0644);
    if (file < 0)
        return Answer::Failed;
    // flock belongs to the open file, so a child that inherits the
    // descriptor keeps it.
    if (::flock(file, LOCK_EX | LOCK_NB) != 0) {
        const bool held = errno == EWOULDBLOCK;
        ::close(file);
        return held ? Answer::Held : Answer::Failed;
    }
    m_file = file;
    m_held = true;
    return Answer::Taken;
}

void FileLock::Release()
{
    // Closing drops our hold only; an unlock would end the child's as well.
    if (m_held)
        ::close(m_file);
    m_file = -1;
    m_held = false;
}

#endif

}
