"""0x737910 CGameSprite::sub_737910, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x737910, 120, 'CGameSprite', 'CGameSprite::sub_737910')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 21, 'set': {'this.m_equipment.m_selectedWeapon': 43}},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
