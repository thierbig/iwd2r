"""0x422C50 CBaldurChitin::FontRectOutline(this) -- the outline-font flag.

Evidence + exe disasm: `mov eax,[ecx+0x499e]; ret` -- dword read of
m_bFontRectOutline (/* 499E */, src/CBaldurChitin.h:189).  Ours
(src/CBaldurChitin.cpp) is the same getter; our compiled displacement
resolves LIVE from the build PDB through ctx['off'][side] -- pure
read, field_mapped stays off, no other state.  The landing literal
0x45C4 (pdb_sizeof 19304 pin) drifted when main moved the compat
CList/CCriticalSection/CArray layouts and pinned CChitin to the exe:
the current codegen reads [ecx+0x49F0] and the pin now selects the
STALE full record (flag 0x45C4), so the pin is dropped and the
highest-index pick (c552f532a) resolves the current record -- the
c509730 rot pattern, ours-side offsets never hard-coded.  this_size
is the exe max annotation (+4), which also covers ours' 0x49F4.  Sets
drive 0, 1, and a non-boolean 2 to catch any masking difference.
"""

import struct

CASE = {
    'name': 'CBaldurChitin::FontRectOutline',
    'short': 'BaldurChitin::FontRectOutline',
    'exe': 0x422C50,
    'ours': 'CBaldurChitin::FontRectOutline',
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x4F44,        # exe max annotation 0x4F40 (+4)
    'members': ('m_bFontRectOutline',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(ctx['off'][side]['m_bFontRectOutline'],
               struct.pack('<I', inp['flag']))
    return m


SETS = {
    'set1-zero':  dict(flag=0),
    'set2-one':   dict(flag=1),
    'set3-two':   dict(flag=2),
}
