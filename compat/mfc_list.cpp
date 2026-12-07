// CPtrList::AddTail out of line: the vanilla binary keeps it a real
// call (exe 0x7FBE4E, node allocated inside) -- the header's inline
// CList::AddTail would inline the link into every caller and break the
// emulated call stream (case c46d7e0).
#include "mfc_list.h"

POSITION CPtrList::AddTail(void* newElement)
{
    return CList<void*, void*>::AddTail(newElement);
}

void CPtrList::AddTail(CPtrList* pNewList)
{
    CList<void*, void*>::AddTail(pNewList);
}
