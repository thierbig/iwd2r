"""0x6018E0 CScreenConnection::AutoStartConnect, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 22 of the 22
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6018E0, 455, 'CScreenConnection', 'CScreenConnection::AutoStartConnect')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 14},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
