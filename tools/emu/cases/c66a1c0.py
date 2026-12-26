"""0x66A1C0 CScreenSpellbook::SetClassIndex, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 19
basic blocks of the original.
No set reaches the assertion at 0x66A201.
"""
import world

CASE = world.case(0x66A1C0, 258, 'CScreenSpellbook', 'CScreenSpellbook::SetClassIndex')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 18},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
