"""0x77F5C0 CResCell::GetCompressed(FRAMEENTRY*, int) -- is this frame
RLE-compressed?

exe (listing /tmp/task208/77f5c0.txt): NULL pFrame -> FALSE; nonzero
bDoubleSize -> FALSE; else tests bit31 of [pFrame+8] (FRAMEENTRY
nOffset): `cmp [ecx+8], 0x80000000`-style, returns FALSE when the bit
pattern EQUALS 0x80000000, TRUE otherwise.  ours
(src/CResCell.cpp GetCompressed) reads pFrame->nOffset via the
frameTableEntry_st type (mangle ?GetCompressed@CResCell@@QAEHPAUframe
TableEntry_st@@H@Z, verified in the build map) with the same three
gates: `if (pFrame == NULL) return FALSE; if (bDoubleSize) return
FALSE; return (pFrame->nOffset & 0x80000000) != 0x80000000;`

Fixture: this = CResCell block (the row reads no members); a
FRAMEENTRY block planted both sides with per-set nOffset (struct
HHhhI, nOffset at +8 -- ours' offset asserted against the exe's +8 via
layout.nested_offset on frameTableEntry_st); pFrame passed by value in
the arg cell (0 for the null set), bDoubleSize passed by value.  No
stubs -- the row is leaf-shaped on both sides.

Not compared: nothing withheld; all three gates driven.
Sets: gc-null, gc-double, gc-bit31set, gc-bit31clear.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCell::GetCompressed',
    'short': 'ResCell::GetCompressed',
    'exe': 0x77F5C0,
    'ours': ('map', '?GetCompressed@CResCell@@QAEHPAUframeTableEntry_st@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x82,
    'members': ('m_bParsed',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        noff = layout.nested_offset(pdb, 'frameTableEntry_st', ('nOffset',))
        assert noff == 8, f'ours FRAMEENTRY.nOffset at {noff:#x}, exe +8'
    this = blk_alloc(CASE['this_size'])
    frame = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pFrame', blk_alloc(4), 4, 'val'),
                 ('bDoubleSize', blk_alloc(4), 4, 'val')])
    m.set_arg('pFrame', 0, struct.pack('<I', frame if inp['pframe'] else 0))
    m.set_arg('bDoubleSize', 0, struct.pack('<I', inp['dbl']))
    m.uc.mem_write(frame, struct.pack('<HHhhI', 0x20, 0x20, 0x10, 0x10,
                                      inp['noffset']))
    return m


def S(noffset, dbl=0, pframe=True):
    return {'noffset': noffset, 'dbl': dbl, 'pframe': pframe}


SETS = {
    'gc-null': S(0x40, pframe=False),
    'gc-double': S(0x40, dbl=1),
    'gc-bit31set': S(0x80000000),
    'gc-bit31clear': S(0x40),
}
