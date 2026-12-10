#ifndef CAIIDLIST_H_
#define CAIIDLIST_H_

#include "mfc.h"

#include "CRes.h"
#include "CResText.h"

class CAIId {
public:
    LONG m_id;
    CString m_line;
};

class CAIIdList : public CResHelper<CResText, 1008> {
public:
    CAIIdList();
    CAIIdList(CResRef id);
    // exe has its own virtual destructor (vtable 0x847C24, slot 0 = scalar
    // deleting dtor 0x40A260; the ctor writes it at this+0 last, 0x40A2EF),
    // so the vptr sits at +0 and every member below shifts +4.
    virtual ~CAIIdList();
    void LoadList(BOOL faster);
    CAIId* Find(CString name, BOOL caseSensitive) const;
    void LoadList(CResRef id, BOOL faster);
    CAIId* Find(LONG id) const;

    /* 0014 */ CString m_fileName;
    /* 0018 */ CTypedPtrList<CPtrList, CAIId*> m_idList;
    /* 0034 */ BOOL m_faster;
    /* 0038 */ CAIId** m_pIdArray;
    /* 003C */ LONG m_nArray;
};

#endif /* CAIIDLIST_H_ */
