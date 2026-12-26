"""0x712430 CGameSpriteEquipment::ClearMarshal, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x712430, 142, 'CGameSpriteEquipment', 'CGameSpriteEquipment::ClearMarshal')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0, 'set': {'this.m_items[3]': 0}},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
