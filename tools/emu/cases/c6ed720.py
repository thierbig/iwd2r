"""0x6ED720 CGameAnimationTypeMonsterIcewindNew::GetAnimationPalette(this, BYTE range),
__thiscall ret 4.

Range 0 is the character palette (0x6ED763), the other known ranges NULL.
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x6ED720, 'CGameAnimationTypeMonsterIcewindNew', ('assert',),
               name='GetAnimationPalette', sig='UAEPAVCVidPalette@@E@Z',
               this_size=0x3500)
CELLS = {'m_currentVidCell': 0x402}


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
        our = layout.our_offsets(Path(pe.path).with_suffix('.pdb'), 'CGameAnimationTypeMonsterIcewindNew')
        assert all(our[k][0] == v for k, v in CELLS.items()), 'layout moved'
    for k in inp['set']:
        m.set_this(off[k], struct.pack('<I', 1))
    m.add_stub(dict(name='UtilAssert', kind='code', addr=addrs['UtilAssert_' + side],
                    conv='cdecl', nargs=4, pop=0, arg_masks=[0, 0, 0, 0], default={'ret': 0}))
    return m


SETS = {f'set-{r:02x}-{"all" if s else "none"}': dict(range=r, set=s)
        for r in (0, 0x10, 0x20, 0x30) for s in ((), tuple(CELLS))}
