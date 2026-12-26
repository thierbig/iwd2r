"""0x60A5C0 CScreenCreateChar::ResetArcaneSpellsPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 47 of the 56
basic blocks of the original.
"""
import world

CASE = world.case(0x60A5C0, 855, 'CScreenCreateChar', 'CScreenCreateChar::ResetArcaneSpellsPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
