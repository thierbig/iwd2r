"""0x6416A0 CScreenMap::EnableMainPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 23 of the 29
basic blocks of the original.
No set reaches the assertions at 0x6416D7, 0x6416F3, 0x641713.
"""
import world

CASE = world.case(0x6416A0, 337, 'CScreenMap', 'CScreenMap::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
