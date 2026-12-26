#ifndef C2DARRAY_H_
#define C2DARRAY_H_

#include "CRes.h"
#include "CResText.h"

class C2DArray : public CResHelper<CResText, 1012> {
public:
    C2DArray();
    ~C2DArray();
    BOOL Demand();
    BOOL Release();
    void Load(const CResRef& cResRef);
    // The text parsing of Load, which the original inlines there after
    // demanding the resource: fills the labels, cells and default from 2DA
    // text without the resource manager.
    void LoadText(CString sText);
    const CString& GetAt(const CString& nX, const CString& nY) const;
    LONG GetAtLong(const CPoint& coordinates) const;
    SHORT GetHeight() const { return m_nSizeY; }
    SHORT GetWidth() const { return m_nSizeX; }
    // 0x403530
    CString GetDefault() const { return m_default; }
    CString* GetRowNames() const { return m_pNamesX; }
    CString* GetColumnNames() const { return m_pNamesY; }
    BOOLEAN Find(CString& sSearchString, CString& sXLabel, CString& sYLabel, BOOLEAN bSearchLabels) const;
    BOOLEAN Find(CString& sSearchString, CPoint& ptLocation, BOOLEAN bSearchLabels) const;
    BOOLEAN Find(CString& sSearchString, CPoint& ptLocation) const;

    const CString& GetAt(const CPoint& coordinates) const;

protected:
    /* 0010 */ CString* m_pNamesX;
    /* 0014 */ CString* m_pNamesY;
    /* 0018 */ CString* m_pArray;
    /* 001C */ CString m_default;
    /* 0020 */ SHORT m_nSizeX;
    /* 0022 */ SHORT m_nSizeY;
};

#endif /* C2DARRAY_H_ */
