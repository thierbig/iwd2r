// A lock on a file, held by the process and, when a child inherits it, by the
// child too: it is free again only when both are gone, however they ended.
#pragma once

#include "launcher/core/files.h"

namespace launcher {

class FileLock {
public:
    FileLock() = default;
    ~FileLock() { Release(); }
    FileLock(const FileLock&) = delete;
    FileLock& operator=(const FileLock&) = delete;

    enum class Answer { Taken, // it is ours now
        Held, // someone else has it
        Failed }; // the file cannot be opened
    // Creates the file when it is missing. Never waits.
    Answer Take(const stdfs::path& path);
    void Release();
    bool Holds() const { return m_held; }

#ifdef _WIN32
    void* handle() const { return m_handle; }
#else
    int handle() const { return m_file; }
#endif

private:
    bool m_held = false;
#ifdef _WIN32
    void* m_handle = nullptr;
#else
    int m_file = -1;
#endif
};

}
