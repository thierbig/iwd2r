"""0x7625F0 CGameSprite::XEquipItem, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 23 of the 23
basic blocks of the original.
"""
import world

CASE = world.case(0x7625F0, 334, 'CGameSprite', 'CGameSprite::XEquipItem')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 4, 'set': {'this.m_equipment.m_items[37]': 0}},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 21},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
