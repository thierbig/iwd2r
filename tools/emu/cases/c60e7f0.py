"""0x60E7F0 CScreenCreateChar::UpdateAbilitiesPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 56 of the 58
basic blocks of the original.
No set reaches the assertion at 0x60EB27.
"""
import world

CASE = world.case(0x60E7F0, 870, 'CScreenCreateChar', 'CScreenCreateChar::UpdateAbilitiesPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 16},
    'draw-6': {'seed': 26},
    'draw-7': {'seed': 3},
    'draw-8': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
