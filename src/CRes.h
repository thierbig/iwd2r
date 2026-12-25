#ifndef CRES_H_
#define CRES_H_

#include "mfc.h"

#include "CChitin.h"
#include "CResRef.h"
#include "ChDataTypes.h"

struct CDimmKeyTableEntry;

class CRes : public CObject {
public:
    enum Flags {
        RES_FLAG_0x04 = 0x04,
        RES_FLAG_0x08 = 0x08,
        RES_FLAG_0x10 = 0x10,
        RES_FLAG_0x20 = 0x20,
        RES_FLAG_0x40 = 0x40,
        RES_FLAG_0x100 = 0x100,
    };

    CRes();
    /* 0000 */ /* GetRuntimeClass */
    /* 0004 */ ~CRes() override;
    /* 0008 */ /* Serialize */
    /* 000C */ virtual BOOL OnResourceFreed();
    /* 0010 */ virtual void OnResourceServiced();
    /* 0014 */ virtual int GetFixedResourceSize();
    /* 0018 */ virtual int GetFixedResourceDataOffset();
    /* 001C */ virtual CResRef GetResRef();
    /* 0020 */ virtual USHORT GetType();

    int CancelRequest();
    void* Demand();
    int Dump(int a2);
    int GetDemands();
    RESID GetID();
    int Release();
    int Request();
    void SetID(RESID nNewID);
    void SetPriority(unsigned int nNewPriority);
    BOOL Write(const CString& sFilePath, LPVOID lpBuf, DWORD dwSize);

    /* 0004 */ DWORD dwFlags; // #guess
    /* 0008 */ void* m_pData;
    /* 000C */ CObList* m_pCurrentList; // #guess
    /* 0010 */ CDimmKeyTableEntry* m_pDimmKeyTableEntry; // #guess
    /* 0014 */ DWORD nSize;
    /* 0018 */ int field_18;
    /* 001C */ DWORD m_nResSizeActual;
    /* 0020 */ CCriticalSection field_20;
    /* 0040 */ int field_40;
    /* 0044 */ int field_44;
    /* 0048 */ POSITION m_pCurrentListPos; // #guess
    /* 004C */ RESID m_nID;
};

// The exe compiles CResHelper instantiations at pack(2): in CVidBitmap the
// helper subobject sits at [0xA0,0xB0) (pRes/cResRef handled by ctor 0x7B2AD0
// and dtor 0x7B2DB0) and the following member starts at the unaligned 0xB0.
// Its members (0x0/0x4/0x8, size 0x10) are naturally aligned already, so
// pack(2) moves nothing; it only drops the template's alignment from 4 to 2
// so CVidBitmap rounds to the exe sizeof 0xBA instead of 0xBC. CRes itself
// is untouched.
#pragma pack(push, 2)
template <class T, int nType>
class CResHelper {
public:
    /* 0000 */ BOOL bLoading;
    /* 0004 */ T* pRes;
    /* 0008 */ CResRef cResRef;

    CResHelper()
    {
        pRes = NULL;
        cResRef = "";
        bLoading = FALSE;
    }

    ~CResHelper()
    {
        if (pRes != NULL && cResRef != "") {
            if (bLoading) {
                (static_cast<CRes*>(pRes))->CancelRequest();
                bLoading = FALSE;
            }
            g_pChitin->cDimm.ReleaseResObject(pRes);
        }
        pRes = NULL;
    }

    void SetResRef(const CResRef& cNewResRef, BOOL bSetAutoRequest, BOOL bWarningIfMissing)
    {
        if (cResRef != cNewResRef) {
            if (pRes != NULL && cResRef != "" && bLoading) {
                (static_cast<CRes*>(pRes))->CancelRequest();
            }

            if (cNewResRef != "") {
                T* pNewRes = static_cast<T*>(g_pChitin->cDimm.GetResObject(cNewResRef, nType, bWarningIfMissing));
                if (pNewRes != NULL) {
                    pRes = pNewRes;
                    if (bSetAutoRequest) {
                        bLoading = TRUE;
                        static_cast<CRes*>(pNewRes)->Request();
                    }
                    cResRef = cNewResRef;
                } else {
                    pRes = NULL;
                    cResRef = "";
                }
            } else {
                pRes = NULL;
                cResRef = "";
            }
        }
    }

    T* GetRes()
    {
        return pRes;
    }

    const CResRef& GetResRef() const
    {
        return cResRef;
    }

    int Request()
    {
        if (pRes != NULL) {
            return static_cast<CRes*>(pRes)->Request();
        } else {
            return 0;
        }
    }

    int Release()
    {
        // Binds to T::Release, not CRes::Release (Release is non-virtual).
        // exe inline (CVidCell::IsEndOfSequence 0x7AE118): mov ecx,[esi+0xb8]
        // (m_header.pRes); call 0x77FE40 = CResCellHeader::Release. No null
        // check: cResRef != "" implies pRes != NULL (SetResRef invariant).
        return pRes->Release();
    }

    void CancelRequest()
    {
        if (pRes != NULL) {
            static_cast<CRes*>(pRes)->CancelRequest();
        }
    }
};
#pragma pack(pop)

#endif /* CRES_H_ */
