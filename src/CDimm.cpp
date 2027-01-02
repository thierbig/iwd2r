#include "CDimm.h"

#include "AtomicAdd.h"
#include "CChitin.h"
#include "CRes.h"
#include "CResFile.h"
#include "CUtil.h"

#include <string>

// The order of the resource locks (g_pChitin's), outermost first:
//   field_314  the key table, and every free of a resource's data
//   field_2FC  the lists, dwFlags and the request counts
//   field_32C  the read under way
//   field_35C  the files' reference counts
// Any of them may be skipped, none may be taken while a later one is held.
// Every caller of ServiceRequest and PartialServiceRequest holds field_314:
// Alloc, inside, frees other resources while it holds field_2FC.
// CRes::OnResourceServiced and OnResourceFreed run under field_2FC: an override
// must not take any other lock.

// iwd2r: keeps a resource's file open while the resource server reads it. The
// caller of CancelRequest closes the file of the last request, and the server
// may be reading that request's data. A demand holds its own count already.
class CResFileInUse {
public:
    CResFileInUse(CResFile* pResFile)
        : m_pResFile(pResFile)
        , m_bInUse(FALSE)
    {
        if (m_pResFile != NULL) {
            EnterCriticalSection(&(g_pChitin->field_35C));
            if (m_pResFile->m_nRefCount > 0) {
                m_pResFile->m_nRefCount++;
                m_bInUse = TRUE;
            }
            LeaveCriticalSection(&(g_pChitin->field_35C));
        }
    }

    ~CResFileInUse()
    {
        if (m_bInUse) {
            EnterCriticalSection(&(g_pChitin->field_35C));
            if (m_pResFile->m_nRefCount > 1) {
                m_pResFile->m_nRefCount--;
            } else {
                m_pResFile->CloseFile();
                m_pResFile->m_nRefCount = 0;
            }
            LeaveCriticalSection(&(g_pChitin->field_35C));
        }
    }

    // The last request was cancelled: the file is closed or about to be.
    BOOL IsGone() const { return m_pResFile != NULL && !m_bInUse; }

private:
    CResFileInUse(const CResFileInUse&);
    CResFileInUse& operator=(const CResFileInUse&);

    CResFile* m_pResFile;
    BOOL m_bInUse;
};

// #binary-identical
// 0x781E60
CDimm::CDimm()
{
    field_2A4 = FALSE;
    field_295 = FALSE;
    field_296 = FALSE;
    field_297 = FALSE;

    MEMORYSTATUS memoryStatus;
    memoryStatus.dwLength = sizeof(MEMORYSTATUS);

    field_0 = 0;
    field_4 = 0;
    field_8 = 0;
    field_DA = 0;
    field_CE = NULL;
    field_274 = NULL;
    field_270 = NULL;
    field_D2 = 0;
    field_E6 = 0;

    GlobalMemoryStatus(&memoryStatus);

    field_EA = 1;
    field_2A0 = 0;
    dwTotalPhysicalMemory = memoryStatus.dwTotalPhys;

    field_D6 = 12000000;
    field_29C = 0;
    m_ppResFiles = NULL;
    m_nResFiles = 0;
    m_bTemporaryKeyAdd = FALSE;
    m_bTemporaryDirAdd = FALSE;
    m_bCDSwitchActivated = FALSE;
}

// 0x782020
CDimm::~CDimm()
{
    m_lDirectories.RemoveAll();

    // DEVIATION: the exe frees the key table's m_pResFileNameEntries
    // (0x7820D4) and then runs ~CResCache, which clears a flag in that freed
    // table for every cached file. Emptying the cache first avoids the
    // use-after-free; the flags die with the table either way.
    if (!cResCache.m_lEntries.IsEmpty()) {
        cResCache.RemoveAllEntries();
    }

    // The free of m_cKeyTable.m_pResFileNameEntries (+0x250) belongs to
    // ~CDimmKeyTable and is emitted at the member-dtor slot: after
    // m_lDirectories, before cResCache.
}

// 0x782240
BOOL CDimm::AddToDirectoryList(const CString& sDirName, BOOL bRescan)
{
    CString sResolvedDirName;
    CString sExistingDirName;

    if (!g_pChitin->lAliases.ResolveFileName(sDirName, sResolvedDirName)) {
        sResolvedDirName = sDirName;
    }

    int index = 0;
    POSITION pos = m_lDirectories.GetHeadPosition();
    while (pos != NULL) {
        sExistingDirName = m_lDirectories.GetAt(pos);
        if (sResolvedDirName.CompareNoCase(sExistingDirName) == 0) {
            // NOTE: Not sure why it returns false.
            return FALSE;
        }

        index++;
        m_lDirectories.GetNext(pos);
    }

    if (index < 64) {
        m_lDirectories.AddTail(sResolvedDirName);
        if (m_cKeyTable.m_bInitialized) {
            if (bRescan) {
                CString v3;
                // NOTE: Strange code, unclear why `GetElementInDirectoryList`
                // is called on global obtained via `CChitin`, while subsequent
                // call to `RescanDirectoryNumberAndName` is called on `this`.
                if (g_pChitin->cDimm.GetElementInDirectoryList(index, v3) == TRUE) {
                    // DEVIATION: the exe rescans without the lock here;
                    // the drawing may be looking a key up, see GetResObject.
                    EnterCriticalSection(&(g_pChitin->field_314));
                    m_cKeyTable.RescanDirectoryNumberAndName(index, v3);
                    LeaveCriticalSection(&(g_pChitin->field_314));
                }
            }
        }
        return TRUE;
    }

    return FALSE;
}

// #design-flaw: Accepting `cResRef` object produces unncessary copies at call sites.
// 0x7823C0
BOOL CDimm::AddTemporaryKey(const CString& sDirName, CResRef cResRef, USHORT nType)
{
    // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
    // __LINE__: 236
    UTIL_ASSERT(m_bTemporaryKeyAdd == FALSE);

    if (FindDirectoryInDirectoryList(sDirName) == DIMM_NOT_IN_DIRECTORY_LIST) {
        m_bTemporaryDirAdd = TRUE;
        AddToDirectoryList(sDirName, FALSE);
    } else {
        m_bTemporaryDirAdd = FALSE;
    }

    int dirValue = FindDirectoryInDirectoryList(sDirName);

    // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
    // __LINE__: 249
    UTIL_ASSERT(dirValue != DIMM_NOT_IN_DIRECTORY_LIST);

    // DEVIATION: see AddToDirectoryList; no lock in the exe.
    EnterCriticalSection(&(g_pChitin->field_314));
    m_cKeyTable.AddKey(cResRef, nType, static_cast<DWORD>(~dirValue) << 20);
    LeaveCriticalSection(&(g_pChitin->field_314));

    m_bTemporaryKeyAdd = TRUE;

    return TRUE;
}

// #design-flaw: Accepting `cResRef` object produces unncessary copies at call sites.
// 0x782470
BOOL CDimm::RemoveTemporaryKey(const CString& sDirName, CResRef cResRef, USHORT nType)
{
    // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
    // __LINE__: 285
    UTIL_ASSERT(m_bTemporaryKeyAdd == TRUE);

    // DEVIATION: see AddToDirectoryList; no lock in the exe.
    EnterCriticalSection(&(g_pChitin->field_314));

    CDimmKeyTableEntry* pKey = m_cKeyTable.FindKey(cResRef, nType, 1);

    // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
    // __LINE__: 9884
    UTIL_ASSERT(pKey != NULL);

    // NOTE: Huge distance in line numbers implies inlining.

    pKey->resRef = "";
    pKey->pRes = NULL;
    pKey->nID = -1;
    pKey->field_10 = 0;
    pKey->nResType = -1;
    pKey->bUpdated = 0;

    LeaveCriticalSection(&(g_pChitin->field_314));

    if (m_bTemporaryDirAdd == TRUE) {
        m_bTemporaryDirAdd = FALSE;
        RemoveFromDirectoryList(sDirName, 0);
    }

    m_bTemporaryKeyAdd = FALSE;

    return TRUE;
}

// 0x782550
int CDimm::CancelRequest(CRes* pRes)
{
    // DEVIATION: the exe counts and tests outside the lock; see Request.
    EnterCriticalSection(&(g_pChitin->field_2FC));

    if (pRes->field_44 > 0) {
        pRes->field_44--;
        if (pRes->field_44 == 0 && pRes->field_40 == 0) {
            if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x08) == 0) {
                if (pRes->m_pCurrentList != NULL) {
                    pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                    pRes->m_pCurrentList = NULL;
                    pRes->m_pCurrentListPos = NULL;
                }

                if ((pRes->dwFlags & (CRes::Flags::RES_FLAG_0x04 | CRes::Flags::RES_FLAG_0x10)) != 0) {
                    pRes->m_pCurrentList = &m_lFreed;
                    pRes->m_pCurrentListPos = m_lFreed.AddTail(pRes);
                    pRes->dwFlags |= CRes::Flags::RES_FLAG_0x08;
                }
            }
        }

        LeaveCriticalSection(&(g_pChitin->field_2FC));

        if ((pRes->m_nID >> 20) < m_nResFiles && (pRes->m_nID & 0xFFF00000) < 0xFC000000) {
            CResFile* pResFile = m_ppResFiles[pRes->m_nID >> 20];

            EnterCriticalSection(&(g_pChitin->field_35C));

            if (pResFile->m_nRefCount > 1) {
                pResFile->m_nRefCount--;
            } else {
                pResFile->CloseFile();
                pResFile->m_nRefCount = 0;
            }

            LeaveCriticalSection(&(g_pChitin->field_35C));
        }
    } else {
        pRes->field_44 = 0;

        LeaveCriticalSection(&(g_pChitin->field_2FC));
    }

    return 0;
}

// 0x782650
BOOL CDimm::CDScan(USHORT a2)
{
    char szCurrentDirectory[260];
    char buffer[8];
    CString sResolvedFilePath;

    if (_getcwd(szCurrentDirectory, sizeof(szCurrentDirectory)) == NULL) {
        // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
        // __LINE__: 439
        UTIL_ASSERT(FALSE);
    }

    for (int v1 = 0; v1 < 8; v1++) {
        USHORT v2;
        switch (v1) {
        case 0:
            v2 = 2;
            break;
        case 1:
            v2 = 4;
            break;
        case 2:
            v2 = 8;
            break;
        case 3:
            v2 = 16;
            break;
        default:
            v2 = 0;
            break;
        }

        if ((a2 & v2) != 0) {
            sprintf(buffer, "cd%01d:\\", v1);
            if (g_pChitin->lAliases.ResolveFileName(CString(buffer), sResolvedFilePath) == TRUE) {
                if (_chdir(sResolvedFilePath) == 0) {
                    USHORT v3;
                    switch (v1) {
                    case 0:
                        v3 = 2;
                        break;
                    case 1:
                        v3 = 4;
                        break;
                    case 2:
                        v3 = 8;
                        break;
                    case 3:
                        v3 = 16;
                        break;
                    default:
                        v3 = 0;
                        break;
                    }

                    field_EA |= v3;
                } else {
                    USHORT v4;
                    switch (v1) {
                    case 0:
                        v4 = 2;
                        break;
                    case 1:
                        v4 = 4;
                        break;
                    case 2:
                        v4 = 8;
                        break;
                    case 3:
                        v4 = 16;
                        break;
                    default:
                        v4 = 0;
                        break;
                    }

                    field_EA &= ~v4;
                }

                // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
                // __LINE__: 463
                UTIL_ASSERT(_chdir(szCurrentDirectory) == 0);
            } else {
                USHORT v5;
                switch (v1) {
                case 0:
                    v5 = 2;
                    break;
                case 1:
                    v5 = 4;
                    break;
                case 2:
                    v5 = 8;
                    break;
                case 3:
                    v5 = 16;
                    break;
                default:
                    v5 = 0;
                    break;
                }

                field_EA &= ~v5;
            }
        }
    }

    return TRUE;
}

// 0x7828D0
WORD CDimm::CDSwitch(WORD drive, CString& sDrive, BOOLEAN a3)
{
    // NOTE: The CD request is deliberately not ported. The original opens the
    // drive's CD volume and, when the disc is absent, asks the player to
    // insert it and retries (the CFileFind loop, 0x7828D0-0x7838F6); our
    // platform has no CD medium - platform/fs.cpp re-roots the install's HD0:
    // aliases onto the data folder - so every resource is local and a failed
    // drive lookup means the install is incomplete. Returning 0 keeps the
    // original player-cancel semantics: the ported caller
    // (CDimm::GetResFileName) still exits with EXIT_SUCCESS on it. Residual
    // (docs/followups.md): aliases outside HD0 are not re-rooted.
    fprintf(stderr, "iwd2r: no drive holds %s (drives 0x%x); the CD request is not ported, quitting\n", static_cast<const char*>(sDrive), drive);
    fflush(stderr);

    return 0;
}

bool CDimm::m_bColonNames = false;

// DEVIATION: bound the exe's ASCIIZ reads to the file table. Like the
// exe, use the actual terminator, not the sometimes inaccurate size word.
static BOOL RebaseArchiveNames(KEYFILE_RESFILENAME* files, const KEYFILE_HEADER& header, size_t size)
{
    if (header.nResFiles > size / sizeof(*files)) {
        return FALSE;
    }

    const char* bytes = reinterpret_cast<const char*>(files);
    size_t names = header.nResFiles * sizeof(*files);
    while (size > names && bytes[size - 1] != '\0') {
        size--;
    }
    for (DWORD k = 0; k < header.nResFiles; k++) {
        files[k].nFileNameOffset -= header.nOffsetToFileTable;
        size_t offset = files[k].nFileNameOffset;
        if (offset < names || offset >= size || bytes[offset] == '\0') {
            return FALSE;
        }
    }
    return TRUE;
}

