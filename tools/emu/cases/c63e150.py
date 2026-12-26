"""0x63E150 CScreenLoad::sub_63E150, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 17 of the 21
basic blocks of the original.
No set reaches the assertions at 0x63E1F0, 0x63E232.
"""
import world

CASE = world.case(0x63E150, 358, 'CScreenLoad', 'CScreenLoad::sub_63E150')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
