"""0x4EDAB0 CtrlAltDelete_SetChapter, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x4EDAB0, 492, None, 'CtrlAltDelete_SetChapter')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
