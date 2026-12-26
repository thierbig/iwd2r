"""0x691D10 CScreenWorld::HandleAmbiance, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 24
basic blocks of the original.
No set reaches 0x691E0E (CGameObjectArray::GetShare).
"""
import world

CASE = world.case(0x691D10, 356, 'CScreenWorld', 'CScreenWorld::HandleAmbiance')

SETS = {
    'draw-0': {'seed': 672},
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 0, 'set': {'this.m_boredCount': 3}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
