"""0x548F30 CSearchBitmap::RemoveDoor(const CPoint*, short nPoints),
differential emu.

62 bytes, no calls: one read-modify-write per point -- index =
[eax+4] (CPoint::y) * [ecx+0xE6] (m_GridSquareDimensions.cx) +
[ecx+0xBA] (m_pDynamicCost) + [eax] (CPoint::x), `mov bl, [edx+edi];
and bl, 0x7e; mov [edx], bl` (0x548F46-64); nPoints is tested as a
word (`test si, si`, 0x548F35) and 0 skips the loop; ret 8.  Ours
(src/CSearchBitmap.cpp RemoveDoor) is the same shape:
m_pDynamicCost[cx*y + x] &= ~0x81.

Fixture: same shape as c548ee0.py (AddDoor) -- this = the 0xF4-byte
CSearchBitmap (exe offsets frozen 0xBA / 0xE6, ours resolved from the
build PDB via layout), cost buffer a 0x140-byte preseeded heap block
(cx = 0x20 -> indices y*32+x), CPoint array pushed by address ('ref'),
nPoints a plain val cell.  Sets pin: a door cell 0x81 -> 0x00, 0xFF ->
0x7E (bits 0/7 survive), an already-clear cell stays 0x00, a
four-point walk across rows 0/2/9 with mixed initials, nPoints == 0
(no write at all).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CSearchBitmap::RemoveDoor',
    'short': 'RemoveDoor(const CPoint*, short)',
    'exe': 0x548F30,
    'ours': ('map', '?RemoveDoor@CSearchBitmap@@QAEXPAVCPoint@@G@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost', 'm_GridSquareDimensions'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

CX = 0x20                 # m_GridSquareDimensions.cx planted both sides
COST_BYTES = 0x140        # 32 * 10 grid rows
MAX_POINTS = 4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cg = layout.our_offsets(pdb, 'CSearchBitmap')
        cost_off = cg['m_pDynamicCost'][0]
        cx_off = layout.nested_offset(
            pdb, 'CSearchBitmap', ('m_GridSquareDimensions', 'cx'))
    else:
        cost_off, cx_off = 0xBA, 0xE6   # exe-frozen, cited in the docstring

    this = blk_alloc(CASE['this_size'])
    cost = blk_alloc(COST_BYTES)
    pts = blk_alloc(8 * MAX_POINTS)
    np_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pts', pts, 8 * MAX_POINTS, 'ref'),
                 ('np', np_cell, 4, 'val')])
    m.uc.mem_write(this + cost_off, struct.pack('<I', cost))
    m.uc.mem_write(this + cx_off, struct.pack('<i', CX))

    buf = bytearray(COST_BYTES)
    for idx, val in inp.get('bytes', ()):
        buf[idx] = val
    m.uc.mem_write(cost, bytes(buf))

    for i, (x, y) in enumerate(inp['pts']):
        m.uc.mem_write(pts + i * 8, struct.pack('<ii', x, y))
    m.uc.mem_write(np_cell, struct.pack('<i', inp['np']))
    return m


def _idx(x, y):
    return y * CX + x


P2 = [(1, 2)]            # -> 65
P4 = [(1, 2), (17, 2), (31, 9), (0, 0)]   # -> 65, 81, 319, 0

SETS = {
    # door cell 0x81 -> 0x00 (both door bits cleared)
    'rd-clear-81': dict(pts=P2, np=1, bytes=[(_idx(1, 2), 0x81)]),
    # 0xFF -> 0x7E: bits 0 and 7 survive the mask
    'rd-ff-to-7e': dict(pts=P2, np=1, bytes=[(_idx(1, 2), 0xFF)]),
    # already-clear cell: 0x00 -> 0x00 (still one byte write)
    'rd-already-clear': dict(pts=P2, np=1, bytes=[(_idx(1, 2), 0x00)]),
    # four points across rows 0/2/9 with mixed initials
    'rd-multi-rows': dict(pts=P4, np=4,
                          bytes=[(_idx(1, 2), 0x81), (_idx(17, 2), 0xFF),
                                 (_idx(31, 9), 0x3F), (_idx(0, 0), 0x00)]),
    # nPoints == 0: loop skipped, no write anywhere
    'rd-npoints-zero': dict(pts=P2, np=0, bytes=[(_idx(1, 2), 0x81)]),
}
