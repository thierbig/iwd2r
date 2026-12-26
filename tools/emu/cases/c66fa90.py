"""0x66FA90 CScreenStart::EnableMainPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 15 of the 17
basic blocks of the original.
No set reaches the assertion at 0x66FAA8.
"""
import world

CASE = world.case(0x66FA90, 198, 'CScreenStart', 'CScreenStart::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
