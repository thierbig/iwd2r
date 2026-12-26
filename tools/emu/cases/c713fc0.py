"""0x713FC0 CGameSpriteEquipment::GetUsedSlotsCount, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x713FC0, 31, 'CGameSpriteEquipment', 'CGameSpriteEquipment::GetUsedSlotsCount')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_items[27]': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
