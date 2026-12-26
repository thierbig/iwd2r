"""0x40DAB0 CAIResponse::CAIResponse() -- default ctor.

Exe (40dab0-listing): stores 0xFFFF into the four SHORT members this+0/2/4/6
(one `or eax,0xffffffff` feeding four `mov word [esi+k], ax` stores), then
initializes the embedded CTypedPtrList at this+8: `push 0xA; lea edi,[esi+8];
mov ecx,edi; call CPtrList::CPtrList(int) 0x7FB239` (runs REAL -- trivial
member ctor, no imports) and finally overwrites the list's vptr slot with
the derived table 0x847B90.  Empty list: head/tail NULL, count 0,
m_pNodeFree/m_pBlocks NULL, nBlockSize 10.

Ours (src/CAIResponse.cpp:8): the same four -1 member stores, then the
compiler-generated CTypedPtrList<CPtrList, CAIAction*> default-init (compat
mfc_list.h CTypedPtrList(10) -> CPtrList(10)) inlines the same seven-dword
header; the vtable store differs per side (exe derived table vs ours' compat
table) -- both are image-range and vptr_norm-normalized.

Fixture: no stubs at all (both list ctors are leaves that run for real;
any unexpected callee is a free DIFF tripwire).  this = 0x24 bytes
(4 SHORT + pad + 7-dword list header).

Sets cover: the single construction path, checked on a zeroed `this` (the
run starts with the zeroed snapshot, so every store the ctor makes is a
kept write; -1 is also the boundary value for the SHORT members).
"""

import struct

CASE = {
    'name': 'CAIResponse::CAIResponse()',
    'short': 'CAIResponse::CAIResponse',
    'exe': 0x40DAB0,
    'ours': ('map', 'CAIResponse::CAIResponse'),
    'convention': 'thiscall',
    'returns': 'void',
    'this_class': 'CAIResponse',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    return m


SETS = {
    # the only path: four -1 SHORTs + empty list header on a zeroed this
    'default': dict(),
}
