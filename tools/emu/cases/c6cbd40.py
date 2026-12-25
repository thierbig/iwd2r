"""0x6CBD40 CGameAnimationTypeCharacter::GetAnimationPalette(this, BYTE range),
__thiscall ret 4.

Range 0 is the character palette when m_falseColor is set (0x6CBD87-0x6CBD91),
0x10/0x20/0x30 the weapon, shield and helmet palettes when their cell exists
(the helmet also needs m_bEquipHelmet).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x6CBD40, 'CGameAnimationTypeCharacter', ('assert',),
               name='GetAnimationPalette', sig='UAEPAVCVidPalette@@E@Z',
               this_size=0x3500)
CELLS = {'m_currentVidCell': 0x414, 'm_falseColor': 0x1438,
         'm_currentVidCellWeapon': 0x886, 'm_currentVidCellShield': 0xC1E,
         'm_bEquipHelmet': 0x1430, 'm_currentVidCellHelmet': 0xFB6}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, a = blk_alloc(0x3500), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3500, [('range', a, 4, 'val')])
    m.set_arg('range', 0, struct.pack('<I', inp['range']))
    off = {k: v for k, v in CELLS.items()}
    if side == 'ours':
        import layout
        from pathlib import Path
        our = layout.our_offsets(Path(pe.path).with_suffix('.pdb'), 'CGameAnimationTypeCharacter')
        assert all(our[k][0] == v for k, v in CELLS.items()), 'layout moved'
    for k in inp['set']:
        m.set_this(off[k], struct.pack('<I', 1))
    m.add_stub(dict(name='UtilAssert', kind='code', addr=addrs['UtilAssert_' + side],
                    conv='cdecl', nargs=4, pop=0, arg_masks=[0, 0, 0, 0], default={'ret': 0}))
    return m


SETS = {f'set-{r:02x}-{"all" if s else "none"}': dict(range=r, set=s)
        for r in (0, 0x10, 0x20, 0x30) for s in ((), tuple(CELLS))}
SETS['set-00-plain'] = dict(range=0, set=('m_currentVidCell',))
SETS['set-30-no-helmet'] = dict(range=0x30, set=('m_bEquipHelmet',))
