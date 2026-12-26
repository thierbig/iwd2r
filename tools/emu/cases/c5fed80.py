"""0x5FED80 CScreenConnection::EnableMainPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
No set reaches the assertion at 0x5FED98.
"""
import world

CASE = world.case(0x5FED80, 207, 'CScreenConnection', 'CScreenConnection::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