// 0x783920
BOOL CDimm::CreateKeyTable()
{
    CFile keyFile;
    CString v1;

    if (!keyFile.Open(g_pChitin->GetKeyFileName(), CFile::OpenFlags::modeRead, NULL)) {
        m_cKeyTable.m_bInitialized = FALSE;
        return FALSE;
    }

    KEYFILE_HEADER keyFileHeader;
    if (keyFile.Read(&keyFileHeader, sizeof(keyFileHeader)) != sizeof(keyFileHeader)
        || keyFileHeader.nOffsetToFileTable < sizeof(keyFileHeader)
        || keyFileHeader.nOffsetToKeyTable < keyFileHeader.nOffsetToFileTable) {
        m_cKeyTable.m_bInitialized = FALSE;
        return FALSE;
    }

    if (memcmp(&(keyFileHeader.nFileType), "KEY ", 4) != 0) {
        m_cKeyTable.m_bInitialized = FALSE;
        return FALSE;
    }

    if (memcmp(&(keyFileHeader.nFileVersion), "V1  ", 4) != 0) {
        m_cKeyTable.m_bInitialized = FALSE;
        return FALSE;
    }

    if (keyFileHeader.nResFiles == 0 && keyFileHeader.nKeys == 0) {
        m_cKeyTable.m_bInitialized = FALSE;
        return FALSE;
    }

    if (m_cKeyTable.BuildNewTable(1024 - static_cast<int>(static_cast<double>(keyFileHeader.nKeys) / -0.85)) != 1) {
        m_cKeyTable.m_bInitialized = FALSE;
        return FALSE;
    }

    size_t fileTableSize = keyFileHeader.nOffsetToKeyTable - keyFileHeader.nOffsetToFileTable;
    m_cKeyTable.m_nEntries = m_cKeyTable.m_nNewEntries;
    m_cKeyTable.m_pEntries = m_cKeyTable.m_pNewEntries;

    m_cKeyTable.m_pResFileNameEntries = reinterpret_cast<KEYFILE_RESFILENAME*>(malloc(fileTableSize));
    if (m_cKeyTable.m_pResFileNameEntries == NULL) {
        m_cKeyTable.m_bInitialized = FALSE;
        m_cKeyTable.m_nResFiles = 0;
        m_cKeyTable.DestroyTable(this);
        return FALSE;
    }

    m_cKeyTable.m_nResFiles = keyFileHeader.nResFiles;

    keyFile.Seek(keyFileHeader.nOffsetToFileTable, CFile::SeekPosition::begin);
    if (keyFile.Read(m_cKeyTable.m_pResFileNameEntries, fileTableSize) != fileTableSize
        || !RebaseArchiveNames(m_cKeyTable.m_pResFileNameEntries, keyFileHeader, fileTableSize)) {
        m_cKeyTable.m_bInitialized = FALSE;
        m_cKeyTable.m_nResFiles = 0;
        m_cKeyTable.DestroyTable(this);
        return FALSE;
    }

    m_nResFiles = m_cKeyTable.m_nResFiles;
    bool bColonNames = false;
    for (UINT k = 0; k < m_cKeyTable.m_nResFiles; k++) {
        const char* pName = reinterpret_cast<const char*>(m_cKeyTable.m_pResFileNameEntries) + m_cKeyTable.m_pResFileNameEntries[k].nFileNameOffset;
        for (; *pName != '\0'; pName++) {
            bColonNames |= *pName == ':';
        }
    }
    if (m_bColonNames != bColonNames) {
        m_bColonNames = bColonNames;
    }
    m_ppResFiles = reinterpret_cast<CResFile**>(malloc(sizeof(m_ppResFiles) * m_cKeyTable.m_nResFiles));
    if (m_ppResFiles == NULL) {
        free(m_cKeyTable.m_pResFileNameEntries);
        m_nResFiles = 0;
        m_cKeyTable.m_nResFiles = 0;
        m_cKeyTable.m_bInitialized = FALSE;
        m_cKeyTable.DestroyTable(this);
        return FALSE;
    }

    for (UINT n = 0; n < m_nResFiles; n++) {
        m_ppResFiles[n] = new CResFile();
        m_ppResFiles[n]->m_nIndex = n;
    }

    keyFile.Seek(keyFileHeader.nOffsetToKeyTable, CFile::SeekPosition::begin);

    for (DWORD m = 0; m < keyFileHeader.nKeys; m++) {
        KEYFILE_KEYENTRY keyEntry;
        keyFile.Read(&keyEntry, sizeof(keyEntry));
        m_cKeyTable.AddKey(CResRef(keyEntry.resRef), keyEntry.nType, keyEntry.nID);
    }

    for (int nDirIndex = 0; GetElementInDirectoryList(nDirIndex, v1) == TRUE; nDirIndex++) {
        CString sDirName;
        if (g_pChitin->cDimm.GetElementInDirectoryList(nDirIndex, sDirName) == TRUE) {
            m_cKeyTable.RescanDirectoryNumberAndName(nDirIndex, sDirName);
        }
    }

    m_cKeyTable.m_bInitialized = TRUE;

    keyFile.Close();

    cResCache.RefreshStatus(CString(""));

    return TRUE;
}

// 0x783D00
void* CDimm::Demand(CRes* pRes)
{
    void* pData = InternalDemand(pRes);

    int v1 = 5;
    while (field_CE == pRes) {
        Release(pRes);
        Dump(pRes, 1, 0);
        pData = InternalDemand(pRes);

        if (field_CE != pRes) {
            break;
        }

        if (--v1 <= 0) {
            return NULL;
        }
    }

    if (pData != NULL) {
        // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
        // __LINE__: 1255
        UTIL_ASSERT(pRes != NULL);

        if (pRes->nSize >= 4) {
            BYTE* pBytes = reinterpret_cast<BYTE*>(pData) + pRes->nSize - 4;

            int v2 = 5;
            while (pBytes[0] == 'Y' && pBytes[1] == 'u' && pBytes[2] == 'k' && pBytes[3] == 'i') {
                Release(pRes);
                Dump(pRes, 1, 0);
                pData = InternalDemand(pRes);

                pBytes = reinterpret_cast<BYTE*>(pData) + pRes->nSize - 4;
                if (pBytes[0] != 'Y' || pBytes[1] != 'u' || pBytes[2] != 'k' || pBytes[3] != 'i') {
                    break;
                }

                if (--v2 <= 0) {
                    return NULL;
                }
            }
        }
    }

    return pData;
}

// 0x783E00
void* CDimm::InternalDemand(CRes* pRes)
{
    // DEVIATION: a plain inc in the exe. Both threads demand and release the
    // same resource, and a lost count frees data still in use.
    AtomicAdd(pRes->field_40, 1);
    field_8++;
    field_4 = 1;

    RESID nResID = pRes->GetID();
    if ((nResID >> 20) < m_nResFiles && (nResID & 0xFFF00000) < 0xFC000000) {
        CResFile* pResFile = m_ppResFiles[nResID >> 20];
        EnterCriticalSection(&(g_pChitin->field_35C));
        while (g_pChitin->cDimm.cResCache.field_110 == 1) {
            LeaveCriticalSection(&(g_pChitin->field_35C));
            while (g_pChitin->cDimm.cResCache.field_110 == 1) {
                SleepEx(50, 0);
            }
            EnterCriticalSection(&(g_pChitin->field_35C));
        }

        if (pResFile->m_nRefCount <= 0) {
            pResFile->m_nRefCount = 0;
            pResFile->OpenFile();
        }

        pResFile->m_nRefCount++;
        LeaveCriticalSection(&(g_pChitin->field_35C));
    }

    // DEVIATION: the exe first answers for a resource that is already loaded
    // here (0x783EF9-0x783F34), before it takes the lock. The other thread
    // frees unused data while it holds that lock, so it could free this
    // resource between our test and our use of it. Ours leaves the loaded
    // resource to the same steps below, under the lock.

    EnterCriticalSection(&(g_pChitin->field_314));

    if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x10) != 0) {
        field_0 = 1;
        if (pRes == field_CE) {
            field_270 = field_CE;
            PartialServiceRequest(field_CE, field_CE->nSize);
        }

        field_8--;
        field_0 = 0;
        field_4 = 0;
        LeaveCriticalSection(&(g_pChitin->field_314));

        EnterCriticalSection(&(g_pChitin->field_2FC));
        if (field_270 == pRes) {
            if (pRes != NULL) {
                if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0
                    && (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x20 | CRes::Flags::RES_FLAG_0x40)) == 0) {
                    pRes->dwFlags |= CRes::Flags::RES_FLAG_0x20;
                    pRes->OnResourceServiced();
                    pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x20;
                    pRes->dwFlags |= CRes::Flags::RES_FLAG_0x40;
                }
            }
        }
        LeaveCriticalSection(&(g_pChitin->field_2FC));
        if (pRes->field_40 == 1) {
            field_29C += pRes->nSize;
        }
        return pRes->m_pData;
    } else if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0) {
        field_8--;
        field_4 = 0;
        LeaveCriticalSection(&(g_pChitin->field_314));

        // DEVIATION: no lock in the exe here, unlike the two other branches:
        // the resource server changes dwFlags at the same time.
        EnterCriticalSection(&(g_pChitin->field_2FC));
        if (pRes != NULL) {
            if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0
                && (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x20 | CRes::Flags::RES_FLAG_0x40)) == 0) {
                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x20;
                pRes->OnResourceServiced();
                pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x20;
                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x40;
            }
        }
        LeaveCriticalSection(&(g_pChitin->field_2FC));

        if (pRes->field_40 == 1) {
            field_29C += pRes->nSize;
        }

        return pRes->m_pData;
    } else {
        field_270 = pRes;
        ServiceRequest(pRes);

        field_8--;
        field_4 = 0;
        LeaveCriticalSection(&(g_pChitin->field_314));

        EnterCriticalSection(&(g_pChitin->field_2FC));
        if (field_270 == pRes) {
            if (pRes != NULL) {
                if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0
                    && (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x20 | CRes::Flags::RES_FLAG_0x40)) == 0) {
                    pRes->dwFlags |= CRes::Flags::RES_FLAG_0x20;
                    pRes->OnResourceServiced();
                    pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x20;
                    pRes->dwFlags |= CRes::Flags::RES_FLAG_0x40;
                }
            }
        }
        LeaveCriticalSection(&(g_pChitin->field_2FC));

        if (pRes->field_40 == 1) {
            field_29C += pRes->nSize;
        }

        return pRes->m_pData;
    }
}

// 0x7840E0
void CDimm::DestroyKeyTable()
{
    if (m_cKeyTable.m_bInitialized == TRUE) {
        m_cKeyTable.DestroyTable(this);
    }

    if (m_ppResFiles != NULL) {
        for (unsigned int k = 0; k < m_nResFiles; k++) {
            CResFile* pResFile = m_ppResFiles[k];
            if (pResFile != NULL) {
                delete pResFile;
            }
            m_ppResFiles[k] = NULL;
        }

        free(m_ppResFiles);
        m_ppResFiles = NULL;
        m_nResFiles = 0;
    }
}

