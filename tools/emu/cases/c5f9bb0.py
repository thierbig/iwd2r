"""0x5F9BB0 CScreenConnection::CScreenConnection, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 100 of the 100
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5F9BB0, 3319, 'CScreenConnection', 'CScreenConnection::CScreenConnection')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
