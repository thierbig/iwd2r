"""0x4D46D0 CUIManager::ForceToolTip() -> void.

Exe: [ecx+0x76] = 1, then [ecx+0x1c] = the tooltip delay read through
g_pBaldurChitin [0x8cf6dc] -> +0x1c54 (m_pObjectGame) -> +0x442a
(m_cOptions.m_nTooltips).

Both stores land in the compared object; the option is planted at each side's
own offsets and everything around it is 0xEE.
"""

import struct

CASE = {
    'name': 'CUIManager::ForceToolTip',
    'short': 'ForceToolTip',
    'exe': 0x4D46D0,
    'ours': ('map', '?ForceToolTip@CUIManager@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    if side == 'ours':
        import layout
        o, pdb = layout.our_offsets, ctx['pdb']
        game_off = o(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        tip = (o(pdb, 'CInfGame')['m_cOptions'][0]
               + o(pdb, 'CGameOptions')['m_nTooltips'][0])
    else:
        game_off, tip = 0x1C54, 0x442A
    chitin = blk_alloc(game_off + 4)
    game = blk_alloc(tip + 4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100, [])
    m.uc.mem_write(this, b'\xEE' * 0x100)
    m.uc.mem_write(game, b'\xEE' * tip + struct.pack('<i', inp['tooltips']))
    m.uc.mem_write(chitin, b'\xEE' * game_off + struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    return m


SETS = {
    'default': {'tooltips': 60},
    'off': {'tooltips': 0},
    'never': {'tooltips': -1},
}
