"""0x6702C0 CScreenStart::sub_6702C0, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 12
basic blocks of the original.
No set reaches 0x670316.
"""
import world

CASE = world.case(0x6702C0, 143, 'CScreenStart', 'CScreenStart::sub_6702C0')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 1, 'set': {'DismissPopup#0.ret': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
