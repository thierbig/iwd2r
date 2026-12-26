"""0x6103A0 CScreenCreateChar::UpdateHelp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 15
basic blocks of the original.
No set reaches the assertions at 0x6103F4, 0x610421.
"""
import world

CASE = world.case(0x6103A0, 263, 'CScreenCreateChar', 'CScreenCreateChar::UpdateHelp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
