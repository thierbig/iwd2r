#include "CUnknown2.h"

// 0x7C24C0
CUnknown2::CUnknown2()
{
    field_0 = 0;
    field_4 = 0;
    field_8 = 0;
    field_28 = 0;
    field_2C = 0;
    field_30 = 0;
}

// 0x7C24F0
CUnknown2::~CUnknown2()
{
    // NOTE: Uninline.
    sub_7C25B0();
}

// 0x799C90
BOOL CUnknown2::sub_799C90()
{
    return TRUE;
}

// 0x7C25B0
void CUnknown2::sub_7C25B0()
{
    // NOTE: Deliberate platform stub. The original releases the
    // DirectSound/mixer interface objects held by field_C/field_0/field_4/
    // field_8 (virtual release slot +0x38 and deleting dtor slot +8 for the
    // list's data objects, CPtrList::RemoveAt + operator delete of the node,
    // then the three pointers' deleting dtors and nulling; 0x7C25B0-0x7C262E).
    // This port's platform layer does not model those DirectSound objects:
    // nothing in src/ ever populates the fields - only CSoundMixer::Initialize
    // (0x7AABD0/0x7AB340, the re-init path) calls this and sub_799C90, and
    // ~CUnknown2 is the only other caller - so the cleanup is intentionally
    // vacuous. If a future audio backend populates them, implement the
    // original's release loop here.
}
