"""0x452C50 CInfButtonArray::SetSelectedButton(this, INT) -- record which
toolbar button is selected.

Evidence docs/evidence/452C50.md: `mov eax,[esp+4]; mov
[ecx+0x197E],eax; ret 4` -- dword store of the argument into
m_nSelectedButton (/* 197E */, src/CInfButtonArray.h:88); no clamping,
no side effects.  Ours (src/CInfButtonArray.cpp) is the identical store,
but our compiled class drifts 0x2E below the annotations (the header
declares 0x34 fewer bytes than the exe before field_16E4; our codegen
stores at this+0x1950).  That makes this an EQUAL(layout) row -- same
semantics, drifted byte offset -- IF field_map uses our real layout.
Our PDB carries two full CInfButtonArray definitions (stale-TU
duplicate: 0x5941 sizeof 6616 with the flag at 0x1984, 0x1C1EB sizeof
6564 with it at 0x1950), and the default first-wins pick takes the
stale one; 'pdb_sizeof' 6564 selects the record that matches the
linked codegen.  Sets drive the argument with 0, a real button index,
the -1 "no selection" sentinel, and INT_MAX to pin the full-width
unclamped store.
"""

import struct

CASE = {
    'name': 'CInfButtonArray::SetSelectedButton',
    'short': 'InfButtonArray::SetSelectedButton',
    'exe': 0x452C50,
    'ours': '?SetSelectedButton@CInfButtonArray@@QAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CInfButtonArray',
    'this_size': 0x1990,
    'members': ('m_nSelectedButton',),
    'field_mapped': True,
    'pdb_sizeof': 6564,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1990)
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1990,
                [('nSelectedButton', a0, 4, 'val')])
    m.set_arg('nSelectedButton', 0, struct.pack('<i', inp['nSelectedButton']))
    return m


SETS = {
    'set1-zero':    dict(nSelectedButton=0),
    'set2-index':   dict(nSelectedButton=3),
    'set3-neg-one': dict(nSelectedButton=-1),
    'set4-int-max': dict(nSelectedButton=0x7FFFFFFF),
}
