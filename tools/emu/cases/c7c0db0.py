"""0x7C0DB0 CVidPoly::CVidPoly() [thiscall ctor].

Six dword stores, no calls, no vtable (CVidPoly has no virtuals):
field_0 0, m_pVertices(4) NULL, m_pActiveEdges(0x10) NULL, m_pEdgeTable(0xC)
NULL, m_nVertices(8) -1, m_pDrawHLineFunction(0x14) = &CVidPoly::DrawHLine16
(vanilla order per the decompile; ours src/CVidPoly.cpp:34 writes the same
fields in the same order).  The span-function member is an own-image pointer
on each side -- vptr_norm zeroes it, so the comparison asks "was the fn
pointer stored at +0x14", not which address.

Returns 'ptr' -- both ctors hand `this` back in EAX.
"""

CASE = {
    'name': 'CVidPoly::CVidPoly',
    'short': 'VidPoly::ctor',
    'exe': 0x7C0DB0,
    'ours': 'CVidPoly::CVidPoly',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x18, [])


SETS = {
    # no inputs, no arms: the six stores are the whole contract
    'set1-ctor': dict(),
}
