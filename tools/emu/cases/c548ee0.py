"""0x548EE0 CSearchBitmap::AddDoor(const CPoint*, short nPoints, int
bOpaque), differential emu.

81 bytes, no calls: cl = 0x80, or'd with 1 when the int arg is nonzero
(test arg3 -> 0x548EEE mov cl, 0x81); then one read-modify-write per
point -- index = [eax+4] (CPoint::y) * [esi+0xE6]
(m_GridSquareDimensions.cx) + [esi+0xBA] (m_pDynamicCost) + [eax]
(CPoint::x), `mov bl, [edx]; or bl, cl; mov [edx], bl` (0x548F04-20);
nPoints is tested as a word (`test di, di`, 0x548EF4) and 0 skips the
loop entirely; ret 0xC.  Ours (src/CSearchBitmap.cpp AddDoor) is the
same shape: doorToggle = 0x80 | (bOpaque ? 1 : 0),
m_pDynamicCost[cx*y + x] |= doorToggle.

Fixture: this = the 0xF4-byte CSearchBitmap (exe offsets frozen 0xBA /
0xE6, ours resolved from the build PDB via layout -- both verified
equal, so field_mapped stays off); the cost buffer is a 0x140-byte
preseeded heap block (cx = 0x20 -> indices y*32+x) whose pointer is
planted at this+0xBA; the CPoint array is a blk block pushed by
address ('ref') with per-set coords; nPoints and bOpaque are plain
val cells.  Sets pin: opaque/transparent toggles, OR onto a live bit,
OR onto 0xFF (stays FF), a four-point walk across rows 0/2/9,
nPoints == 0 (no write at all).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CSearchBitmap::AddDoor',
    'short': 'AddDoor(const CPoint*, short, int bOpaque)',
    'exe': 0x548EE0,
    'ours': ('map', '?AddDoor@CSearchBitmap@@QAEXPAVCPoint@@GH@Z'),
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
    bo_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pts', pts, 8 * MAX_POINTS, 'ref'),
                 ('np', np_cell, 4, 'val'),
                 ('bo', bo_cell, 4, 'val')])
    m.uc.mem_write(this + cost_off, struct.pack('<I', cost))
    m.uc.mem_write(this + cx_off, struct.pack('<i', CX))

    buf = bytearray(COST_BYTES)
    for idx, val in inp.get('bytes', ()):
        buf[idx] = val
    m.uc.mem_write(cost, bytes(buf))

    for i, (x, y) in enumerate(inp['pts']):
        m.uc.mem_write(pts + i * 8, struct.pack('<ii', x, y))
    m.uc.mem_write(np_cell, struct.pack('<i', inp['np']))
    m.uc.mem_write(bo_cell, struct.pack('<i', inp['bo']))
    return m


def _idx(x, y):
    return y * CX + x


P2 = [(1, 2)]            # -> 65
P4 = [(1, 2), (17, 2), (31, 9), (0, 0)]   # -> 65, 81, 319, 0

SETS = {
    # single point, opaque: 0x00 -> 0x81
    'ad-opaque': dict(pts=P2, np=1, bo=1, bytes=[(_idx(1, 2), 0x00)]),
    # single point, transparent: 0x00 -> 0x80
    'ad-transparent': dict(pts=P2, np=1, bo=0, bytes=[(_idx(1, 2), 0x00)]),
    # OR onto an already-set bit 0: 0x01 -> 0x81
    'ad-or-onto-01': dict(pts=P2, np=1, bo=1, bytes=[(_idx(1, 2), 0x01)]),
    # OR onto 0xFF: stays 0xFF
    'ad-or-onto-ff': dict(pts=P2, np=1, bo=1, bytes=[(_idx(1, 2), 0xFF)]),
    # four points across rows 0/2/9 (incl. x=31 edge): all -> 0x81
    'ad-multi-rows': dict(pts=P4, np=4, bo=1,
                          bytes=[(_idx(1, 2), 0x00), (_idx(17, 2), 0x00),
                                 (_idx(31, 9), 0x00), (_idx(0, 0), 0x00)]),
    # nPoints == 0: loop skipped, no write anywhere
    'ad-npoints-zero': dict(pts=P2, np=0, bo=1,
                            bytes=[(_idx(1, 2), 0x00)]),
}
