"""0x422C50 CBaldurChitin::FontRectOutline(this) -- the outline-font flag.

Evidence + exe disasm: `mov eax,[ecx+0x499e]; ret` -- dword read of
m_bFontRectOutline (/* 499E */, src/CBaldurChitin.h:189).  Ours
(src/CBaldurChitin.cpp) is the same getter but our compiled class sits
0x3DA below the annotations (our disasm: mov eax,[ecx+0x45c4]
@0x48E3B0), so the flag is seeded through ctx['off'][side] -- pure
read, field_mapped stays off, no other state.  Our PDB carries two
full CBaldurChitin records (stale-TU duplicates: 0x5CA8 sizeof 19328
with the flag at 0x45D8 -- wrong; 0x1C1EE sizeof 19304 with it at
0x45C4 -- matches the linked codegen), and first-wins picks the stale
one, so 'pdb_sizeof' 19304 selects the right record.  this_size is
the exe max annotation (+4); the drift means our side only needs
0x45C8 but the shared this block must cover the exe's 0x49A2.  Sets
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
    'pdb_sizeof': 19304,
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
