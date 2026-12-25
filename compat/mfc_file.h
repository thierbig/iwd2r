#pragma once

#include "compat/mfc_string.h"
#include "compat/mfc_time.h"
#include "compat/win_types.h"

#include <string>

struct CFileStatus;

class CFile {
public:
    enum OpenFlags {
        modeRead = 0x0000,
        modeWrite = 0x0001,
        modeReadWrite = 0x0002,
        shareCompat = 0x0000,
        shareExclusive = 0x0010,
        shareDenyWrite = 0x0020,
        shareDenyRead = 0x0030,
        shareDenyNone = 0x0040,
        modeNoInherit = 0x0080,
        modeCreate = 0x1000,
        modeNoTruncate = 0x2000,
        typeText = 0x4000,
        typeBinary = 0x8000
    };
    enum SeekPosition { begin = 0,
        current = 1,
        end = 2 };
    enum Attribute { normal = 0x00,
        readOnly = 0x01,
        hidden = 0x02,
        system = 0x04,
        directory = 0x10,
        archive = 0x20 };

    static const HANDLE hFileNull;

    CFile();
    CFile(const char* path, UINT flags);
    virtual ~CFile();

    CFile(const CFile&) = delete;
    CFile& operator=(const CFile&) = delete;

    virtual BOOL Open(const char* path, UINT flags, void* pException = NULL);
    virtual UINT Read(void* buffer, UINT count);
    virtual void Write(const void* buffer, UINT count);
    virtual LONG Seek(LONG offset, UINT from);
    void SeekToBegin();
    DWORD SeekToEnd();
    virtual DWORD GetLength() const;
    virtual DWORD GetPosition() const;
    virtual void SetLength(DWORD length);
    virtual void Close();
    virtual void Abort();
    virtual void Flush();

    // TRUE when every Write so far reached the file. MFC's Write throws a
    // CFileException when it cannot write (disk full); this one does not
    // throw, so a caller that catches it in the original asks here, before
    // Close.
    BOOL WriteOk();

    CString GetFilePath() const;
    // Records the path without opening anything, as MFC does.
    virtual void SetFilePath(const char* path);
    CString GetFileName() const;

    // Status of the open file by its path; FALSE when no file is open.
    BOOL GetStatus(CFileStatus& status) const;
    static BOOL GetStatus(const char* path, CFileStatus& status);
    static void SetStatus(const char* path, const CFileStatus& status);
    static void Remove(const char* path);
    static void Rename(const char* oldPath, const char* newPath);

    HANDLE m_hFile;

    enum LastOp { opNone,
        opRead,
        opWrite };

    mutable int m_lastOp;
    CString m_path;
};

// exe CFile (CFile_Construct 0x7FD58A): [0]=vtable, [4]=m_hFile -1,
// [8]=m_lastOp opNone, [0xC]=empty CString — a 0x10-byte class.
static_assert(sizeof(void*) != 4 || sizeof(CFile) == 0x10,
    "CFile must match the exe's 0x10-byte layout");
// offsetof on a class with a vtable is conditionally-supported; GCC/Clang
// reject it under this target's -Werror, so the member checks run on the
// 32-bit MSVC build only (the one laid against the exe).
#if defined(_MSC_VER) && defined(_M_IX86)
static_assert(sizeof(void*) != 4 || offsetof(CFile, m_hFile) == 0x4,
    "CFile::m_hFile must sit at the exe offset 0x4");
static_assert(sizeof(void*) != 4 || offsetof(CFile, m_lastOp) == 0x8,
    "CFile::m_lastOp must sit at the exe offset 0x8");
static_assert(sizeof(void*) != 4 || offsetof(CFile, m_path) == 0xC,
    "CFile::m_path must sit at the exe offset 0xC");
#endif

struct CFileStatus {
    CTime m_ctime, m_mtime, m_atime;
    ULONGLONG m_size;
    BYTE m_attribute;
    char m_szFullName[MAX_PATH];
};