// 0x784170
BOOL CDimm::DirectoryCopyFiles(const CString& sSource, const CString& sDest)
{
    CString sResolvedSource;
    CString sResolvedDest;
    CString sExistingFileName;
    CString sNewFileName;
    CString sTemp;
    CString sPattern;

    if (!g_pChitin->lAliases.ResolveFileName(sSource, sResolvedSource)) {
        sResolvedSource = sSource;
    }

    if (!g_pChitin->lAliases.ResolveFileName(sDest, sResolvedDest)) {
        sResolvedDest = sDest;
    }

    if (!WriteSetUp(sDest + "foo.bar", sTemp)) {
        return FALSE;
    }

    sPattern = sResolvedSource + "*.*";

    WIN32_FIND_DATAA findFileData;
    HANDLE hFindFile = FindFirstFileA(sPattern, &findFileData);
    if (hFindFile == INVALID_HANDLE_VALUE) {
        return FALSE;
    }

    BOOL bResult = TRUE;
    do {
        if ((findFileData.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != FILE_ATTRIBUTE_DIRECTORY) {
            sExistingFileName = sResolvedSource + findFileData.cFileName;
            sNewFileName = sResolvedDest + findFileData.cFileName;

            if (!CopyFileA(sExistingFileName, sNewFileName, FALSE)) {
                bResult = FALSE;
            }
        }
    } while (FindNextFileA(hFindFile, &findFileData));

    FindClose(hFindFile);

    return bResult;
}

// 0x784880
BOOL CDimm::DirectoryRemoveFiles(const CString& sDirectoryName)
{
    CString sResolvedDirectoryName;
    CString sPath;
    CString sPattern;

    if (!g_pChitin->lAliases.ResolveFileName(sDirectoryName, sResolvedDirectoryName)) {
        sResolvedDirectoryName = sDirectoryName;
    }

    sPattern = sResolvedDirectoryName + "*.*";

    WIN32_FIND_DATAA findFileData;
    HANDLE hFindFile = FindFirstFileA(sPattern, &findFileData);
    if (hFindFile == INVALID_HANDLE_VALUE) {
        // Directory does not exists - OK.
        return TRUE;
    }

    BOOL bResult = TRUE;
    do {
        if ((findFileData.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != FILE_ATTRIBUTE_DIRECTORY) {
            sPath = sResolvedDirectoryName + findFileData.cFileName;
            if (!DeleteFileA(sPath)) {
                bResult = FALSE;
            }
        }
    } while (FindNextFileA(hFindFile, &findFileData));

    FindClose(hFindFile);

    return bResult;
}

// NOTE: `sSaveDir` is not read: the archive is always ICEWIND2.SAV
// (SaveGame passes its temp save folder as both).
//
// 0x784A50
BOOL CDimm::CompressDirectory(const CString& sTempDir, const CString& sSaveDir)
{
    CString sResolvedTempDir;
    CString sMainSaveFileName;
    CString sPattern;
    CString sFileName;

    CFile input;
    CFile output;

    BYTE* pSrc = NULL;
    BYTE* pDest = NULL;
    DWORD nMaxSrcSize = 0;
    DWORD nMaxDestSize = 0;

    sMainSaveFileName = "ICEWIND2.SAV";

    if (!g_pChitin->lAliases.ResolveFileName(sTempDir, sResolvedTempDir)) {
        sResolvedTempDir = sTempDir;
    }

    sPattern = sResolvedTempDir + "*.*";

    WIN32_FIND_DATAA findFileData;
    HANDLE hFindFile = FindFirstFileA(sPattern, &findFileData);
    if (hFindFile == INVALID_HANDLE_VALUE) {
        return FALSE;
    }

    if (!output.Open(sResolvedTempDir + sMainSaveFileName, CFile::OpenFlags::modeWrite | CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareExclusive | CFile::OpenFlags::modeCreate, NULL)) {
        FindClose(hFindFile);
        return FALSE;
    }

    output.Seek(0, CFile::SeekPosition::end);
    output.Write("SAV V1.0", 8);

    BOOL bResult = TRUE;

    do {
        if ((findFileData.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != FILE_ATTRIBUTE_DIRECTORY) {
            DWORD nFileNameLength = static_cast<DWORD>(strlen(findFileData.cFileName)) + 1;

            sFileName = findFileData.cFileName;
            if (sMainSaveFileName.CompareNoCase(findFileData.cFileName) != 0
                && strnicmp(findFileData.cFileName, "ICEWIND2.GAM", 10) != 0
                && strnicmp(sFileName.Right(3), "BMP", 3) != 0
                && strnicmp(findFileData.cFileName, "WORLDMAP.WMP", 12) != 0
                && strnicmp(findFileData.cFileName, "EXPMAP.WMP", 10) != 0) {
                sFileName = sResolvedTempDir + findFileData.cFileName;

                if (!input.Open(sFileName, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareDenyNone, NULL)) {
                    bResult = FALSE;
                    break;
                }

                DWORD nSrcSize = static_cast<DWORD>(input.GetLength());

                // NOTE: Deviation. The original allocates only when a file
                // is larger than the buffers, so an empty file listed first
                // (FindFirstFileA lists in NTFS order, as the original sees
                // it) would go to `compress` with no buffer. Allocate while
                // the buffers are unset as well.
                if (nSrcSize > nMaxSrcSize || pSrc == NULL) {
                    if (pSrc != NULL) {
                        delete[] pSrc;
                    }

                    if (pDest != NULL) {
                        delete[] pDest;
                    }

                    nMaxSrcSize = nSrcSize;
                    if (nMaxSrcSize < 65536) {
                        nMaxSrcSize = 65535;
                    }

                    pSrc = new BYTE[nMaxSrcSize];
                    if (pSrc == NULL) {
                        bResult = FALSE;
                        break;
                    }

                    nMaxDestSize = nMaxSrcSize + max(nMaxSrcSize / 1000, 1024) + 12;

                    pDest = new BYTE[nMaxDestSize];
                    if (pDest == NULL) {
                        bResult = FALSE;
                        break;
                    }
                }

                input.Seek(0, CFile::SeekPosition::begin);
                input.Read(pSrc, nSrcSize);
                input.Close();

                DWORD nDestSize = nMaxDestSize;
                if (CUtil::Compress(pDest, &nDestSize, pSrc, nSrcSize, 1) != 0) {
                    // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
                    // __LINE__: 2126
                    UTIL_ASSERT_MSG(FALSE, CString("Compression Failed for File ") + sFileName);

                    bResult = FALSE;
                    break;
                }

                output.Seek(0, CFile::SeekPosition::end);
                output.Write(&nFileNameLength, 4);
                output.Write(findFileData.cFileName, nFileNameLength);
                output.Write(&nSrcSize, 4);
                output.Write(&nDestSize, 4);
                output.Write(pDest, nDestSize);
            }
        }
    } while (FindNextFileA(hFindFile, &findFileData));

    if (pSrc != NULL) {
        delete[] pSrc;
    }

    if (pDest != NULL) {
        delete[] pDest;
    }

    output.Close();
    FindClose(hFindFile);

    if (!bResult) {
        CFile::Remove(sResolvedTempDir + sMainSaveFileName);
        return FALSE;
    }

    hFindFile = FindFirstFileA(sPattern, &findFileData);
    do {
        if ((findFileData.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != FILE_ATTRIBUTE_DIRECTORY) {
            sFileName = findFileData.cFileName;
            if (sMainSaveFileName.CompareNoCase(findFileData.cFileName) != 0
                && strnicmp(findFileData.cFileName, "ICEWIND2.GAM", 10) != 0
                && strnicmp(sFileName.Right(3), "BMP", 3) != 0
                && strnicmp(findFileData.cFileName, "WORLDMAP.WMP", 12) != 0
                && strncmp(findFileData.cFileName, "EXPMAP.WMP", 10) != 0) {
                sFileName = sResolvedTempDir + findFileData.cFileName;
                DeleteFileA(sFileName);
            }
        }
    } while (FindNextFileA(hFindFile, &findFileData));

    FindClose(hFindFile);

    return TRUE;
}

// 0x785190
BOOL CDimm::UncompressDirectory(const CString& sTempDir, const CString& sSaveDir)
{
    CString sResolvedTempDir;
    CString sSaveFileName;
    CString sMainSaveFileName("ICEWIND2.SAV");
    CString sFileName;
    CString sPattern;

    CFile input;
    CFile output;
    CFileStatus cFileStatus;

    BYTE* pDest = NULL;
    BYTE* pSrc = NULL;
    DWORD nMaxDestSize = 0;
    DWORD nMaxSrcSize = 0;

    sSaveFileName = sSaveDir;
    if (sSaveFileName.ReverseFind('\\') == sSaveFileName.GetLength() - 1) {
        sSaveFileName = sSaveFileName.Left(sSaveFileName.GetLength() - 1);
    }

    if (sSaveFileName.ReverseFind('\\') != -1) {
        sSaveFileName = sSaveFileName.Right(sSaveFileName.GetLength() - sSaveFileName.ReverseFind('\\') - 1);
    }

    INT nPrefixLength = 0;
    while (nPrefixLength < sSaveFileName.GetLength()
        && sSaveFileName[nPrefixLength] >= '0'
        && sSaveFileName[nPrefixLength] <= '9') {
        nPrefixLength++;
    }

    if (nPrefixLength != 0 && sSaveFileName.Find('-') == nPrefixLength) {
        sSaveFileName = sSaveFileName.Right(sSaveFileName.GetLength() - nPrefixLength - 1);
    }

    sSaveFileName += ".SAV";

    if (!g_pChitin->lAliases.ResolveFileName(sTempDir, sResolvedTempDir)) {
        sResolvedTempDir = sTempDir;
    }

    sPattern = sResolvedTempDir + "*.*";

    WIN32_FIND_DATAA findFileData;
    HANDLE hFindFile = FindFirstFileA(sPattern, &findFileData);
    if (hFindFile == INVALID_HANDLE_VALUE) {
        return FALSE;
    }

    do {
        if ((findFileData.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != FILE_ATTRIBUTE_DIRECTORY) {
            sFileName = findFileData.cFileName;
            if (sFileName.CompareNoCase(sSaveFileName) != 0
                && sFileName.CompareNoCase(sMainSaveFileName) != 0
                && strnicmp(findFileData.cFileName, "ICEWIND2.GAM", 10) != 0
                && strnicmp(sFileName.Right(3), "BMP", 3) != 0
                && strnicmp(findFileData.cFileName, "WORLDMAP.WMP", 12) != 0
                && strncmp(findFileData.cFileName, "EXPMAP.WMP", 10) != 0) {
                sFileName = sResolvedTempDir + findFileData.cFileName;
                DeleteFileA(sFileName);
            }
        }
    } while (FindNextFileA(hFindFile, &findFileData));

    FindClose(hFindFile);

    BOOL bNotExists = FALSE;
    if (!input.Open(sResolvedTempDir + sSaveFileName, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareExclusive, NULL)) {
        if (!input.Open(sResolvedTempDir + sMainSaveFileName, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareExclusive, NULL)) {
            bNotExists = TRUE;
        }
    }

    if (bNotExists) {
        if (sSaveFileName == "default.SAV") {
            return TRUE;
        } else {
            return FALSE;
        }
    }

    input.Seek(0, CFile::SeekPosition::begin);

    char szHeader[8];
    input.Read(szHeader, sizeof(szHeader));
    if (strnicmp(szHeader, "SAV V1.0", 8) != 0) {
        return FALSE;
    }

    BOOL bResult = TRUE;

    while (input.GetPosition() < input.GetLength()) {
        // DEVIATION: the exe trusts the lengths in the file. Ours stops, as it
        // does for bad data, when one is more than what is left of the file.
        DWORD nFileNameLength = 0;
        input.Read(&nFileNameLength, 4);
        if (nFileNameLength > input.GetLength() - input.GetPosition()) {
            bResult = FALSE;
            break;
        }
        input.Read(sFileName.GetBuffer(nFileNameLength), nFileNameLength);
        sFileName.ReleaseBuffer();

        if (output.Open(sResolvedTempDir + sFileName, CFile::OpenFlags::modeWrite | CFile::OpenFlags::typeBinary | CFile::OpenFlags::shareExclusive | CFile::OpenFlags::modeCreate, NULL)) {
            DWORD nDestSize = 0;
            input.Read(&nDestSize, 4);

            DWORD nSrcSize = 0;
            input.Read(&nSrcSize, 4);

            if (nSrcSize > input.GetLength() - input.GetPosition()) {
                bResult = FALSE;

                output.Close();
                break;
            }

            // DEVIATION: the exe looks at the unpacked size only (0x7857F5): it
            // reads an empty first member to NULL, and a packed form larger
            // than the buffer past its end.
            if (pDest == NULL || nDestSize > nMaxDestSize || nSrcSize > nMaxSrcSize) {
                if (pDest != NULL) {
                    delete[] pDest;
                }

                if (pSrc != NULL) {
                    delete[] pSrc;
                }

                nMaxDestSize = max(max(nDestSize, nMaxDestSize), 65535);
                nMaxSrcSize = max(nMaxDestSize, nSrcSize);

                pDest = new BYTE[nMaxDestSize];
                if (pDest == NULL) {
                    bResult = FALSE;

                    output.Close();
                    break;
                }

                pSrc = new BYTE[nMaxSrcSize];
                if (pSrc == NULL) {
                    bResult = FALSE;

                    output.Close();
                    break;
                }
            }

            input.Read(pSrc, nSrcSize);

            int err = CUtil::Uncompress(pDest, &nDestSize, pSrc, nSrcSize);
            if (err != 0) {
                if (err != -5) {
                    CString sErr;
                    sErr.Format("z_uncompress returned %d", err);
                    sErr.Format("Uncompress in load game failed.  Error code %d.\n", err);
                    sErr += "Please report this error and look at icewind2.log file, too!";

                    bResult = FALSE;

                    output.Close();
                    break;
                }

                if (pDest != NULL) {
                    delete[] pDest;
                }

                nMaxDestSize *= 2;

                pDest = new BYTE[nMaxDestSize];
                if (pDest == NULL) {
                    bResult = FALSE;

                    output.Close();
                    break;
                }

                err = CUtil::Uncompress(pDest, &nDestSize, pSrc, nSrcSize);
                if (err != 0) {
                    CString sErr;
                    sErr.Format("z_uncompress returned %d", err);
                    sErr.Format("After expansion, uncompress in load game failed.  Error code %d.\n", err);
                    sErr += "Please report this error and look at icewind2.log file, too!";

                    bResult = FALSE;

                    output.Close();
                    break;
                }

                if (pSrc != NULL) {
                    delete[] pSrc;
                }

                nMaxSrcSize = max(nMaxDestSize, nSrcSize);
                pSrc = new BYTE[nMaxSrcSize];
                if (pSrc == NULL) {
                    bResult = FALSE;

                    output.Close();
                    break;
                }
            }

            output.Seek(0, CFile::SeekPosition::begin);
            output.Write(pDest, nDestSize);
            output.Close();
        } else {
            bResult = FALSE;
            break;
        }
    }

    if (pDest != NULL) {
        delete[] pDest;
    }

    if (pSrc != NULL) {
        delete[] pSrc;
    }

    input.Close();

    if (CFile::GetStatus(sResolvedTempDir + sSaveFileName, cFileStatus)) {
        CFile::Remove(sResolvedTempDir + sSaveFileName);
    }

    if (CFile::GetStatus(sResolvedTempDir + sMainSaveFileName, cFileStatus)) {
        CFile::Remove(sResolvedTempDir + sMainSaveFileName);
    }

    return bResult;
}

// 0x785C10
int CDimm::Dump(CRes* pRes, int a2, int a3)
{
    // DEVIATION: the exe takes the lists' lock only. InternalDemand hands out
    // m_pData under the key table lock, and Update looks at a resource it is
    // about to load under it.
    EnterCriticalSection(&(g_pChitin->field_314));

    if (pRes->field_40 > 0 && pRes->m_pCurrentList == NULL) {
        pRes->field_40 = 0;
    }

    EnterCriticalSection(&(g_pChitin->field_2FC));

    if (field_274 == pRes) {
        EnterCriticalSection(&(g_pChitin->field_32C));
        field_274 = NULL;
        LeaveCriticalSection(&(g_pChitin->field_32C));
    }

    if (field_270 == pRes) {
        EnterCriticalSection(&(g_pChitin->field_32C));
        field_270 = 0;
        LeaveCriticalSection(&(g_pChitin->field_32C));
    }

    if ((pRes->dwFlags & CRes::RES_FLAG_0x10) != 0) {
        field_D2 = 0;
        field_CE = NULL;
    }

    if ((pRes->dwFlags & (CRes::RES_FLAG_0x10 | CRes::RES_FLAG_0x04)) != 0) {
        if ((pRes->dwFlags & CRes::RES_FLAG_0x08) != 0) {
            pRes->dwFlags &= ~0x5C;

            if (pRes->m_pCurrentList != NULL) {
                pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                pRes->m_pCurrentList = NULL;
                pRes->m_pCurrentListPos = NULL;
            }

            // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
            // __LINE__: 7095
            UTIL_ASSERT_MSG(pRes != NULL, "Attempting to free invalid resource.");

            if (pRes->m_pData != NULL) {
                // NOTE: The original frees the data with operator delete,
                // which in its CRT is `free`; the data comes from `malloc`
                // (ServiceFromFile and Alloc), so ours uses `free`.
                free(pRes->m_pData);
                pRes->m_pData = NULL;
            }

            field_DA -= pRes->nSize;

            pRes->m_pData = NULL;
            if (pRes->OnResourceFreed()) {
                // NOTE: Not sure why it uses bare `free`, but it's definitely
                // not `delete`.
                free(pRes);
            }
        } else {
            if ((pRes->dwFlags & CRes::RES_FLAG_0x10) != 0) {
                field_D2 = 0;
                field_CE = NULL;
            }

            if (pRes->m_pCurrentListPos != NULL) {
                if (pRes->m_pCurrentList != NULL) {
                    pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                    pRes->m_pCurrentList = NULL;
                    pRes->m_pCurrentListPos = NULL;
                }
            }

            pRes->dwFlags &= ~(CRes::RES_FLAG_0x10 | CRes::RES_FLAG_0x04);

            // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
            // __LINE__: 7095
            UTIL_ASSERT_MSG(pRes != NULL, "Attempting to free invalid resource.");

            if (pRes->m_pData != NULL) {
                // NOTE: The original frees the data with operator delete,
                // which in its CRT is `free`; the data comes from `malloc`
                // (ServiceFromFile and Alloc), so ours uses `free`.
                free(pRes->m_pData);
                pRes->m_pData = NULL;
            }

            field_DA -= pRes->nSize;
            pRes->m_pData = NULL;

            if (a2 != 0 || pRes->field_44 <= 0) {
                if ((pRes->m_nID >> 20) < m_nResFiles && (pRes->m_nID & 0xFFF00000) < 0xFC000000) {
                    for (int v1 = 0; v1 < pRes->field_44; v1++) {
                        CResFile* pResFile = m_ppResFiles[pRes->m_nID >> 20];
                        EnterCriticalSection(&(g_pChitin->field_35C));

                        if (pResFile->m_nRefCount <= 1) {
                            pResFile->CloseFile();
                            pResFile->m_nRefCount = 0;
                        } else {
                            pResFile->m_nRefCount -= 1;
                        }

                        LeaveCriticalSection(&(g_pChitin->field_35C));
                    }
                }

                pRes->field_44 = 0;
                pRes->m_pCurrentListPos = NULL;
            } else {
                if (a3 == 1) {
                    pRes->dwFlags &= ~0x3;
                    pRes->m_pCurrentList = &m_lRequestedLow;
                    pRes->m_pCurrentListPos = m_lRequestedLow.AddTail(pRes);
                } else {
                    switch (pRes->dwFlags & 3) {
                    case PRIORITY_MEDIUM:
                        pRes->m_pCurrentList = &m_lRequestedMedium;
                        pRes->m_pCurrentListPos = m_lRequestedMedium.AddTail(pRes);
                        break;
                    case PRIORITY_HIGH:
                        pRes->m_pCurrentList = &m_lRequestedHigh;
                        pRes->m_pCurrentListPos = m_lRequestedHigh.AddTail(pRes);
                        break;
                    default:
                        pRes->m_pCurrentList = &m_lRequestedLow;
                        pRes->m_pCurrentListPos = m_lRequestedLow.AddTail(pRes);
                        break;
                    }
                }
            }
        }
    } else {
        if (a2 != 0 && pRes->field_44 > 0 && pRes->m_pCurrentListPos != NULL) {
            if (pRes->m_pCurrentList != NULL) {
                pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                pRes->m_pCurrentList = NULL;
                pRes->m_pCurrentListPos = NULL;
            }

            if ((pRes->m_nID >> 20) < m_nResFiles && (pRes->m_nID & 0xFFF00000) < 0xFC000000) {
                for (int v1 = 0; v1 < pRes->field_44; v1++) {
                    CResFile* pResFile = m_ppResFiles[pRes->m_nID >> 20];
                    EnterCriticalSection(&(g_pChitin->field_35C));

                    if (pResFile->m_nRefCount <= 1) {
                        pResFile->CloseFile();
                        pResFile->m_nRefCount = 0;
                    } else {
                        pResFile->m_nRefCount -= 1;
                    }

                    LeaveCriticalSection(&(g_pChitin->field_35C));
                }
            }

            pRes->m_pCurrentListPos = NULL;
            pRes->field_44 = 0;
        }
    }

    LeaveCriticalSection(&(g_pChitin->field_2FC));
    LeaveCriticalSection(&(g_pChitin->field_314));

    return 0;
}

// 0x785FB0
int CDimm::DumpAll()
{
    POSITION pos;

    pos = m_lFreed.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lFreed.GetNext(pos));
        if (pRes != NULL) {
            AfxIsValidAddress(pRes, sizeof(CRes), TRUE);
        }
    }
    m_lFreed.RemoveAll();

    pos = m_lServicedHigh.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedHigh.GetNext(pos));
        if (pRes != NULL) {
            AfxIsValidAddress(pRes, sizeof(CRes), TRUE);
        }
    }
    m_lServicedHigh.RemoveAll();

    pos = m_lServicedMedium.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedMedium.GetNext(pos));
        if (pRes != NULL) {
            AfxIsValidAddress(pRes, sizeof(CRes), TRUE);
        }
    }
    m_lServicedMedium.RemoveAll();

    pos = m_lServicedLow.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedLow.GetNext(pos));
        if (pRes != NULL) {
            AfxIsValidAddress(pRes, sizeof(CRes), TRUE);
        }
    }
    m_lServicedLow.RemoveAll();

    m_lRequestedHigh.RemoveAll();
    m_lRequestedMedium.RemoveAll();
    m_lRequestedLow.RemoveAll();

    return 0;
}

