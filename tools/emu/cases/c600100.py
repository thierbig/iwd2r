"""0x600100 CScreenConnection::ResetSerialPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
Every block is reached.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-1, draw-2 differ.
"""
import world

CASE = world.case(0x600100, 165, 'CScreenConnection', 'CScreenConnection::ResetSerialPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
