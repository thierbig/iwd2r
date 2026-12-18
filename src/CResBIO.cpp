#include "CResBIO.h"

// The exe inlines this ctor into CBaldurChitin::AllocResObject case 1022
// (arm at 0x423637): operator new(0x54) -> CRes::CRes 0x77E250 -> vtable
// 0x8480C8 -> [this+0x50] = FALSE.  No address of its own.
CResBIO::CResBIO()
{
    m_bParsed = FALSE;
}

// 0x423790
// Re-points the vtable at 0x8480C8 (0x423790) and tail-jumps into
// CRes::~CRes 0x77E2F0 (0x423796): nothing of its own to tear down. The
// scalar deleting thunk 0x423770 (vtable 0x8480C8 slot 1) wraps it.
CResBIO::~CResBIO()
{
}

// 0x4029F0
// The parsed-once latch: the first demand that comes back with data marks
// the resource parsed, and further demands return the buffer while more
// than one holder keeps it; a demand for unparsed data reports NULL.
void* CResBIO::Demand()
{
    void* pData = CRes::Demand();
    if (m_bParsed && GetDemands() > 1) {
        return pData;
    }
    if (pData != NULL) {
        m_bParsed = TRUE;
    }
    return m_bParsed ? pData : NULL;
}

// 0x4022B0
// One body with CResCHR::Release (COMDAT-folded in the exe): release
// through CRes::Release 0x77E5F0, then drop the parsed latch (+0x50) once
// no demand is left (GetDemands 0x77E550, `jg` keeps it).
int CResBIO::Release()
{
    int rc = CRes::Release();
    if (GetDemands() <= 0) {
        m_bParsed = FALSE;
    }
    return rc;
}
