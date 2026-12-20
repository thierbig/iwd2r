"""0x548F70 CSearchBitmap::CanToggleDoor(const CPoint*, short nPoints)
-> BOOL, differential emu.

81 bytes, no calls: walks the points -- index = [edi+eax*8+4]
(CPoint::y) * [ecx+0xE6] (m_GridSquareDimensions.cx) + [edi+eax*8]
(CPoint::x) into the buffer at [ecx+0xBA] (m_pDynamicCost) --
`test byte ptr [ecx+ebp], 0x7e` and any nonzero result returns FALSE
via xor al, al (0x548FA3 / 0x548FBB); the word loop counter (`inc
edx; cmp dx, bx`, 0x548FA9-FAD) running out -- and nPoints == 0
(`test bx, bx`, 0x548F7A) -- falls through to mov al, 1.  Ours
(src/CSearchBitmap.cpp CanToggleDoor) is the same shape: FALSE if any
m_pDynamicCost[cx*y + x] & 0x7E, else TRUE.

Fixture: same shape as c548ee0.py (AddDoor) -- this = the 0xF4-byte
CSearchBitmap (exe offsets frozen 0xBA / 0xE6, ours resolved from the
build PDB via layout), cost buffer a 0x140-byte preseeded heap block
(cx = 0x20 -> indices y*32+x), CPoint array pushed by address ('ref'),
nPoints a plain val cell.  Sets pin: all-clear -> TRUE, a masked bit
at the SECOND and at the FOURTH point (wrong point addressing would
return TRUE), all-0x81 -> TRUE (bits 0/7 exempt), 0x7E -> FALSE
(mask fully set), 0x80 -> TRUE, nPoints == 0 -> TRUE.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CSearchBitmap::CanToggleDoor',
    'short': 'CanToggleDoor(const CPoint*, short) -> BOOL',
    'exe': 0x548F70,
    'ours': ('map', '?CanToggleDoor@CSearchBitmap@@QAEEPBVCPoint@@G@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost', 'm_GridSquareDimensions'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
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


P4 = [(1, 2), (17, 2), (31, 9), (0, 0)]   # -> 65, 81, 319, 0

SETS = {
    # all four cells clear -> TRUE
    'ctd-true-clear': dict(pts=P4, np=4, bytes=[(_idx(1, 2), 0x00)]),
    # door-transparency bit at the SECOND point -> FALSE
    'ctd-false-second': dict(pts=P4, np=4, bytes=[(_idx(17, 2), 0x02)]),
    # top mask bit at the FOURTH point (row 9) -> FALSE
    'ctd-false-fourth': dict(pts=P4, np=4, bytes=[(_idx(0, 0), 0x40)]),
    # all cells 0x81 (door added): bits 0/7 exempt -> TRUE
    'ctd-true-81': dict(pts=P4, np=4,
                        bytes=[(_idx(1, 2), 0x81), (_idx(17, 2), 0x81),
                               (_idx(31, 9), 0x81), (_idx(0, 0), 0x81)]),
    # mask fully set at the first point -> FALSE
    'ctd-false-7e': dict(pts=P4, np=4, bytes=[(_idx(1, 2), 0x7E)]),
    # only bit 7 set -> TRUE
    'ctd-true-80': dict(pts=P4, np=4, bytes=[(_idx(1, 2), 0x80)]),
    # nPoints == 0: nothing tested -> TRUE
    'ctd-npoints-zero': dict(pts=P4, np=0, bytes=[(_idx(1, 2), 0x7E)]),
}
