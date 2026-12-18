// CStringArray::SetAtGrow out of line: the vanilla binary keeps it a real
// call (exe 0x7FBB6A, MFC array_s.cpp), so callers' Add/SetAtGrow stay one
// call in the emulated call stream (cases c5842c0, c768840, c768d50).
#include "mfc_array.h"

void CStringArray::SetAtGrow(int index, const CString& value)
{
    CArray<CString, const CString&>::SetAtGrow(index, value);
}
