"""0x66BBE0 CScreenSpellbook::OnRestButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 14
basic blocks of the original.
No set reaches the assertion at 0x66BC36.
"""
import world

CASE = world.case(0x66BBE0, 268, 'CScreenSpellbook', 'CScreenSpellbook::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
