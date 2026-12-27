"""0x6CBD40 CGameAnimationTypeCharacter::GetAnimationPalette, in a made-up world (tools/emu/world.py).

10 sets (7 draws plus three steered palette arms); they reach 15 of the
17 basic blocks of the original.  weapon/shield/helmet pin a non-NULL
m_currentVidCellWeapon/Shield/Helmet (plus m_bEquipHelmet for the helmet)
so the three palette-return arms fire (0x6cbda5 lea [esi+0xbf6],
0x6cbdb9 lea [esi+0xf8e], 0x6cbdd7 lea [esi+0x1400]) that no draw ever
reached with its drawn vidcells.  The two missed (0x6cbd84, 0x6cbdf7)
are the add esp,0x10 tails after the noreturn asserts at 0x6cbd7f and
0x6cbdf2, executed only by fall-through from the call return.
"""
import world

CASE = world.case(0x6CBD40, 192, 'CGameAnimationTypeCharacter', 'CGameAnimationTypeCharacter::GetAnimationPalette', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 2, 'set': {'this.m_currentVidCell': 0}},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 11},
    # range 0x10/0x20/0x30 with the vidcell present -> the palette return
    'weapon': {'seed': 2, 'set': {'arg0': 0x10, 'this.m_currentVidCellWeapon': 1}},
    'shield': {'seed': 2, 'set': {'arg0': 0x20, 'this.m_currentVidCellShield': 1}},
    'helmet': {'seed': 2, 'set': {'arg0': 0x30, 'this.m_bEquipHelmet': 1,
                                  'this.m_currentVidCellHelmet': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
