#include "CResBinary.h"

// 0x4028F0
CResBinary::CResBinary()
{
    field_54 = 0;
}

// 0x402930
CResBinary::~CResBinary()
{
}

// 0x402940
void* CResBinary::Demand()
{
    void* pData = CRes::Demand();

    if (field_54 != 0 && GetDemands() > 1) {
        return pData;
    }

    if (pData != NULL) {
        field_50 = static_cast<BYTE*>(pData) + 4;
        field_54 = 1;
    }

    if (field_54 == 0) {
        return NULL;
    }

    return pData;
}

// 0x402980
int CResBinary::Release()
{
    int result = CRes::Release();

    if (GetDemands() <= 0) {
        field_54 = 0;
    }

    return result;
}