// 0x786080
int CDimm::FindDirectoryInDirectoryList(const CString& sDirName)
{
    CString v1;
    CString v2;
    if (!g_pChitin->lAliases.ResolveFileName(sDirName, v1)) {
        v1 = sDirName;
    }

    int v3 = 0;
    POSITION pos = m_lDirectories.GetHeadPosition();
    while (pos != NULL) {
        v2 = m_lDirectories.GetAt(pos);
        if (v1.Compare(v2) == 0) {
            return v3;
        }

        v3++;

        m_lDirectories.GetNext(pos);
    }

    return DIMM_NOT_IN_DIRECTORY_LIST;
}

// 0x786180
BOOL CDimm::FindFileInDirectoryList(const CString& sFileName, CString& sDirName)
{
    CFileFind fileFind;
    CString v1;

    POSITION pos = m_lDirectories.GetHeadPosition();
    while (pos != NULL) {
        v1 = m_lDirectories.GetAt(pos);
        if (fileFind.FindFile(v1 + sFileName)) {
            sDirName = v1;
            return TRUE;
        }

        m_lDirectories.GetNext(pos);
    }

    return FALSE;
}

// 0x786290
BOOL CDimm::GetElementInDirectoryList(int nIndex, CString& sDirName)
{
    CString v1;
    CString v2;

    POSITION pos = m_lDirectories.GetHeadPosition();
    while (pos != NULL && nIndex > 0) {
        nIndex--;
        m_lDirectories.GetNext(pos);
    }

    if (pos != NULL) {
        v1 = m_lDirectories.GetAt(pos);
        if (!g_pChitin->lAliases.ResolveFileName(v1, v2)) {
            v2 = v1;
        }

        sDirName = v2;

        return TRUE;
    }

    return FALSE;
}

// 0x786390
int CDimm::GetMemoryAmount()
{
    if (g_pChitin->dwPlatformId == VER_PLATFORM_WIN32_NT) {
        if (dwTotalPhysicalMemory < 23 * 1024 * 1024) {
            return 2;
        }

        if (dwTotalPhysicalMemory < 31 * 1024 * 1024) {
            return 1;
        }
    } else {
        if (dwTotalPhysicalMemory < 15 * 1024 * 1024) {
            return 2;
        }

        if (dwTotalPhysicalMemory < 23 * 1024 * 1024) {
            return 1;
        }
    }

    return 0;
}

// #binary-identical
// 0x7863E0
UINT CDimm::GetResFileID(const CString& sName)
{
    CString sFileName = sName + ".BIF";
    sFileName.MakeUpper();

    CString v1;
    for (unsigned int k = 0; k < m_cKeyTable.m_nResFiles; k++) {
        v1 = reinterpret_cast<char*>(m_cKeyTable.m_pResFileNameEntries) + m_cKeyTable.m_pResFileNameEntries[k].nFileNameOffset;
        v1.MakeUpper();
        if (v1.FindOneOf(sFileName) != -1) {
            return k << 20;
        }
    }

    return -1;
}

// 0x7864F0
CResFile* CDimm::GetResFilePtr(UINT a2)
{
    UINT nIndex = a2 >> 20;
    if (m_cKeyTable.m_bInitialized) {
        if (nIndex < m_cKeyTable.m_nResFiles) {
            return m_ppResFiles[nIndex];
        }
    }

    return NULL;
}

// Compare only the suffix appended to the cache directory. Do not
// resolve a drive, change a KEY entry or let ".." leave the cache.
static std::string BiffCachePath(const char* path)
{
    if (strchr(path, ':') != NULL) {
        return {};
    }
    std::string result;
    while (*path != '\0') {
        path += strspn(path, "/\\");
        size_t length = strcspn(path, "/\\");
        if (length == 2 && path[0] == '.' && path[1] == '.') {
            if (result.empty()) {
                return {};
            }
            result.erase(result.rfind('/'));
        } else if (length != 0 && !(length == 1 && path[0] == '.')) {
            result += '/';
            for (size_t i = 0; i < length; i++) {
                result += compat::CodePageLower(path[i]);
            }
        }
        path += length;
    }
    return result;
}

// Mac WeiDU's relative data:name.bif, never a drive or a nested path.
static bool TranslateMacBiff(const CDimmKeyTable& table, UINT index, CString& name)
{
    const char* text = name;
    int length = name.GetLength();
    const auto* files = table.m_pResFileNameEntries;
    if (length <= 9 || text[4] != ':' || _strnicmp(text, "data", 4) != 0
        || length + 1 != files[index].nFileNameSize
        || _stricmp(text + length - 4, ".bif") != 0 || strpbrk(text + 5, ":/\\*?\"<>|")) {
        return false;
    }

    // Never claim another KEY entry's cache file. Byte folding cannot
    // detect Unicode aliases on a normalizing filesystem, even for some
    // ASCII targets. Only retry when all archive names are ASCII.
    CString translated = name;
    translated.SetAt(4, '\\');
    const auto target = BiffCachePath(translated);
    for (UINT i = 0; i < table.m_nResFiles; i++) {
        const char* other = reinterpret_cast<const char*>(files) + files[i].nFileNameOffset;
        for (const char* p = other; *p != '\0'; p++) {
            if (static_cast<unsigned char>(*p) >= 0x80) {
                return false;
            }
        }
        if (i != index && (_stricmp(other, text) == 0 || BiffCachePath(other) == target)) {
            return false;
        }
    }
    name = translated;
    return true;
}

// DEVIATION: cache a translated BIFF under data\ rather than opening an
// NTFS stream. A literal POSIX archive keeps its own, separate cache name.
CString CDimm::GetCacheFileName(UINT index, const CString* source)
{
    const auto* files = m_cKeyTable.m_pResFileNameEntries;
    CString name = reinterpret_cast<const char*>(files) + files[index].nFileNameOffset;
    CString translated = name;
    if (!TranslateMacBiff(m_cKeyTable, index, translated)) {
        return name;
    }

    if (source != NULL) {
        // GetResFileName prepends the drive and may change .bif to .cbf.
        int separator = source->GetLength() - name.GetLength() + 4;
        return separator >= 0 && source->GetAt(separator) == '\\' ? translated : name;
    }

    // During cache discovery, access and eviction the source may be gone.
    // Use the same literal-first rule as GetResFileName.
    CString path = cResCache.m_sDirName + name;
    CString resolved;
    if (!g_pChitin->lAliases.ResolveFileName(path, resolved)) {
        resolved = path;
    }
    CFileFind find;
    return find.FindFile(resolved) ? name : translated;
}

// 0x786520
BOOL CDimm::GetResFileName(UINT nIndex, CString& sResFileName, WORD& nDrive, BOOLEAN a5)
{
    CFileFind fileFind;
    CString sDrive("");
    CString sFileName;
    CString sResolvedFileName;

    nDrive = 0;

    if (!m_cKeyTable.m_bInitialized || nIndex >= m_cKeyTable.m_nResFiles) {
        nDrive = 0;
        return FALSE;
    }

    sFileName = reinterpret_cast<char*>(m_cKeyTable.m_pResFileNameEntries) + m_cKeyTable.m_pResFileNameEntries[nIndex].nFileNameOffset;

    WORD drives = m_cKeyTable.m_pResFileNameEntries[nIndex].bDrives;
search:
    if ((drives & 1) != 0) {
        CString sTemp;

        sDrive = "hd0:";
        sTemp = sDrive + "\\" + sFileName;
        if (!g_pChitin->lAliases.ResolveFileName(sTemp, sResolvedFileName)) {
            sResolvedFileName = sTemp;
        }

        if (fileFind.FindFile(sResolvedFileName)) {
            nDrive = 1;
        } else {
            fileFind.Close();
            sDrive = "";
        }
    }

    if (sDrive.Compare("") == 0) {
        if ((drives & 0x200) != 0) {
            if (FindFileInDirectoryList(sFileName, sDrive) == TRUE) {
                nDrive = 0x200;
            }
        }
    }

    if (sDrive.Compare("") == 0) {
        BOOLEAN bFound = FALSE;

        CDScan(drives);

        WORD nDriveCandidate;
        WORD v4 = drives & field_EA;
        if ((v4 & 2) != 0) {
            sDrive = "cd0:";
            nDriveCandidate = 2;
        } else if ((v4 & 4) != 0) {
            sDrive = "cd1:";
            nDriveCandidate = 4;
        } else if ((v4 & 8) != 0) {
            sDrive = "cd2:";
            nDriveCandidate = 8;
        } else if ((v4 & 16) != 0) {
            sDrive = "cd3:";
            nDriveCandidate = 16;
        } else {
            nDriveCandidate = 0;
        }

        if (nDriveCandidate != 0) {
            CString sTemp = sDrive + "\\" + sFileName;
            if (!g_pChitin->lAliases.ResolveFileName(sTemp, sResolvedFileName)) {
                sResolvedFileName = sTemp;
            }

            if (fileFind.FindFile(sResolvedFileName)) {
                bFound = TRUE;
                nDrive = nDriveCandidate;
            } else {
                CString sCopy(sResolvedFileName);

                int pos = sCopy.ReverseFind('.');
                sCopy.SetAt(++pos, 'c');
                sCopy.SetAt(++pos, 'b');
                sCopy.SetAt(++pos, 'f');

                if (fileFind.FindFile(sCopy)) {
                    pos = sFileName.ReverseFind('.');
                    sFileName.SetAt(++pos, 'c');
                    sFileName.SetAt(++pos, 'b');
                    sFileName.SetAt(++pos, 'f');

                    bFound = TRUE;
                    nDrive = nDriveCandidate;
                } else {
                    fileFind.Close();
                    sDrive = "";
                }
            }
        }

        if (!bFound) {
            // DEVIATION: Mac WeiDU writes data:name.bif. A colon may also
            // be literal, so retry only after the entire original search.
            // Change the local copy only. It cannot match a second time.
            if (TranslateMacBiff(m_cKeyTable, nIndex, sFileName)) {
                goto search;
            }
            switch (CDSwitch(drives, sFileName, a5)) {
            case 0:
                exit(EXIT_SUCCESS);
            case 2:
                sDrive = "cd0:";
                break;
            case 4:
                sDrive = "cd1:";
                break;
            case 8:
                sDrive = "cd2:";
                break;
            case 16:
                sDrive = "cd3:";
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
                // __LINE__: 3478
                UTIL_ASSERT(FALSE);
            }
        }
    }

    if (sFileName.GetAt(0) == '\\' || sDrive.Right(1).Compare("\\") == 0) {
        sResFileName.Format("%s%s", sDrive, sFileName);
    } else {
        sResFileName.Format("%s\\%s", sDrive, sFileName);
    }

    return TRUE;
}

