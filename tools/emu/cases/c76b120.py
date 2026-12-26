"""Differential case for CVisibilityMap::PointToTile (exe 0x76B120).

exe shape (listing, thiscall ret 4, SHORT in ax):
  SY = byte [0x84EDD7], SX = byte [0x84EDD6] (SQUARE_SIZE* statics)
  width = word [this+6] (m_nWidth)
  ecx = (pos.y / SY) * width;  eax = pos.x / SX;  ax = ecx + eax

Ours (src/CVisibility.cpp:1480) is the same sum with the x division
written first (a/b + w*(c/d) is commutative).  The exe folds the SQUARE
SIZE statics into byte loads from .data; ours reads its own .data copies,
so a wrong constant would show as a ret DIFF on every non-trivial set.
Division is signed (idiv / cdq) in both - the negative sets pin the
truncate-toward-zero semantics, and the far set pins the SHORT
truncation (exe mov ax,cx vs ours static_cast<SHORT>).

Fixture notes:
- this = 0x5C-byte CVisibilityMap, m_nWidth seeded via the build PDB
  offset (exe +0x6); pos passed as an 8-byte CPoint ref arg block.
- no calls, no stubs.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVisibilityMap::PointToTile',
    'short': 'CVisibilityMap::PointToTile',
    'exe': 0x76B120,
    'ours': ('map', '?PointToTile@CVisibilityMap@@QAEFABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x5C,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CVisibilityMap')
        width_off = offs['m_nWidth'][0]
    else:
        width_off = 0x6

    this = blk_alloc(CASE['this_size'])
    pt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pos', pt, 8, 'ref')])
    m.uc.mem_write(pt, struct.pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(this + width_off, struct.pack('<h', inp['width']))
    return m


def _s(name, x, y, width=10):
    return {'name': name, 'x': x, 'y': y, 'width': width}


SETS = {
    # origin: 0/SX + w * (0/SY) = 0
    'pt-origin': _s('origin', 0, 0),
    # plain in-tile: (35, 70) w=10 -> 1 + 10*2 = 21
    'pt-in-tile': _s('mid', 35, 70),
    # tile boundary left/top edge: (32, 32) -> 1 + 10*1 = 11
    'pt-edge': _s('edge', 32, 32),
    # negatives: -1/32 = 0 (trunc toward 0), -33/32 = -2
    'pt-neg-small': _s('negsmall', -1, -1),
    'pt-neg-cross': _s('negcross', -33, -33),
    # SHORT truncation: (2097152, 0) -> 65536 + 0 -> ax wraps to 0
    'pt-short-wrap': _s('wrap', 2097152, 0, width=10),
    # width 0: pure x quotient
    'pt-width-0': _s('w0', 70, 0, width=0),
}
