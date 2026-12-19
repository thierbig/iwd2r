"""0x6A1E80 CGameAnimationType::SetNeckOffsets(this, 16 x SHORT)

Exe 0x6A1E80-0x6A1F12 (ret 0x40): sixteen 16-bit stores from the 16 stack
arguments into m_neckOffsets[0..7] at this+0x22..+0x40 in declaration order
(pairs x,y per entry, each argument read as a WORD, ret 0x40).  No reads of
this besides the writes and no calls.

Ours (src/CGameAnimationType.cpp:434) writes the same 8 pairs; the packed
CGameAnimationType layout pins m_neckOffsets at +0x22 both sides.  The this
block is poisoned 0xCC so the 32-byte table overwrite is the whole observed
state; args carry distinct values including negative and extreme SHORTs.
Returns 'void'.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::SetNeckOffsets',
    'short': 'AnimType::SetNeckOffsets',
    'exe': 0x6A1E80,
    'ours': 'CGameAnimationType::SetNeckOffsets',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

NAMES = ('Sx', 'Sy', 'SWx', 'SWy', 'Wx', 'Wy', 'NWx', 'NWy',
         'Nx', 'Ny', 'NEx', 'NEy', 'Ex', 'Ey', 'SEx', 'SEy')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    blocks = [(n, blk_alloc(4), 4, 'val') for n in NAMES]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                blocks)
    m.uc.mem_write(this, b'\xCC' * CASE['this_size'])
    for n, val in zip(NAMES, inp['vals']):
        m.set_arg(n, 0, struct.pack('<i', val))
    return m


SETS = {
    'ascending': dict(vals=[(i + 1) * 0x101 for i in range(16)]),
    'negative': dict(vals=[-1, -2, -3, -4, -0x7FFF, -0x8000, 0x7FFF, 0,
                           0x1234, -0x1234, 0x0100, 0xFF00, 2, 3, 4, 5]),
    'extremes': dict(vals=[0x7FFF, -0x8000, -1, 0, 1, 0x7FFE, -0x7FFF, 0x1234,
                           -0x4321, 0x55AA, -0x55AA, 0x1111, 0x2222, 0x3333,
                           0x4444, 0x5555]),
}