// FIXME: `resRef` should be reference.
//
// 0x786A80
INT CDimm::GetResNumber(RESID nResID, CResRef resRef, USHORT nResType)
{
    CString sFilePath;
    CString sBaseName;
    CString sExtension;
    CFile file;

    INT nCount = 0;

    if ((nResID & 0xFFF00000) < 0xFC000000) {
        if ((nResID >> 20) < m_nResFiles) {
            CResFile* pResFile = m_ppResFiles[nResID >> 20];

            CResCache* pResCache = &(g_pChitin->cDimm.cResCache);
            EnterCriticalSection(&(g_pChitin->field_35C));
            while (pResCache->field_110 == 1) {
                LeaveCriticalSection(&(g_pChitin->field_35C));

                while (pResCache->field_110 == 1) {
                    SleepEx(50, FALSE);
                }

                EnterCriticalSection(&(g_pChitin->field_35C));
            }

            if (pResFile->m_nRefCount <= 0) {
                pResFile->m_nRefCount = 0;
                pResFile->OpenFile();
            }

            pResFile->m_nRefCount += 1;

            LeaveCriticalSection(&(g_pChitin->field_35C));

            if (pResFile->m_bOpen) {
                if ((nResID & 0xFC000) != 0) {
                    UINT nIndex = (nResID >> 14) & 0x3F;
                    if (nIndex - 1 < pResFile->m_pHeader->nFixedRes) {
                        nCount = pResFile->m_pFixedEntries[nIndex - 1].nNumber;
                    } else {
                        nCount = 0;
                    }
                } else {
                    nCount = 1;
                }
            }

            EnterCriticalSection(&(g_pChitin->field_35C));

            if (pResFile->m_nRefCount <= 1) {
                pResFile->CloseFile();
                pResFile->m_nRefCount = 0;
            } else {
                pResFile->m_nRefCount -= 1;
            }

            LeaveCriticalSection(&(g_pChitin->field_35C));
        }
    } else {
        if (resRef != "") {
            resRef.CopyToString(sBaseName);
            g_pChitin->TranslateType(nResType, sExtension);
            GetElementInDirectoryList(~nResID >> 20, sFilePath);

            sFilePath += sBaseName + "." + sExtension;

            if (file.Open(sFilePath, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary, NULL)) {
                // NOTE: I'm not sure what type of header we're reading here. It
                // is assumed to have an integer right after the file signature.
                unsigned char header[20];
                file.Read(header, sizeof(header));
                file.Close();

                nCount = *reinterpret_cast<int*>(header + 8);
            }
        }
    }

    return nCount;
}

// 0x786DF0
CRes* CDimm::GetResObject(const CResRef& cResRef, USHORT nResType, BOOL bWarningIfMissing)
{
    // DEVIATION: the exe takes no lock here nor in ReleaseResObject. Both
    // threads get and release the same resource: one thread's last release
    // deleted it while the other had just been given it. This is the lock
    // the key table is rescanned under.
    EnterCriticalSection(&(g_pChitin->field_314));

    CDimmKeyTableEntry* pKey = m_cKeyTable.FindKey(cResRef, nResType, bWarningIfMissing);
    if (pKey == NULL) {
        LeaveCriticalSection(&(g_pChitin->field_314));
        return NULL;
    }

    CRes* pRes = pKey->pRes;
    if (pRes != NULL) {
        pKey->field_10++;
        LeaveCriticalSection(&(g_pChitin->field_314));
        return pRes;
    }

    pRes = g_pChitin->AllocResObject(nResType);
    pKey->pRes = pRes;
    if (pRes == NULL) {
        LeaveCriticalSection(&(g_pChitin->field_314));
        return NULL;
    }

    pRes->SetID(pKey->nID);
    pRes->m_pDimmKeyTableEntry = pKey;
    pKey->field_10++;
    LeaveCriticalSection(&(g_pChitin->field_314));
    return pRes;
}

// 0x786E50
RESID CDimm::GetResID(CResRef cResRef, USHORT nResType)
{
    // DEVIATION: see GetResObject; no lock in the exe. A rescan gives the
    // entry another id for a moment.
    EnterCriticalSection(&(g_pChitin->field_314));
    CDimmKeyTableEntry* pKey = m_cKeyTable.FindKey(cResRef, nResType, TRUE);
    RESID nID = pKey != NULL ? pKey->nID : -1;
    LeaveCriticalSection(&(g_pChitin->field_314));

    return nID;
}

// #guess
// 0x786E90
BOOL CDimm::LocalGetFileStatus(const CString& sFileName, CFileStatus& rStatus)
{
    BOOL rc = FALSE;

    // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
    // __LINE__: 3820
    UTIL_ASSERT(sFileName.GetLength() > 0);

    CFile file;
    if (file.Open(sFileName, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary, NULL)) {
        rc = file.GetStatus(rStatus);
    }

    return rc;
}

// 0x786F30
DWORD CDimm::LocalGetResourceSize(CRes* pRes)
{
    CString sFilePath;
    CString sBaseName;
    CString sExtension;
    CFile file;

    if (pRes == NULL) {
        return 0;
    }

    DWORD size = pRes->GetFixedResourceSize();
    if (size != -1) {
        return size;
    }

    if (pRes->m_pDimmKeyTableEntry == NULL) {
        return 0;
    }

    pRes->GetResRef().CopyToString(sBaseName);
    g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sExtension);
    GetElementInDirectoryList(~pRes->GetID() >> 20, sFilePath);

    sFilePath += sBaseName + "." + sExtension;
    if (file.Open(sFilePath, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary, NULL)) {
        size = static_cast<DWORD>(file.GetLength());
        file.Close();
    } else {
        size = 0;
    }

    return size;
}

// 0x787180
int CDimm::LocalReadResource(CRes* pRes, DWORD nNumberOfBytesToRead, DWORD nOffset)
{
    INT nBytesRead = 0;

    // NOTE: Unused.
    CString sDirName;

    CString sExt;
    CString sFileName;
    CFile file;
    CResRef resRef;

    if (pRes != NULL && pRes->m_pData != NULL) {
        resRef = pRes->GetResRef();
        if (resRef != "") {
            BYTE szRes[RESREF_SIZE + 1];
            resRef.GetResRef(szRes);
            szRes[RESREF_SIZE] = '\0';

            g_pChitin->TranslateType(pRes->GetType(), sExt);

            RESID nResID = pRes->GetID();
            GetElementInDirectoryList(~nResID >> 20, sFileName);

            sFileName = sFileName + szRes + "." + sExt;

            int nFixedOffset = pRes->GetFixedResourceDataOffset();
            int nFixedSize = pRes->GetFixedResourceSize();
            if (nFixedSize >= 0) {
                nFixedOffset += nFixedSize * (pRes->GetID() & 0x3FFF);
            }

            if (file.Open(sFileName, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary)) {
                file.Seek(nOffset + nFixedOffset, CFile::SeekPosition::begin);
                nBytesRead = file.Read(reinterpret_cast<BYTE*>(pRes->m_pData) + nOffset, nNumberOfBytesToRead);
                file.Close();
            }
        }
    }

    return nBytesRead;
}

// 0x787400
void CDimm::DebugDumpResourceLists(int nUnused)
{
    (void)nUnused;

    // The defunct Ctrl+O debug dump (CScreenWorld::OnKeyDown's cheat block,
    // call at 0x68B24D): for every entry in all seven lists, re-derive the
    // resource's base name (the key-table resref) and its type extension,
    // into locals that are never read. NOTE: The original also sums each
    // entry's CRes::nSize (+0x14, accumulated before the key-table null
    // check) into three group totals -- freed in ebp, serviced in
    // [esp+0x18], requested in [esp+0x20] -- and never reads those either;
    // the port keeps the walks and the string re-derivation, drops the
    // dead totals. The strings are one pair shared by all seven walks, as
    // in the exe ([esp+0x10]/[esp+0x14]). Walk order is the exe's
    // (0x78743D-0x78770B): freed, serviced high/medium/low, requested
    // high/medium/low.
    CString sRes;
    CString sText;

    POSITION pos = m_lFreed.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lFreed.GetNext(pos));
        if (pRes != NULL && pRes->m_pDimmKeyTableEntry != NULL) {
            pRes->m_pDimmKeyTableEntry->resRef.CopyToString(sText);
            g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sRes);
        }
    }

    pos = m_lServicedHigh.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedHigh.GetNext(pos));
        if (pRes != NULL && pRes->m_pDimmKeyTableEntry != NULL) {
            pRes->m_pDimmKeyTableEntry->resRef.CopyToString(sText);
            g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sRes);
        }
    }

    pos = m_lServicedMedium.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedMedium.GetNext(pos));
        if (pRes != NULL && pRes->m_pDimmKeyTableEntry != NULL) {
            pRes->m_pDimmKeyTableEntry->resRef.CopyToString(sText);
            g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sRes);
        }
    }

    pos = m_lServicedLow.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedLow.GetNext(pos));
        if (pRes != NULL && pRes->m_pDimmKeyTableEntry != NULL) {
            pRes->m_pDimmKeyTableEntry->resRef.CopyToString(sText);
            g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sRes);
        }
    }

    pos = m_lRequestedHigh.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lRequestedHigh.GetNext(pos));
        if (pRes != NULL && pRes->m_pDimmKeyTableEntry != NULL) {
            pRes->m_pDimmKeyTableEntry->resRef.CopyToString(sText);
            g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sRes);
        }
    }

    pos = m_lRequestedMedium.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lRequestedMedium.GetNext(pos));
        if (pRes != NULL && pRes->m_pDimmKeyTableEntry != NULL) {
            pRes->m_pDimmKeyTableEntry->resRef.CopyToString(sText);
            g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sRes);
        }
    }

    pos = m_lRequestedLow.GetHeadPosition();
    while (pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lRequestedLow.GetNext(pos));
        if (pRes != NULL && pRes->m_pDimmKeyTableEntry != NULL) {
            pRes->m_pDimmKeyTableEntry->resRef.CopyToString(sText);
            g_pChitin->TranslateType(pRes->m_pDimmKeyTableEntry->nResType, sRes);
        }
    }
}

// #binary-identical
// 0x787740
BOOL CDimm::MemoryAlmostFull()
{
    return field_DA + 1200000 > field_D6;
}

// #binary-identical
// 0x787760
void CDimm::MoveRequests(int nOldPriority, int nNewPriority, int nCount)
{
    POSITION pos;
    int nRemaining = nCount;

    // DEVIATION: the exe walks the lists without their lock, while the
    // resource server takes serviced requests off them.
    EnterCriticalSection(&(g_pChitin->field_2FC));

    switch (nOldPriority) {
    case PRIORITY_HIGH:
        pos = m_lRequestedHigh.GetHeadPosition();
        while (pos != NULL && nRemaining > 0) {
            CRes* pRes = static_cast<CRes*>(m_lRequestedHigh.GetNext(pos));
            nRemaining--;
            if (pRes != NULL) {
                SetNewPriority(pRes, nNewPriority);
            }
        }
        break;
    case PRIORITY_MEDIUM:
        pos = m_lRequestedMedium.GetHeadPosition();
        while (pos != NULL && nRemaining > 0) {
            CRes* pRes = static_cast<CRes*>(m_lRequestedMedium.GetNext(pos));
            nRemaining--;
            if (pRes != NULL) {
                SetNewPriority(pRes, nNewPriority);
            }
        }
        break;
    case PRIORITY_LOW:
        pos = m_lRequestedLow.GetHeadPosition();
        while (pos != NULL && nRemaining > 0) {
            CRes* pRes = static_cast<CRes*>(m_lRequestedLow.GetNext(pos));
            nRemaining--;
            if (pRes != NULL) {
                SetNewPriority(pRes, nNewPriority);
            }
        }
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
        // __LINE__: 4365
        UTIL_ASSERT(FALSE);
    }

    LeaveCriticalSection(&(g_pChitin->field_2FC));
}

