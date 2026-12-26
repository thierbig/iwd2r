#include "CResFile.h"

#include "CChitin.h"
#include "CUtil.h"

// NOTE: Inlined in `CDimm::CreateKeyTable`.
CResFile::CResFile()
{
    m_nIndex = 0;
    m_pHeader = NULL;
    m_pVarEntries = NULL;
    m_pFixedEntries = NULL;
    field_20 = NULL;
    m_bOpen = FALSE;
    field_4 = 0;
    m_nCacheCount = 0;
    m_nRefCount = 0;
    field_38 = 0;
}

// 0x7898F0
CResFile::~CResFile()
{
    if (m_bOpen) {
        CloseFile();
    }
}

// 0x789950
BOOL CResFile::AddCacheCount()
{
    EnterCriticalSection(&(g_pChitin->field_35C));

    while (g_pChitin->cDimm.cResCache.field_110 == 1) {
        LeaveCriticalSection(&(g_pChitin->field_35C));
        while (g_pChitin->cDimm.cResCache.field_110 == 1) {
            SleepEx(50, FALSE);
        }
        EnterCriticalSection(&(g_pChitin->field_35C));
    }

    if (m_nRefCount != 0) {
        LeaveCriticalSection(&(g_pChitin->field_35C));
        return FALSE;
    }

    if (m_nCacheCount == 0) {
        m_nCacheCount = 0;
    }
    m_nCacheCount++;

    g_pChitin->cDimm.cResCache.field_110 = 1;
    LeaveCriticalSection(&(g_pChitin->field_35C));

    return TRUE;
}

// 0x789A20
DWORD CResFile::GetCachingRequirement()
{
    CString sResFileName;
    CString sResolvedResFileName;
    WORD nDrive = 0;
    CFile cFile;

    // The original first resolves the resource cache through a local pointer and
    // asserts on it (ChDimm.cpp lines 0x1C9E / 0x1CA0); the cache-initialized
    // check is the first DWORD of CResCache.
    CResCache* pResCache = &(g_pChitin->cDimm.cResCache);
    UTIL_ASSERT(pResCache != NULL);
    UTIL_ASSERT(pResCache->m_bInitialized == TRUE);

    // Already referenced by an open resource — never a caching candidate.
    if (m_nRefCount > 0) {
        return 0;
    }

    // 0x789AD8: 0x7E9BF7 is the CRT `_getcwd` (lock 0xC, `_getdcwd(0, ...)`,
    // unlock); the buffer is never read, only a failure bails out.
    char szCurrentDirectory[MAX_PATH];
    if (_getcwd(szCurrentDirectory, MAX_PATH) == NULL) {
        return 0;
    }

    // NOTE: Dead stores omitted — the original also copies cResCache.m_sDirName
    // and re-copies the KEY file-name entry into locals that are never read.

    if (!g_pChitin->cDimm.GetResFileName(m_nIndex, sResFileName, nDrive, TRUE)) {
        return 0;
    }

    // File already on the local hard disk (hd0) or in a configured data
    // directory — nothing to cache. Only CD drives (2/4/8/16) proceed.
    if ((nDrive & 1) != 0 || (nDrive & 0x200) != 0) {
        return 0;
    }

    if (!g_pChitin->lAliases.ResolveFileName(sResFileName, sResolvedResFileName)) {
        return 0;
    }

    if (!cFile.Open(sResolvedResFileName, CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareDenyWrite, NULL)) {
        return 0;
    }

    // Compressed BIFC V1.0 archives store the uncompressed size in the header;
    // every other file is measured by its actual length.
    BYTE header[12];
    DWORD dwSize;
    if (cFile.Read(header, 12) == 12
        && _strnicmp(reinterpret_cast<const char*>(header), "BIFCV1.0", 8) == 0) {
        dwSize = *reinterpret_cast<DWORD*>(header + 8);
    } else {
        dwSize = cFile.GetLength();
    }

    cFile.Close();
    return dwSize;
}

