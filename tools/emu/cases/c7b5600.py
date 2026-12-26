"""0x7B5600 CKeyInfo::CKeyInfo, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x7B5600, 64, 'CKeyInfo', 'CKeyInfo::CKeyInfo')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