// 0x787830
void CDimm::PartialServiceRequest(CRes* pRes, DWORD nBytesToRead)
{
    RESID nFileID = pRes->GetID();
    CResFileInUse inUse((nFileID >> 20) < m_nResFiles && (nFileID & 0xFFF00000) < 0xFC000000
            ? m_ppResFiles[nFileID >> 20]
            : NULL);
    if (inUse.IsGone()) {
        // The rest can no longer be read and nobody waits for it. The exe
        // keeps it as the read under way, which stops all other loading
        // until something demands it.
        Dump(pRes, 0, 0);
        return;
    }

    EnterCriticalSection(&(g_pChitin->field_32C));

    if (field_274 != NULL) {
        RESID nResID = pRes->GetID();
        if ((nResID >> 20) < m_nResFiles || (nResID & 0xFFF00000) >= 0xFC000000) {
            DWORD nResSize = (nResID & 0xFFF00000) < 0xFC000000
                ? m_ppResFiles[nResID >> 20]->GetFileSize(pRes->GetID())
                : LocalGetResourceSize(pRes);
            DWORD nRemaining = nResSize - field_D2;
            if (nResSize != field_D2) {
                if (nBytesToRead < nRemaining) {
                    UINT nBytesRead = (nResID & 0xFFF00000) < 0xFC000000
                        ? m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, nBytesToRead, field_D2)
                        : LocalReadResource(pRes, nBytesToRead, field_D2);
                    if (field_CE == pRes || field_CE == NULL) {
                        field_CE = pRes;
                        field_D2 += nBytesRead;
                    }
                } else {
                    UINT nBytesRead = (nResID & 0xFFF00000) < 0xFC000000
                        ? m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, nRemaining, field_D2)
                        : LocalReadResource(pRes, nRemaining, field_D2);
                    if (nBytesRead < nRemaining) {
                        if (field_CE == pRes || field_CE == NULL) {
                            field_CE = pRes;
                            field_D2 += nBytesRead;
                        }
                    } else {
                        if (field_CE == pRes || field_CE == NULL) {
                            field_CE = NULL;
                            field_D2 = nRemaining;

                            pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x10;
                            pRes->dwFlags |= CRes::Flags::RES_FLAG_0x04;
                        }
                    }
                }
            }
        }
    }

    LeaveCriticalSection(&(g_pChitin->field_32C));
}

// 0x7879C0
void CDimm::ReduceFreedList(UINT a2)
{
    if (a2 != 0) {
        // DEVIATION: the exe takes the lists' lock only. A demand counts itself
        // first and then takes the key table lock to look at the data: with
        // that lock held here it is either counted, so we leave the data
        // alone, or it finds the data gone and loads it again.
        EnterCriticalSection(&(g_pChitin->field_314));
        EnterCriticalSection(&(g_pChitin->field_2FC));

        POSITION pos = m_lFreed.GetHeadPosition();
        while (field_DA + a2 > field_D6 && pos != NULL) {
            CRes* pRes = static_cast<CRes*>(m_lFreed.GetNext(pos));
            if (pRes != NULL) {
                if (pRes->field_40 == 0) {
                    if (pRes->OnResourceFreed()) {
                        Dump(pRes, 1, 0);
                        delete pRes;
                    } else {
                        Dump(pRes, 0, 0);
                    }
                }
            }
        }

        LeaveCriticalSection(&(g_pChitin->field_2FC));
        LeaveCriticalSection(&(g_pChitin->field_314));
    }
}

// #binary-identical
// 0x787A70
BOOL CDimm::ReduceServicedList()
{
    POSITION pos;

    // DEVIATION: see ReduceFreedList.
    EnterCriticalSection(&(g_pChitin->field_314));
    EnterCriticalSection(&(g_pChitin->field_2FC));

    ReduceFreedList(1200000);

    pos = m_lServicedLow.GetHeadPosition();
    // NOTE: Uninline `MemoryAlmostFull`.
    while (MemoryAlmostFull() && pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedLow.GetNext(pos));
        if (pRes != NULL && pRes->field_40 == 0) {
            if (pRes->OnResourceFreed()) {
                Dump(pRes, 1, 0);
                // NOTE: Not sure why it uses bare `free`, but it's definitely
                // not `delete`.
                free(pRes);
            } else {
                Dump(pRes, 0, 0);
            }
        }
    }

    pos = m_lServicedMedium.GetHeadPosition();
    // NOTE: Uninline `MemoryAlmostFull`.
    while (MemoryAlmostFull() && pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedLow.GetNext(pos));
        if (pRes != NULL && pRes->field_40 == 0) {
            if (pRes->OnResourceFreed()) {
                Dump(pRes, 1, 0);
                // NOTE: Not sure why it uses bare `free`, but it's definitely
                // not `delete`.
                free(pRes);
            } else {
                Dump(pRes, 0, 0);
            }
        }
    }

    LeaveCriticalSection(&(g_pChitin->field_2FC));
    LeaveCriticalSection(&(g_pChitin->field_314));

    // NOTE: Uninline.
    return !MemoryAlmostFull();
}

// #binary-identical
// 0x787BA0
int CDimm::Release(CRes* pRes)
{
    // DEVIATION: a plain dec in the exe; see InternalDemand.
    AtomicAdd(pRes->field_40, -1);

    if (pRes->field_40 == 0) {
        field_29C -= pRes->nSize;
    }

    if (pRes->field_40 != 0 || (pRes->dwFlags & CRes::RES_FLAG_0x100) == 0) {
        if (pRes->field_44 == 0 && pRes->field_40 == 0) {
            EnterCriticalSection(&(g_pChitin->field_2FC));

            // DEVIATION: the exe does not look at the counts again here. The
            // other thread may have asked for the resource meanwhile.
            if (pRes->field_44 == 0 && pRes->field_40 == 0
                && (pRes->dwFlags & CRes::RES_FLAG_0x08) == 0) {
                if (pRes->m_pCurrentList != NULL) {
                    pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                    pRes->m_pCurrentList = NULL;
                    pRes->m_pCurrentListPos = NULL;
                }

                if ((pRes->dwFlags & (CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10)) != 0) {
                    pRes->m_pCurrentList = &m_lFreed;
                    pRes->m_pCurrentListPos = m_lFreed.AddTail(pRes);
                    pRes->dwFlags |= CRes::RES_FLAG_0x08;
                }
            }

            LeaveCriticalSection(&(g_pChitin->field_2FC));
        }

        if ((pRes->m_nID >> 20) < m_nResFiles && (pRes->m_nID & 0xFFF00000) < 0xFC000000) {
            CResFile* pResFile = m_ppResFiles[pRes->m_nID >> 20];
            EnterCriticalSection(&(g_pChitin->field_35C));

            if (pResFile->m_nRefCount <= 1) {
                pResFile->CloseFile();
                pResFile->m_nRefCount = 0;
            } else {
                pResFile->m_nRefCount -= 1;
            }

            LeaveCriticalSection(&(g_pChitin->field_35C));
        }

        return 0;
    } else {
        // DEVIATION: no lock in the exe; see ReduceFreedList. When the other
        // thread demanded the resource meanwhile, its release does this.
        EnterCriticalSection(&(g_pChitin->field_314));

        if (pRes->field_40 == 0 && (pRes->dwFlags & CRes::RES_FLAG_0x100) != 0) {
            pRes->dwFlags &= ~0x100;

            Dump(pRes, 1, 0);

            if (pRes->m_pDimmKeyTableEntry != NULL) {
                pRes->SetID(pRes->m_pDimmKeyTableEntry->nID);
            }
        }

        LeaveCriticalSection(&(g_pChitin->field_314));

        return 0;
    }
}

// #binary-identical
// 0x787CE0
void CDimm::ReleaseResObject(CRes* pRes)
{
    if (pRes != NULL) {
        // DEVIATION: see GetResObject.
        EnterCriticalSection(&(g_pChitin->field_314));

        CDimmKeyTableEntry* pKey = pRes->m_pDimmKeyTableEntry;
        if (pKey != NULL) {
            pKey->field_10 -= 1;
            if (pKey->field_10 <= 0) {
                pKey->field_10 = 0;
                Dump(pRes, 1, 0);
                pRes->m_pDimmKeyTableEntry = NULL;

                if (pKey->pRes != NULL) {
                    delete pKey->pRes;
                }
                pKey->pRes = NULL;
            }
        }

        LeaveCriticalSection(&(g_pChitin->field_314));
    }
}

// 0x787D30
BOOL CDimm::RemoveFromDirectoryList(const CString& sDirName, BOOL bRescan)
{
    CString sResolvedDirName;
    CString sCurrentDirName;

    if (!g_pChitin->lAliases.ResolveFileName(sDirName, sResolvedDirName)) {
        sResolvedDirName = sDirName;
    }

    POSITION pos = m_lDirectories.GetHeadPosition();
    while (pos != NULL) {
        sCurrentDirName = m_lDirectories.GetAt(pos);
        // Without case, like AddToDirectoryList (_mbsicmp, 0x787DAF).
        if (sResolvedDirName.CompareNoCase(sCurrentDirName) == 0) {
            break;
        }

        m_lDirectories.GetNext(pos);
    }

    if (pos == NULL) {
        return FALSE;
    }

    // DEVIATION: the exe takes the lock for the rescan only. Another thread
    // that loads a file of these directories walks the list under the lock.
    EnterCriticalSection(&(g_pChitin->field_314));

    m_lDirectories.RemoveAt(pos);

    if (m_cKeyTable.m_bInitialized) {
        if (bRescan) {
            m_cKeyTable.RescanEverything();
        }
    }

    LeaveCriticalSection(&(g_pChitin->field_314));

    // exe 0x787F00 mov eax, 1: TRUE once a directory was found and removed;
    // the miss exit (0x787DE7 xor eax,eax) is the only FALSE return.
    return TRUE;
}

// #binary-identical
// 0x787F20
int CDimm::Request(CRes* pRes)
{
    // DEVIATION: the exe opens the file last. The resource server could then
    // find the resource on the list with its file still closed.
    if ((pRes->m_nID >> 20) < m_nResFiles && (pRes->m_nID & 0xFFF00000) < 0xFC000000) {
        CResFile* pResFile = m_ppResFiles[pRes->m_nID >> 20];

        CResCache* pResCache = &(g_pChitin->cDimm.cResCache);
        EnterCriticalSection(&(g_pChitin->field_35C));
        while (pResCache->field_110 == 1) {
            LeaveCriticalSection(&(g_pChitin->field_35C));

            while (pResCache->field_110 == 1) {
                SleepEx(50, FALSE);
            }

            EnterCriticalSection(&(g_pChitin->field_35C));
        }

        if (pResFile->m_nRefCount <= 0) {
            pResFile->m_nRefCount = 0;
            pResFile->OpenFile();
        }

        pResFile->m_nRefCount += 1;

        LeaveCriticalSection(&(g_pChitin->field_35C));
    }

    // DEVIATION: the exe tests and counts outside the lock. Both threads ask
    // for the same resource; when both saw no request yet, it went onto the
    // list twice, and the first entry could never be taken off again: the
    // resource server stopped at it for good.
    EnterCriticalSection(&(g_pChitin->field_2FC));

    if (pRes->field_44 == 0 && pRes->field_40 == 0) {
        if ((pRes->dwFlags & CRes::RES_FLAG_0x08) == CRes::RES_FLAG_0x08) {
            if (pRes->m_pCurrentList != NULL) {
                pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                pRes->m_pCurrentList = NULL;
                pRes->m_pCurrentListPos = NULL;
            }

            pRes->dwFlags &= ~CRes::RES_FLAG_0x08;
        }

        if ((pRes->dwFlags & CRes::RES_FLAG_0x04) == CRes::RES_FLAG_0x04) {
            if (pRes->m_pCurrentListPos != NULL) {
                if (pRes->m_pCurrentList != NULL) {
                    pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                    pRes->m_pCurrentList = NULL;
                    pRes->m_pCurrentListPos = NULL;
                }
            }

            switch (pRes->dwFlags & 3) {
            case PRIORITY_HIGH:
                pRes->m_pCurrentList = &m_lServicedHigh;
                pRes->m_pCurrentListPos = m_lServicedHigh.AddTail(pRes);
                break;
            case PRIORITY_MEDIUM:
                pRes->m_pCurrentList = &m_lServicedMedium;
                pRes->m_pCurrentListPos = m_lServicedMedium.AddTail(pRes);
                break;
            default:
                pRes->m_pCurrentList = &m_lServicedLow;
                pRes->m_pCurrentListPos = m_lServicedLow.AddTail(pRes);
                break;
            }
        } else {
            if ((pRes->dwFlags & CRes::RES_FLAG_0x10) != CRes::RES_FLAG_0x10) {
                switch (pRes->dwFlags & 3) {
                case PRIORITY_HIGH:
                    pRes->m_pCurrentList = &m_lRequestedHigh;
                    pRes->m_pCurrentListPos = m_lRequestedHigh.AddTail(pRes);
                    break;
                case PRIORITY_MEDIUM:
                    pRes->m_pCurrentList = &m_lRequestedMedium;
                    pRes->m_pCurrentListPos = m_lRequestedMedium.AddTail(pRes);
                    break;
                default:
                    pRes->m_pCurrentList = &m_lRequestedLow;
                    pRes->m_pCurrentListPos = m_lRequestedLow.AddTail(pRes);
                    break;
                }
            }
        }
    }

    pRes->field_44 += 1;

    LeaveCriticalSection(&(g_pChitin->field_2FC));

    return 0;
}

// 0x7880E0
BOOL CDimm::RequestsPending(int nPriority)
{
    BOOL rc = FALSE;

    EnterCriticalSection(&(g_pChitin->field_2FC));

    switch (nPriority) {
    case PRIORITY_LOW:
        if (!m_lRequestedLow.IsEmpty()) {
            rc = TRUE;
        }
        break;
    case PRIORITY_MEDIUM:
        if (!m_lRequestedMedium.IsEmpty()) {
            rc = TRUE;
        }
        break;
    case PRIORITY_HIGH:
        if (!m_lRequestedHigh.IsEmpty()) {
            rc = TRUE;
        }
        break;
    default:
        if (!m_lRequestedHigh.IsEmpty() || !m_lRequestedMedium.IsEmpty() || !m_lRequestedLow.IsEmpty()) {
            rc = TRUE;
        }
        break;
    }

    LeaveCriticalSection(&(g_pChitin->field_2FC));

    return rc;
}

// 0x788160
INT CDimm::RequestsPendingCount()
{
    EnterCriticalSection(&(g_pChitin->field_2FC));

    INT low = m_lRequestedLow.GetCount();
    INT medium = m_lRequestedMedium.GetCount();
    INT high = m_lRequestedHigh.GetCount();

    LeaveCriticalSection(&(g_pChitin->field_2FC));

    return low + medium + high;
}

