"""0x690EB0 CScreenWorld::StopContainer, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 31 of the 36
basic blocks of the original.
No set reaches the assertion at 0x690F4F. No set reaches 0x690FC1
(CResRef::CResRef), 0x690FCF.
"""
import world

CASE = world.case(0x690EB0, 432, 'CScreenWorld', 'CScreenWorld::StopContainer')

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 10},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 4},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
