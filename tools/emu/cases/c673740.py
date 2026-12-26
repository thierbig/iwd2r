"""0x673740 CScreenStore::sub_673740, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 27 of the 32
basic blocks of the original.
"""
import world

CASE = world.case(0x673740, 490, 'CScreenStore', 'CScreenStore::sub_673740')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
