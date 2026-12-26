"""0x6697B0 CScreenSpellbook::OnRButtonDown, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6697B0, 62, 'CScreenSpellbook', 'CScreenSpellbook::OnRButtonDown')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