// 0x789CE0
BOOL CResFile::LoadCache()
{
    CString sDirName; // copy of cResCache.m_sDirName
    CString sResFileName;
    CString sKeyName; // KEY file-name entry
    CString sResolvedResFileName;
    CString sCacheFileName; // WriteSetUp destination
    WORD nDrive = 0;

    // The original resolves the resource cache through a local pointer and
    // asserts on it (ChDimm.cpp lines 0x1D39 / 0x1D3B).
    CResCache* pResCache = &(g_pChitin->cDimm.cResCache);
    UTIL_ASSERT(pResCache != NULL);
    UTIL_ASSERT(pResCache->m_bInitialized == TRUE);

    // Already referenced by an open resource — never a caching candidate.
    if (m_nRefCount != 0) {
        return FALSE;
    }

    // 0x7E9BF7 is the CRT `_getcwd` (mislabelled "GetGameBaseFolder"); the
    // buffer is only ever restored via `_chdir` on the copy path below.
    char szCurrentDirectory[MAX_PATH];
    if (_getcwd(szCurrentDirectory, MAX_PATH) == NULL) {
        return FALSE;
    }

    sDirName = pResCache->m_sDirName;

    if (!g_pChitin->cDimm.GetResFileName(m_nIndex, sResFileName, nDrive, TRUE)) {
        return FALSE;
    }

    // KEY file-name entry — skipped (not failed) when the table is
    // uninitialized or the index is out of range.
    if (g_pChitin->cDimm.m_cKeyTable.m_bInitialized != FALSE
        && m_nIndex < g_pChitin->cDimm.m_cKeyTable.m_nResFiles) {
        sKeyName = reinterpret_cast<char*>(g_pChitin->cDimm.m_cKeyTable.m_pResFileNameEntries)
            + g_pChitin->cDimm.m_cKeyTable.m_pResFileNameEntries[m_nIndex].nFileNameOffset;
    }

    // File already on the local hard disk (hd0) — nothing to cache.
    if ((nDrive & 1) != 0) {
        return FALSE;
    }

    // Already in the cache directory — cheap path: no `_chdir` happens, the
    // pending-cache flag is cleared and the file is only re-registered.
    if ((nDrive & 0x200) != 0) {
        if (!AddCacheCount()) {
            return FALSE;
        }

        pResCache->AccessFileInCache(m_nIndex);

        EnterCriticalSection(&(g_pChitin->field_35C));
        pResCache->field_110 = 0;
        LeaveCriticalSection(&(g_pChitin->field_35C));

        return TRUE;
    }

    if (!g_pChitin->lAliases.ResolveFileName(sResFileName, sResolvedResFileName)) {
        return FALSE;
    }

    if (!g_pChitin->cDimm.WriteSetUp(sDirName + sKeyName, sCacheFileName)) {
        return FALSE;
    }

    // Hold off while a synchronous update or display refresh is in flight.
    while (g_pChitin->m_bInSynchronousUpdate == 1 || g_pChitin->m_bDisplayStale == 1) {
        SleepEx(5, FALSE);
    }

    if (!AddCacheCount()) {
        return FALSE;
    }

    if (!pResCache->CopyFile(m_nIndex, sKeyName, sResolvedResFileName, sCacheFileName)) {
        // Roll the cache count back and leave the pending-cache flag clear.
        EnterCriticalSection(&(g_pChitin->field_35C));
        if (m_nCacheCount > 1) {
            m_nCacheCount -= 1;
        } else {
            m_nCacheCount = 0;
        }
        pResCache->field_110 = 0;
        LeaveCriticalSection(&(g_pChitin->field_35C));

        _chdir(szCurrentDirectory);
        return FALSE;
    }

    EnterCriticalSection(&(g_pChitin->field_35C));
    pResCache->field_110 = 0;
    LeaveCriticalSection(&(g_pChitin->field_35C));

    _chdir(szCurrentDirectory);
    return TRUE;
}

// 0x78A080
BOOL CResFile::CloseFile()
{
    if (m_bOpen) {
        if (m_pHeader != NULL) {
            delete m_pHeader;
            m_pHeader = NULL;
        }

        if (m_pVarEntries != NULL) {
            delete[] m_pVarEntries;
            m_pVarEntries = NULL;
        }

        if (m_pFixedEntries != NULL) {
            delete[] m_pFixedEntries;
            m_pFixedEntries = NULL;
        }

        if (field_20 != NULL) {
            delete field_20;
            field_20 = NULL;
        }

        m_cFile.Close();
        m_bOpen = FALSE;
        field_38 = 0;
    }

    return TRUE;
}

// 0x78A0F0
BOOL CResFile::GetFileName(CString& sResFileName)
{
    CString sKeyName; // the KEY file-name entry
    CString sName; // working copy

    // NOTE: The original also constructs a third local CString that is never
    // used (initialized and destructed, 0x78A10E / 0x78A218).
    //
    // KEY file-name entry — fails when the table is uninitialized or the
    // index is out of range (unsigned compare, 0x78A13F).
    if (g_pChitin->cDimm.m_cKeyTable.m_bInitialized == FALSE
        || m_nIndex >= g_pChitin->cDimm.m_cKeyTable.m_nResFiles) {
        return FALSE;
    }

    sKeyName = reinterpret_cast<char*>(g_pChitin->cDimm.m_cKeyTable.m_pResFileNameEntries)
        + g_pChitin->cDimm.m_cKeyTable.m_pResFileNameEntries[m_nIndex].nFileNameOffset;
    sName = sKeyName;

    // Strip the path: keep only what follows the last backslash
    // (0x78A172-0x78A1C5).
    INT nFind = sName.Find('\\');
    while (nFind != -1) {
        sName = sName.Right(sName.GetLength() - nFind - 1);
        nFind = sName.Find('\\');
    }

    // Strip the extension: everything but the last four characters (".bif").
    sResFileName = sName.Left(sName.GetLength() - 4);

    return TRUE;
}

