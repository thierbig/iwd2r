"""0x5AFE60 CInfGame::ExtendedDayNightAreaActive(this), __thiscall.

TRUE when one of the twelve loaded areas has bit 0x40 in its type (WORD at
+0x40 of the area); an empty slot is skipped (0x5AFE70 test eax,eax; je).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x5AFE60, 'CInfGame', name='ExtendedDayNightAreaActive', sig='QAEEXZ',
               returns='u8', this_size=0x4C00)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x4C00)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x4C00, [])
    areas, kind = fx.game_offset(pe, side, 0x37E2, 'm_gameAreas'), 0x40
    if side == 'ours':
        import layout
        from pathlib import Path
        kind = layout.nested_offset(Path(pe.path).with_suffix('.pdb'), 'CGameArea',
                                    ('m_header', 'm_areaType'))
    for k, v in inp['areas'].items():
        area = m._bump(0x200)
        m.uc.mem_write(area + kind, struct.pack('<H', v))
        m.set_this(areas + 4 * k, struct.pack('<I', area))
    return m


SETS = {
    'set1-none-loaded': dict(areas={}),
    'set2-first': dict(areas={0: 0x40}),
    'set3-hole-then-yes': dict(areas={0: 0x01, 5: 0x41}),
    'set4-last': dict(areas={11: 0xFF}),
    'set5-all-no': dict(areas={k: 0xFFBF for k in range(12)}),
}