// 0x7881B0
INT CDimm::RequestsPendingCount(int nPriority)
{
    INT count;

    EnterCriticalSection(&(g_pChitin->field_2FC));

    switch (nPriority) {
    case PRIORITY_LOW:
        count = m_lRequestedLow.GetCount();
        break;
    case PRIORITY_MEDIUM:
        count = m_lRequestedMedium.GetCount();
        break;
    case PRIORITY_HIGH:
        count = m_lRequestedHigh.GetCount();
        break;
    default:
        count = m_lRequestedHigh.GetCount() + m_lRequestedLow.GetCount() + m_lRequestedMedium.GetCount();
        break;
    }

    LeaveCriticalSection(&(g_pChitin->field_2FC));

    return count;
}

// 0x788220
BOOL CDimm::Resume()
{
    if (field_E6 > 0) {
        field_E6--;
        if (field_E6 <= 0) {
            field_E6 = 0;
            field_4 = 0;
            field_8 = 0;
            return TRUE;
        }
    }
    return FALSE;
}

// 0x788250
BOOL CDimm::ResumeServicing()
{
    if (!RequestsPending(PRIORITY_ANY)) {
        return FALSE;
    }

    if (field_DA > field_D6) {
        ReduceFreedList(1200000);
        if (field_DA >= field_D6) {
            return FALSE;
        }
    }

    ResumeThread(g_pChitin->m_hRSThread);

    return TRUE;
}

// 0x7882D0
BOOL CDimm::ServiceFromFile(CRes* pRes, CString a3)
{
    CFile cFile;
    CString v1;

    if (!g_pChitin->lAliases.ResolveFileName(a3, v1)) {
        v1 = a3;
    }

    if (!cFile.Open(v1, CFile::OpenFlags::modeRead | CFile::OpenFlags::typeBinary, NULL)) {
        return FALSE;
    }

    UINT nSize = static_cast<UINT>(cFile.GetLength());
    if (nSize <= 0) {
        return FALSE;
    }

    pRes->m_pData = malloc(nSize);
    if (pRes->m_pData == NULL) {
        cFile.Close();
        return FALSE;
    }

    EnterCriticalSection(&(g_pChitin->field_32C));
    pRes->nSize = cFile.Read(pRes->m_pData, nSize);
    pRes->dwFlags |= CRes::RES_FLAG_0x04;
    LeaveCriticalSection(&(g_pChitin->field_32C));

    cFile.Close();

    if (pRes != NULL) {
        if ((pRes->dwFlags & CRes::RES_FLAG_0x04) != 0 && (pRes->dwFlags & (CRes::RES_FLAG_0x20 | CRes::RES_FLAG_0x40)) == 0) {
            pRes->dwFlags |= CRes::RES_FLAG_0x20;
            pRes->OnResourceServiced();
            pRes->dwFlags &= ~CRes::RES_FLAG_0x20;
            pRes->dwFlags |= CRes::RES_FLAG_0x40;
        }
    }

    pRes->nSize = 0;
    pRes->m_nID = -1;

    return TRUE;
}

// 0x788480
void CDimm::ServiceRequest(CRes* pRes, DWORD nBytesToRead)
{
    if (field_274 == NULL) {
        return;
    }

    if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) == 0) {
        RESID nFileID = pRes->GetID();
        CResFileInUse inUse((nFileID >> 20) < m_nResFiles && (nFileID & 0xFFF00000) < 0xFC000000
                ? m_ppResFiles[nFileID >> 20]
                : NULL);
        if (inUse.IsGone()) {
            // Cancelled meanwhile.
            field_274 = NULL;
            return;
        }

        EnterCriticalSection(&(g_pChitin->field_2FC));

        if (field_274 != NULL) {
            RESID nResID = pRes->GetID();
            if (((nResID >> 20) >= m_nResFiles
                    && (nResID & 0xFFF00000) < 0xFC000000)
                || (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x04 | CRes::Flags::RES_FLAG_0x10)) != 0) {
                pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x10;
                field_274 = NULL;
            } else {
                DWORD nSize = (nResID & 0xFFF00000) < 0xFC000000
                    ? m_ppResFiles[nResID >> 20]->GetFileSize(pRes->GetID())
                    : LocalGetResourceSize(pRes);

                if (nSize != 0) {
                    pRes->nSize = nSize;
                    if (Alloc(pRes, pRes->nSize)) {
                        if (pRes->m_pCurrentListPos != NULL && pRes->m_pCurrentList != NULL) {
                            pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                            pRes->m_pCurrentList = NULL;
                            pRes->m_pCurrentListPos = NULL;
                        }

                        pRes->dwFlags |= CRes::Flags::RES_FLAG_0x10;

                        switch (pRes->dwFlags & 3) {
                        case PRIORITY_MEDIUM:
                            pRes->m_pCurrentList = &m_lServicedMedium;
                            pRes->m_pCurrentListPos = m_lServicedMedium.AddTail(pRes);
                            break;
                        case PRIORITY_HIGH:
                            pRes->m_pCurrentList = &m_lServicedHigh;
                            pRes->m_pCurrentListPos = m_lServicedHigh.AddTail(pRes);
                            break;
                        default:
                            pRes->m_pCurrentList = &m_lServicedLow;
                            pRes->m_pCurrentListPos = m_lServicedLow.AddTail(pRes);
                            break;
                        }

                        LeaveCriticalSection(&(g_pChitin->field_2FC));

                        EnterCriticalSection(&(g_pChitin->field_32C));
                        if (field_274 != NULL) {
                            if (nBytesToRead < pRes->nSize) {
                                UINT nBytesRead = (nResID & 0xFFF00000) < 0xFC000000
                                    ? m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, nBytesToRead, 0)
                                    : LocalReadResource(pRes, nBytesToRead, 0);
                                if (field_CE == pRes || field_CE == NULL) {
                                    field_CE = pRes;
                                    field_D2 = nBytesRead;
                                } else {
                                    if (nBytesRead < pRes->nSize) {
                                        if ((nResID & 0xFFF00000) < 0xFC000000) {
                                            m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, pRes->nSize - nBytesRead, 0);
                                        } else {
                                            LocalReadResource(pRes, pRes->nSize - nBytesRead, 0);
                                        }

                                        pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x10;
                                        pRes->dwFlags |= CRes::Flags::RES_FLAG_0x04;
                                    }
                                }
                            } else {
                                UINT nBytesRead = (nResID & 0xFFF00000) < 0xFC000000
                                    ? m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, pRes->nSize, 0)
                                    : LocalReadResource(pRes, pRes->nSize, 0);
                                if (nBytesRead < pRes->nSize) {
                                    if (field_CE == pRes || field_CE == NULL) {
                                        field_CE = pRes;
                                        field_D2 = nBytesRead;
                                    } else {
                                        UINT nMoreBytesRead = (nResID & 0xFFF00000) < 0xFC000000
                                            ? m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, pRes->nSize - nBytesRead, 0)
                                            : LocalReadResource(pRes, pRes->nSize - nBytesRead, 0);
                                        pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x10;
                                        pRes->dwFlags |= CRes::Flags::RES_FLAG_0x04;
                                    }
                                } else {
                                    if (field_CE == pRes || field_CE == NULL) {
                                        field_CE = NULL;
                                        field_D2 = nBytesRead;
                                        pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x10;
                                        pRes->dwFlags |= CRes::Flags::RES_FLAG_0x04;
                                    }
                                }
                            }
                        }
                        LeaveCriticalSection(&(g_pChitin->field_32C));
                        return;
                    }
                }
            }
        }

        LeaveCriticalSection(&(g_pChitin->field_2FC));
    } else {
        if (pRes->m_pCurrentList == &m_lRequestedHigh
            || pRes->m_pCurrentList == &m_lRequestedMedium
            || pRes->m_pCurrentList == &m_lRequestedLow) {
            EnterCriticalSection(&(g_pChitin->field_2FC));

            if (field_274 != NULL) {
                if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0) {
                    if (pRes->m_pData != NULL) {
                        if (pRes->m_pCurrentList == &m_lRequestedHigh
                            || pRes->m_pCurrentList == &m_lRequestedMedium
                            || pRes->m_pCurrentList == &m_lRequestedLow) {
                            if (pRes->m_pCurrentListPos != NULL && pRes->m_pCurrentList != NULL) {
                                pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                                pRes->m_pCurrentList = NULL;
                                pRes->m_pCurrentListPos = NULL;
                            }

                            switch (pRes->dwFlags & 3) {
                            case PRIORITY_MEDIUM:
                                pRes->m_pCurrentList = &m_lServicedMedium;
                                pRes->m_pCurrentListPos = m_lServicedMedium.AddTail(pRes);
                                break;
                            case PRIORITY_HIGH:
                                pRes->m_pCurrentList = &m_lServicedHigh;
                                pRes->m_pCurrentListPos = m_lServicedHigh.AddTail(pRes);
                                break;
                            default:
                                pRes->m_pCurrentList = &m_lServicedLow;
                                pRes->m_pCurrentListPos = m_lServicedLow.AddTail(pRes);
                                break;
                            }
                        }
                    }
                }
            }

            LeaveCriticalSection(&(g_pChitin->field_2FC));
        }
    }
}

// 0x788860
void CDimm::ServiceRequest(CRes* pRes)
{
    if (field_270 == NULL) {
        return;
    }

    if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) == 0) {
        EnterCriticalSection(&(g_pChitin->field_2FC));

        if (field_270 == NULL) {
            LeaveCriticalSection(&(g_pChitin->field_2FC));
            return;
        }

        RESID nResID = pRes->GetID();
        if (((nResID >> 20) >= m_nResFiles
                && (nResID & 0xFFF00000) < 0xFC000000)
            || (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x04 | CRes::Flags::RES_FLAG_0x10)) != 0) {
            if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x10) != 0) {
                // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
                // __LINE__: 6079
                UTIL_ASSERT(FALSE);
            }

            LeaveCriticalSection(&(g_pChitin->field_2FC));
            field_270 = NULL;
            return;
        }

        pRes->nSize = (nResID & 0xFFF00000) < 0xFC000000
            ? m_ppResFiles[nResID >> 20]->GetFileSize(pRes->GetID())
            : LocalGetResourceSize(pRes);

        if (pRes->nSize == 0 || !Alloc(pRes, pRes->nSize)) {
            LeaveCriticalSection(&(g_pChitin->field_2FC));
            field_270 = NULL;
            return;
        }

        if (pRes->m_pCurrentListPos != NULL && pRes->m_pCurrentList != NULL) {
            pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
            pRes->m_pCurrentList = NULL;
            pRes->m_pCurrentListPos = NULL;
        }

        pRes->dwFlags |= CRes::Flags::RES_FLAG_0x10;

        switch (pRes->dwFlags & 3) {
        case PRIORITY_MEDIUM:
            pRes->m_pCurrentList = &m_lServicedMedium;
            pRes->m_pCurrentListPos = m_lServicedMedium.AddTail(pRes);
            break;
        case PRIORITY_HIGH:
            pRes->m_pCurrentList = &m_lServicedHigh;
            pRes->m_pCurrentListPos = m_lServicedHigh.AddTail(pRes);
            break;
        default:
            pRes->m_pCurrentList = &m_lServicedLow;
            pRes->m_pCurrentListPos = m_lServicedLow.AddTail(pRes);
            break;
        }

        LeaveCriticalSection(&(g_pChitin->field_2FC));

        EnterCriticalSection(&(g_pChitin->field_32C));
        if (field_270 != NULL) {
            UINT nBytesRead = (nResID & 0xFFF00000) < 0xFC000000
                ? m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, pRes->nSize, 0)
                : LocalReadResource(pRes, pRes->nSize, 0);
            if (nBytesRead < pRes->nSize) {
                if (field_CE == pRes || field_CE == NULL) {
                    field_CE = pRes;
                    field_D2 = nBytesRead;
                } else {
                    UINT nMoreBytesRead = (nResID & 0xFFF00000) < 0xFC000000
                        ? m_ppResFiles[nResID >> 20]->ReadResource(nResID, pRes->m_pData, pRes->nSize - nBytesRead, 0)
                        : LocalReadResource(pRes, pRes->nSize - nBytesRead, 0);
                    pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x10;
                    pRes->dwFlags |= CRes::Flags::RES_FLAG_0x04;
                }
            } else {
                if (field_CE == pRes || field_CE == NULL) {
                    field_CE = NULL;
                    field_D2 = nBytesRead;
                    pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x10;
                    pRes->dwFlags |= CRes::Flags::RES_FLAG_0x04;
                }
            }
        }
        LeaveCriticalSection(&(g_pChitin->field_32C));
        field_270 = NULL;
    } else {
        if (pRes->m_pCurrentList == &m_lRequestedHigh
            || pRes->m_pCurrentList == &m_lRequestedMedium
            || pRes->m_pCurrentList == &m_lRequestedLow) {
            EnterCriticalSection(&(g_pChitin->field_2FC));

            if (field_270 != NULL) {
                if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0) {
                    if (pRes->m_pData != NULL) {
                        if (pRes->m_pCurrentList == &m_lRequestedHigh
                            || pRes->m_pCurrentList == &m_lRequestedMedium
                            || pRes->m_pCurrentList == &m_lRequestedLow) {
                            if (pRes->m_pCurrentListPos != NULL && pRes->m_pCurrentList != NULL) {
                                pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                                pRes->m_pCurrentList = NULL;
                                pRes->m_pCurrentListPos = NULL;
                            }

                            switch (pRes->dwFlags & 3) {
                            case PRIORITY_MEDIUM:
                                pRes->m_pCurrentList = &m_lServicedMedium;
                                pRes->m_pCurrentListPos = m_lServicedMedium.AddTail(pRes);
                                break;
                            case PRIORITY_HIGH:
                                pRes->m_pCurrentList = &m_lServicedHigh;
                                pRes->m_pCurrentListPos = m_lServicedHigh.AddTail(pRes);
                                break;
                            default:
                                pRes->m_pCurrentList = &m_lServicedLow;
                                pRes->m_pCurrentListPos = m_lServicedLow.AddTail(pRes);
                                break;
                            }
                        }
                    }
                }
            }

            LeaveCriticalSection(&(g_pChitin->field_2FC));
        }
    }
}