// #guess
// 0x78A280
DWORD CResFile::GetFileSize(RESID resID)
{
    if (!m_bOpen) {
        return 0;
    }

    if (m_pHeader != NULL) {
        if ((resID & 0xFC000) != 0) {
            UINT nIndex = (resID >> 14) & 0x3F;
            if (nIndex <= m_pHeader->nFixedRes) {
                return m_pFixedEntries[nIndex - 1].nSize;
            }
        } else {
            UINT nIndex = resID & 0x3FFF;
            if (nIndex < m_pHeader->nVarRes) {
                return m_pVarEntries[nIndex].nSize;
            }
        }
    }

    if (field_20 != NULL) {
        // 0x78A280: the exe dereferences the DWORD two bytes into the record
        // field_20 points at; the tree used to return the address itself.
        // field_20's producer is still not located (the fallback never fires
        // in the Frida captures, docs/evidence/78A280.md), so the record's
        // C++ type stays unknown.
        return *reinterpret_cast<DWORD*>(reinterpret_cast<unsigned char*>(field_20) + 2);
    }

    return 0;
}

// 0x78A2F0
BOOL CResFile::OpenFile()
{
    CString sResFileName;
    WORD nDrive = 0;
    CString sResolvedResFileName;

    if (m_bOpen) {
        CloseFile();
    }

    if (!g_pChitin->cDimm.GetResFileName(m_nIndex, sResFileName, nDrive, FALSE)) {
        return FALSE;
    }

    if (!g_pChitin->lAliases.ResolveFileName(sResFileName, sResolvedResFileName)) {
        sResolvedResFileName = sResFileName;
    }

    if (!m_cFile.Open(sResolvedResFileName, CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareDenyWrite, NULL)) {
        return FALSE;
    }

    m_pHeader = new BIFF_HEADER;
    if (m_pHeader == NULL) {
        m_cFile.Close();
        return FALSE;
    }

    if (m_cFile.Read(m_pHeader, sizeof(BIFF_HEADER)) != sizeof(BIFF_HEADER)) {
        m_cFile.Close();
        delete m_pHeader;
        m_pHeader = NULL; // 0x78A7AA
        return FALSE;
    }

    if (memcmp(&(m_pHeader->dwFileType), "BIFF", 4) != 0 || memcmp(&(m_pHeader->dwVersion), "V1  ", 4) != 0) {
        if (memcmp(&(m_pHeader->dwFileType), "BIFC", 4) != 0) {
            m_cFile.Close();
            delete m_pHeader;
            m_pHeader = NULL; // 0x78A7AA
            return FALSE;
        }

        CString v34;
        CString v36;
        CString v37;
        CString v35;

        m_cFile.Close();

        v35 = g_pChitin->cDimm.cResCache.m_sDirName;

        if (!g_pChitin->cDimm.m_cKeyTable.m_bInitialized) {
            // NOTE: Leaking `m_pHeader`.
            return FALSE;
        }

        if (m_nIndex >= g_pChitin->cDimm.m_cKeyTable.m_nResFiles) {
            // NOTE: Leaking `m_pHeader`.
            return FALSE;
        }

        v34 = reinterpret_cast<char*>(g_pChitin->cDimm.m_cKeyTable.m_pResFileNameEntries) + g_pChitin->cDimm.m_cKeyTable.m_pResFileNameEntries[m_nIndex].nFileNameOffset;
        if (!g_pChitin->cDimm.WriteSetUp(v35 + v34, v36)) {
            // NOTE: Leaking `m_pHeader`.
            return FALSE;
        }

        if (!g_pChitin->lAliases.ResolveFileName(sResFileName, sResolvedResFileName)) {
            sResolvedResFileName = sResFileName;
        }

        if (!g_pChitin->cDimm.cResCache.CopyFile(m_nIndex, v34, sResolvedResFileName, v36)) {
            // NOTE: Leaking `m_pHeader`.
            return FALSE;
        }

        sResFileName = v35 + v34;
        if (!g_pChitin->lAliases.ResolveFileName(sResFileName, sResolvedResFileName)) {
            sResolvedResFileName = sResFileName;
        }

        if (!m_cFile.Open(sResolvedResFileName, CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareDenyWrite, NULL)) {
            // NOTE: Leaking `m_pHeader`.
            return FALSE;
        }

        if (m_cFile.Read(m_pHeader, sizeof(BIFF_HEADER)) != sizeof(BIFF_HEADER)) {
            m_cFile.Close();
            delete m_pHeader;
            m_pHeader = NULL;
            return FALSE;
        }
    }

    m_cFile.Seek(m_pHeader->nTableOffset, CFile::SeekPosition::begin);

    if (m_pHeader->nVarRes != 0) {
        m_pVarEntries = new BIFF_VARTABLEENTRY[m_pHeader->nVarRes];
        if (m_pVarEntries == NULL) {
            m_cFile.Close();
            delete m_pHeader;
            m_pHeader = NULL; // 0x78A7AA
            return FALSE;
        }

        if (m_cFile.Read(m_pVarEntries, sizeof(BIFF_VARTABLEENTRY) * m_pHeader->nVarRes) < sizeof(BIFF_VARTABLEENTRY) * m_pHeader->nVarRes) {
            m_cFile.Close();
            delete m_pHeader;
            m_pHeader = NULL;
            delete[] m_pVarEntries;
            m_pVarEntries = NULL;
            return FALSE;
        }
    }

    if (m_pHeader->nFixedRes != 0) {
        m_pFixedEntries = new BIFF_FIXEDTABLEENTRY[m_pHeader->nFixedRes];
        if (m_pFixedEntries == NULL) {
            m_cFile.Close();
            delete m_pHeader;
            m_pHeader = NULL;

            if (m_pVarEntries != NULL) {
                delete[] m_pVarEntries;
                m_pVarEntries = NULL;
            }

            return FALSE;
        }

        if (m_cFile.Read(m_pFixedEntries, sizeof(BIFF_FIXEDTABLEENTRY) * m_pHeader->nFixedRes) < sizeof(BIFF_FIXEDTABLEENTRY) * m_pHeader->nFixedRes) {
            m_cFile.Close();
            delete m_pHeader;
            m_pHeader = NULL;

            if (m_pVarEntries != NULL) {
                delete[] m_pVarEntries;
                m_pVarEntries = NULL;
            }

            delete[] m_pFixedEntries;
            m_pFixedEntries = NULL;

            return FALSE;
        }
    }

    m_bOpen = TRUE;

    if (sResFileName.Left(2).Compare("cd") == 0) {
        field_38 = TRUE;
    }

    return TRUE;
}

