"""0x66A040 CScreenSpellbook::OnPortraitLClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 19
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x66A040, 191, 'CScreenSpellbook', 'CScreenSpellbook::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
