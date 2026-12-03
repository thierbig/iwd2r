#include "CResCHR.h"

#include "CUtil.h"

namespace {
// NOTE: exe CResCHR::Parse calls CUtil::UtilAssert (0x402416) and CONTINUES:
// the nine CString temporaries are destroyed (0x402426..0x402499) and the arm
// returns 0 (0x40249E). The project-wide CUtil::UtilAssert is declared
// __declspec(noreturn) (assert-only arms rely on it for MSVC C4716), which
// would make MSVC emit nothing after the call here; this non-noreturn alias
// makes Parse emit the same tail the exe does. At runtime neither ever
// returns (UtilAssert aborts).
__declspec(noinline) void ReturningUtilAssert(int nLineNumber, const char* szFileName, const char* pExp, const char* pText)
{
    CUtil::UtilAssert(nLineNumber, szFileName, pExp, pText);
}
}  // namespace

// 0x402220
CResCHR::CResCHR()
{
    m_bParsed = FALSE;
}

// 0x402260
CResCHR::~CResCHR()
{
}

// 0x402270
void* CResCHR::Demand()
{
    void* pData = CRes::Demand();
    if (!m_bParsed || GetDemands() <= 1) {
        Parse(pData);

        if (!m_bParsed) {
            return NULL;
        }
    }

    return pData;
}

// 0x4022B0
int CResCHR::Release()
{
    int rc = CRes::Release();
    if (GetDemands() <= 0) {
        m_bParsed = FALSE;
    }
    return rc;
}

// 0x4022E0
BOOL CResCHR::Parse(void* pData)
{
    if (pData == NULL) {
        // NOTE: exe 0x402305 returns the current m_bParsed, not a hardcoded FALSE.
        return m_bParsed;
    }

    EXPORT_CHARACTER_HEADER* header = reinterpret_cast<EXPORT_CHARACTER_HEADER*>(pData);
    // NOTE: "CHR " read little-endian (0x40231C).
    if (header->nFileType != 0x20524843) {
        // NOTE: Looks like deviation from similar `Parse` methods.
        return FALSE;
    }

    if (memcmp(pData, "CHR V2.2", 8) != 0) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\BalDataTypes.cpp
        // __LINE__: 2182
        // FIXME: Typo in extension, should be "CHR".
        // NOTE: UTIL_ASSERT_MSG not used here — this arm must CONTINUE after
        // the assert like the exe (0x40241B..0x40249E), so it calls through
        // ReturningUtilAssert above.
        ReturningUtilAssert(__LINE__, __FILE__, "FALSE", CString("Character file version isn't ") + CString("CHR V2.2") + CString(": ") + CString(reinterpret_cast<const char*>(m_pDimmKeyTableEntry->resRef.GetResRef()), RESREF_SIZE) + CString(".CRE"));
        // NOTE: exe 0x40249E returns 0 with NO m_bParsed write — Demand()
        // keeps returning NULL for a bad-version resource.
        return FALSE;
    }

    m_bParsed = TRUE;

    return m_bParsed;
}
