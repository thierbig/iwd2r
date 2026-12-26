"""0x7C2640 CImm::OnComposition, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x7C2640, 62, 'CImm', 'CImm::OnComposition')

SETS = {
    'draw-0': {'seed': 1, 'set': {'arg2': 6160}},
    'draw-1': {'seed': 5, 'set': {'arg2': 8}},
    'draw-2': {'seed': 3, 'set': {'arg2': 2048}},
    'draw-3': {'seed': 4, 'set': {'arg2': 2048}},
    'draw-4': {'seed': 7, 'set': {'arg2': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
