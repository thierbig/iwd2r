"""0x6380E0 CScreenKeymaps::CScreenKeymaps, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 99 of the 99
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6380E0, 3171, 'CScreenKeymaps', 'CScreenKeymaps::CScreenKeymaps')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