// 0x78A7E0
UINT CResFile::ReadResource(RESID resID, LPVOID lpBuf, UINT nCount, UINT nOffset)
{
    if (lpBuf == NULL) {
        return 0;
    }

    if (!m_bOpen) {
        return 0;
    }

    if (m_pHeader != NULL) {
        if ((resID & 0xFC000) != 0) {
            UINT nIndex = (resID >> 14) & 0x3F;
            if (nIndex > m_pHeader->nFixedRes) {
                return 0;
            }

            BIFF_FIXEDTABLEENTRY* pEntry = &(m_pFixedEntries[nIndex - 1]);
            UINT nNumber = resID & 0x3FFF;
            if (nNumber >= pEntry->nNumber) {
                return 0;
            }

            if (nCount > pEntry->nSize) {
                nCount = pEntry->nSize;
            }

            m_cFile.Seek(nOffset + pEntry->nOffset + nNumber * pEntry->nSize, CFile::SeekPosition::begin);
            return m_cFile.Read(static_cast<unsigned char*>(lpBuf) + nOffset, nCount);
        } else {
            UINT nIndex = resID & 0x3FFF;
            if (nIndex < m_pHeader->nVarRes) {
                BIFF_VARTABLEENTRY* pEntry = &(m_pVarEntries[nIndex]);
                if (nCount > pEntry->nSize) {
                    nCount = pEntry->nSize;
                }

                m_cFile.Seek(nOffset + pEntry->nOffset, CFile::SeekPosition::begin);
                return m_cFile.Read(static_cast<unsigned char*>(lpBuf) + nOffset, nCount);
            }
            return 0;
        }
    }

    if (field_20 != NULL) {
        m_cFile.Seek(0, CFile::SeekPosition::begin);
        return m_cFile.Read(static_cast<unsigned char*>(lpBuf) + nOffset, nCount);
    }

    return 0;
}

// 0x78A900
void CResFile::UnCache()
{
    EnterCriticalSection(&(g_pChitin->field_35C));

    if (m_nCacheCount > 1) {
        m_nCacheCount -= 1;
    } else {
        m_nCacheCount = 0;
    }

    LeaveCriticalSection(&(g_pChitin->field_35C));

    g_pChitin->cDimm.cResCache.AccessFileInCache(m_nIndex);
}
