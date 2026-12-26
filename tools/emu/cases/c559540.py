"""0x559540 CWorldMap::GetAreaPosition(CWorldMapArea* pArea) -> CSize
(sret) -- area position scaled by the HD doubling factor (evidence
docs/evidence/559540.md; listing /tmp/task204/a559540.txt).

exe shape (this in ecx, stack args: sret CSize* [entry +4], pArea
[entry +8]; ret 8):
  pArea = [esp+8]; CSize{ m_mapLocationX [pArea+0x38] * factor,
  m_mapLocationY [pArea+0x3c] * factor } -> sret; eax = sret ptr.
  factor = ([g_pBaldurChitin 0x8cf6dc] -> [chitin+0x4a28] != 0) + 1
  (test/setne/inc/and -> 1 or 2) -- same shape GetMapSize 0x5594D0
  proved (committed case c5594d0).

Ours (src/CWorldMap.cpp:305) is the same expression; the pArea member
offsets and ours' HD marker offset come from the live PDB (asserted
equal to the exe literals 0x38/0x3c/0x4a28).

Fixture: chitin blk planted at the per-side global; HD marker dword at
exe chitin+0x4a28 / ours chitin+PDB offset; one 0xF0 CWorldMapArea arg
blob (read-only) with the two location dwords.  The sret cell is the
compared payload (kept arg-lane writes); both sides return its
address.  No stubs.

SETS cover: HD off (factor 1, pass-through), HD on (factor 2), zero
position, large positions (no truncation, HD on).
"""

import struct
from pathlib import Path

EXE_CHITIN = 0x8CF6DC        # mov eax,[0x8cf6dc]
EXE_HD_MARKER = 0x4A28       # mov edx,[eax+0x4a28]
EXE_X = 0x38                 # m_mapLocationX
EXE_Y = 0x3C                 # m_mapLocationY
AREA_SIZE = 0xF0             # sizeof(CWorldMapArea)

CASE = {
    'name': 'CWorldMap::GetAreaPosition',
    'short': 'CWorldMap::GetAreaPosition',
    'exe': 0x559540,
    'ours': ('map', '?GetAreaPosition@CWorldMap@@QAE?AVCSize@@PAVCWorldMapArea@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'ptr',
}


def w32(uc, a, *dw):
    uc.mem_write(a, struct.pack('<' + 'I' * len(dw), *dw))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sret_b = blk_alloc(8)
    parea = blk_alloc(AREA_SIZE)
    chitin = blk_alloc(0x5000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', sret_b, 8, 'ref'), ('pArea', parea, AREA_SIZE, 'ref')])
    uc = m.uc

    # per-side chitin seam + HD marker (exe frozen 0x4a28; ours live
    # CBaldurChitin.field_4A28 PDB offset)
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        hdm = EXE_HD_MARKER
        xoff, yoff = EXE_X, EXE_Y
    else:
        import layout
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        hdm = ch['field_4A28'][0]
        ar = layout.our_offsets(pdb, 'CWorldMapArea')
        xoff, yoff = ar['m_mapLocationX'][0], ar['m_mapLocationY'][0]
        assert (xoff, yoff) == (EXE_X, EXE_Y), (xoff, yoff)
    w32(uc, chitin + hdm, inp['hd'])
    w32(uc, parea + xoff, inp['pos'][0])
    w32(uc, parea + yoff, inp['pos'][1])
    return m


SETS = {
    # HD off: factor 1, position passes through
    'hd-off': dict(hd=0, pos=(0x140, 0xF0)),
    # HD on: factor 2 on both axes
    'hd-on': dict(hd=0x1234, pos=(0x140, 0xF0)),
    # zero position, HD on
    'zero': dict(hd=0x1234, pos=(0, 0)),
    # large positions, HD on: no truncation
    'pos-big': dict(hd=0x1, pos=(0x123456, 0x789A)),
}
