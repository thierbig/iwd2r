"""0x5FFB90 CScreenConnection::UpdateModemPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 22 of the 26
basic blocks of the original.
No set reaches the assertions at 0x5FFBD5, 0x5FFCD4.
"""
import world

CASE = world.case(0x5FFB90, 399, 'CScreenConnection', 'CScreenConnection::UpdateModemPanel')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 609},
    'draw-2': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
