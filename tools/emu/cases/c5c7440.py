"""0x5C7440 CInfGame::PutBackItem, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 40 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x5C7440, 619, 'CInfGame', 'CInfGame::PutBackItem')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5, 'set': {'GetShare#0.out2.m_equipment.m_items[24]': 0}},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
