#include "CResBIO.h"

// The exe inlines this ctor into CBaldurChitin::AllocResObject case 1022
// (arm at 0x423637): operator new(0x54) -> CRes::CRes 0x77E250 -> vtable
// 0x8480C8 -> [this+0x50] = FALSE.  No address of its own.
CResBIO::CResBIO()
{
    m_bParsed = FALSE;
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