// #binary-identical
// 0x788BE0
void CDimm::SetNewPriority(CRes* pRes, unsigned int nNewPriority)
{
    EnterCriticalSection(&(g_pChitin->field_2FC));

    if (pRes->field_44 > 0) {
        if (nNewPriority != (pRes->dwFlags & 3)) {
            if ((pRes->dwFlags & (CRes::RES_FLAG_0x10 | CRes::RES_FLAG_0x04)) == 0) {
                if (pRes->m_pCurrentListPos != NULL) {
                    if (pRes->m_pCurrentList != NULL) {
                        pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                        pRes->m_pCurrentList = NULL;
                        pRes->m_pCurrentListPos = NULL;
                    }
                }

                switch (nNewPriority) {
                case PRIORITY_HIGH:
                    pRes->m_pCurrentList = &m_lRequestedHigh;
                    pRes->m_pCurrentListPos = m_lRequestedHigh.AddTail(pRes);
                    break;
                case PRIORITY_MEDIUM:
                    pRes->m_pCurrentList = &m_lRequestedMedium;
                    pRes->m_pCurrentListPos = m_lRequestedMedium.AddTail(pRes);
                    break;
                default:
                    pRes->m_pCurrentList = &m_lRequestedLow;
                    pRes->m_pCurrentListPos = m_lRequestedLow.AddTail(pRes);
                    break;
                }
            } else {
                if (pRes->m_pCurrentListPos != NULL) {
                    if (pRes->m_pCurrentList != NULL) {
                        pRes->m_pCurrentList->RemoveAt(pRes->m_pCurrentListPos);
                        pRes->m_pCurrentList = NULL;
                        pRes->m_pCurrentListPos = NULL;
                    }
                }

                switch (nNewPriority) {
                case PRIORITY_HIGH:
                    pRes->m_pCurrentList = &m_lServicedHigh;
                    pRes->m_pCurrentListPos = m_lServicedHigh.AddTail(pRes);
                    break;
                case PRIORITY_MEDIUM:
                    pRes->m_pCurrentList = &m_lServicedMedium;
                    pRes->m_pCurrentListPos = m_lServicedMedium.AddTail(pRes);
                    break;
                default:
                    pRes->m_pCurrentList = &m_lServicedLow;
                    pRes->m_pCurrentListPos = m_lServicedLow.AddTail(pRes);
                    break;
                }
            }
        }
    }

    switch (nNewPriority) {
    case PRIORITY_HIGH:
        pRes->dwFlags &= ~0x1;
        pRes->dwFlags |= 0x2;
        break;
    case PRIORITY_MEDIUM:
        pRes->dwFlags &= ~0x2;
        pRes->dwFlags |= 0x1;
        break;
    default:
        pRes->dwFlags &= ~0x3;
        break;
    }

    LeaveCriticalSection(&(g_pChitin->field_2FC));
}

// 0x788CD0
BOOL CDimm::Suspend()
{
    field_E6++;
    if (field_E6 > 0) {
        field_8++;
        field_4 = 1;
    }
    return TRUE;
}

// 0x788CF0
void CDimm::Update()
{
    CRes* pRes = NULL;
    BOOL bContinue = TRUE;
    BOOL bStop = FALSE;

    if (!field_4) {
        field_8++;
        field_4 = 1;

        while (bContinue && !g_pChitin->m_bExitRSThread && !field_0 && !bStop) {
            EnterCriticalSection(&(g_pChitin->field_314));

            DWORD nBytesRead = 0;
            if (field_CE != NULL) {
                field_274 = pRes;
                PartialServiceRequest(field_CE, 310048);
                nBytesRead = field_D2;
            }

            LeaveCriticalSection(&(g_pChitin->field_314));

            EnterCriticalSection(&(g_pChitin->field_2FC));

            if (field_274 == pRes) {
                if (pRes != NULL) {
                    if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0
                        && (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x20 | CRes::Flags::RES_FLAG_0x40)) == 0) {
                        pRes->dwFlags |= CRes::Flags::RES_FLAG_0x20;
                        pRes->OnResourceServiced();
                        pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x20;
                        pRes->dwFlags |= CRes::Flags::RES_FLAG_0x40;
                    }
                }
            }

            while (nBytesRead < 30000 && !g_pChitin->m_bExitRSThread && !field_0 && field_DA < field_D6) {
                if (!m_lRequestedHigh.IsEmpty()) {
                    pRes = static_cast<CRes*>(m_lRequestedHigh.GetHead());
                    field_274 = pRes;
                    LeaveCriticalSection(&(g_pChitin->field_2FC));
                    EnterCriticalSection(&(g_pChitin->field_314));
                    if (field_274 == pRes) {
                        ServiceRequest(pRes, 310048 - nBytesRead);
                    }
                    LeaveCriticalSection(&(g_pChitin->field_314));
                    EnterCriticalSection(&(g_pChitin->field_2FC));
                    nBytesRead += field_D2;
                    if (field_274 == pRes) {
                        if (pRes != NULL) {
                            if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0
                                && (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x20 | CRes::Flags::RES_FLAG_0x40)) == 0) {
                                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x20;
                                pRes->OnResourceServiced();
                                pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x20;
                                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x40;
                            }
                        }
                    }
                } else if (!m_lRequestedMedium.IsEmpty()) {
                    pRes = static_cast<CRes*>(m_lRequestedMedium.GetHead());
                    field_274 = pRes;
                    LeaveCriticalSection(&(g_pChitin->field_2FC));
                    EnterCriticalSection(&(g_pChitin->field_314));
                    if (field_274 == pRes) {
                        ServiceRequest(pRes, 310048 - nBytesRead);
                    }
                    LeaveCriticalSection(&(g_pChitin->field_314));
                    EnterCriticalSection(&(g_pChitin->field_2FC));
                    nBytesRead += field_D2;
                    if (field_274 == pRes) {
                        if (pRes != NULL) {
                            if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0
                                && (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x20 | CRes::Flags::RES_FLAG_0x40)) == 0) {
                                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x20;
                                pRes->OnResourceServiced();
                                pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x20;
                                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x40;
                            }
                        }
                    }
                } else if (!m_lRequestedLow.IsEmpty()) {
                    pRes = static_cast<CRes*>(m_lRequestedLow.GetHead());
                    field_274 = pRes;
                    LeaveCriticalSection(&(g_pChitin->field_2FC));
                    EnterCriticalSection(&(g_pChitin->field_314));
                    if (field_274 == pRes) {
                        ServiceRequest(pRes, 310048 - nBytesRead);
                    }
                    LeaveCriticalSection(&(g_pChitin->field_314));
                    EnterCriticalSection(&(g_pChitin->field_2FC));
                    nBytesRead += field_D2;
                    if (field_274 == pRes) {
                        if (pRes != NULL) {
                            if ((pRes->dwFlags & CRes::Flags::RES_FLAG_0x04) != 0
                                && (pRes->dwFlags & (CRes::Flags::RES_FLAG_0x20 | CRes::Flags::RES_FLAG_0x40)) == 0) {
                                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x20;
                                pRes->OnResourceServiced();
                                pRes->dwFlags &= ~CRes::Flags::RES_FLAG_0x20;
                                pRes->dwFlags |= CRes::Flags::RES_FLAG_0x40;
                            }
                        }
                    }
                } else {
                    bContinue = FALSE;
                    break;
                }
            }

            LeaveCriticalSection(&(g_pChitin->field_2FC));

            if (field_DA > field_D6) {
                ReduceFreedList(1200000);
                if (field_DA > field_D6) {
                    bStop = TRUE;
                }
            }
        }

        field_8--;
        field_4 = 0;
    }
}

// 0x789090
BOOL CDimm::WriteFile(const CString& sDirName, const CString& sFileName, LPVOID lpBuf, DWORD dwSize)
{
    CString v1;
    CString sResolvedFileName;
    CFile cFile;

    char path[MAX_PATH];
    if (_getcwd(path, MAX_PATH) == NULL) {
        return FALSE;
    }

    if (!WriteSetUp(sDirName + sFileName, sResolvedFileName)) {
        return FALSE;
    }

    EnterCriticalSection(&(g_pChitin->field_344));

    BOOL bResult = FALSE;

    DWORD dwAttrs = GetFileAttributesA(sResolvedFileName);
    if (dwAttrs != -1 && (dwAttrs & FILE_ATTRIBUTE_READONLY) != 0) {
        SetFileAttributesA(sResolvedFileName, dwAttrs & ~FILE_ATTRIBUTE_READONLY);
    }

    if (cFile.Open(sResolvedFileName, CFile::OpenFlags::modeCreate | CFile::OpenFlags::typeBinary | CFile::OpenFlags::modeWrite, NULL)) {
        cFile.Write(lpBuf, dwSize);

        // NOTE: Portability: the original catches the CFileException of a
        // failed write (disk full) and returns FALSE (0x7891C9).
        bResult = cFile.WriteOk();
        cFile.Close();
    }

    LeaveCriticalSection(&(g_pChitin->field_344));

    _chdir(path);

    return bResult;
}

// 0x789250
BOOL CDimm::WriteResourceWithData(const CString& sDirName, CRes* pRes, LPVOID lpBuf, DWORD dwSize)
{
    CString sFileName;
    CString sBaseName;
    CString sExtension;

    if (pRes == NULL) {
        return FALSE;
    }

    if (FindDirectoryInDirectoryList(sDirName) == DIMM_NOT_IN_DIRECTORY_LIST) {
        if (!AddToDirectoryList(sDirName, FALSE)) {
            return FALSE;
        }
    }

    RESID nID = (pRes->GetID() & 0xFFFFF) | (static_cast<DWORD>(~FindDirectoryInDirectoryList(sDirName)) << 20);
    CResRef cResRef = pRes->GetResRef();
    USHORT nType = pRes->GetType();

    sBaseName = cResRef.GetResRefStr();
    g_pChitin->TranslateType(nType, sExtension);
    sFileName = sBaseName + "." + sExtension;

    if (WriteFile(sDirName, sFileName, lpBuf, dwSize) != TRUE) {
        return FALSE;
    }

    if (pRes->m_pDimmKeyTableEntry != NULL && pRes->m_pDimmKeyTableEntry->nID != nID) {
        pRes->m_pDimmKeyTableEntry->nID = nID;

        if (pRes->GetDemands() > 0) {
            pRes->dwFlags |= CRes::RES_FLAG_0x100;
        } else {
            g_pChitin->cDimm.Dump(pRes, 1, 0);
            pRes->SetID(nID);
        }
    }

    return TRUE;
}

// NOTE: Not in the original.
static BOOL IsDirectory(const CString& sPath)
{
    DWORD dwAttributes = GetFileAttributesA(sPath);
    return dwAttributes != INVALID_FILE_ATTRIBUTES && (dwAttributes & FILE_ATTRIBUTE_DIRECTORY) != 0;
}

// 0x789480
BOOL CDimm::WriteSetUp(const CString& sFileName, CString& sResolvedFileName)
{
    CString sResolvedFileNameTemp;
    CString sDirName;

    if (!g_pChitin->lAliases.ResolveFileName(sFileName, sResolvedFileNameTemp)) {
        sResolvedFileNameTemp = sFileName;
    }

    INT nSlash = sResolvedFileNameTemp.ReverseFind('\\');
    if (nSlash == -1) {
        // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
        // __LINE__: 6809
        UTIL_ASSERT(FALSE);
    }

    sDirName = sResolvedFileNameTemp.Left(nSlash);

    // DEVIATION: The original tests and creates the directory by changing the
    // process's current directory and back (0x789480). A quick save writes
    // its files on two threads, and a relative path either one opened in
    // between went to the wrong place: "Save game failed". Ours never
    // changes it, and a directory the other thread has just created counts.
    if (!IsDirectory(sDirName)) {
        for (INT nPos = 1; nPos < sDirName.GetLength(); nPos++) {
            if (sDirName[nPos] == '\\' && !IsDirectory(sDirName.Left(nPos))) {
                CreateDirectoryA(sDirName.Left(nPos), NULL);
            }
        }

        CreateDirectoryA(sDirName, NULL);
        if (!IsDirectory(sDirName)) {
            return FALSE;
        }
    }

    sResolvedFileName = sResolvedFileNameTemp;
    return TRUE;
}

// 0x789710
BOOL CDimm::Alloc(CRes* pRes, DWORD nSize)
{
    POSITION pos;

    EnterCriticalSection(&(g_pChitin->field_2FC));

    if (pRes->m_pData != NULL) {
        // __FILE__: C:\Projects\Icewind2\src\chitin\ChDimm.cpp
        // __LINE__: 7095
        UTIL_ASSERT_MSG(pRes != NULL, "Attempting to free invalid resource.");

        free(pRes->m_pData);
        pRes->m_pData = NULL;
        field_DA -= pRes->nSize;
    }

    ReduceFreedList(1200000);

    pos = m_lServicedLow.GetHeadPosition();
    while (field_DA > field_D6 && pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedLow.GetNext(pos));
        if (pRes != NULL) {
            if (pRes->field_40 == 0) {
                if (pRes->OnResourceFreed()) {
                    Dump(pRes, 1, 0);
                    free(pRes);
                } else {
                    Dump(pRes, 0, 0);
                }
            }
        }
    }

    pos = m_lServicedMedium.GetHeadPosition();
    while (field_DA > field_D6 && pos != NULL) {
        CRes* pRes = static_cast<CRes*>(m_lServicedMedium.GetNext(pos));
        if (pRes != NULL) {
            if (pRes->field_40 == 0) {
                if (pRes->OnResourceFreed()) {
                    Dump(pRes, 1, 0);
                    free(pRes);
                } else {
                    Dump(pRes, 0, 0);
                }
            }
        }
    }

    LeaveCriticalSection(&(g_pChitin->field_2FC));

    if (field_DA > field_D6) {
        return FALSE;
    }

    pRes->m_pData = malloc(nSize);
    field_DA += nSize;
    if (pRes->m_pData == NULL) {
        return FALSE;
    }

    if (nSize >= 4) {
        memcpy(reinterpret_cast<BYTE*>(pRes->m_pData) + nSize - 4, "Yuki", 4);
    }

    return TRUE;
}

// 0x790DE0
CString CDimm::GetCDSwitchDriveLetter()
{
    return m_sCDSwitchDriveLetter;
}

// FIXME: `sDrive` should be reference.
//
// 0x5FBE70
void CDimm::SetCDSwitchDriveLetter(CString sDrive)
{
    m_sCDSwitchDriveLetter = sDrive;
}
