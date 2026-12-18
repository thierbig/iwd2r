// CStringArray::SetAtGrow and CDWordArray::SetAtGrow out of line: the
// vanilla binary keeps them real calls (exe 0x7FBB6A, MFC array_s.cpp;
// exe 0x7FB967, MFC array_d.cpp), so callers' Add/SetAtGrow stay one call
// in the emulated call stream (cases c5842c0, c768840, c768d50, c5840e0).
#include "mfc_array.h"

void CStringArray::SetAtGrow(int index, const CString& value)
{
    CArray<CString, const CString&>::SetAtGrow(index, value);
}

void CDWordArray::SetAtGrow(int index, DWORD value)
{
    CArray<DWORD, DWORD>::SetAtGrow(index, value);
}
