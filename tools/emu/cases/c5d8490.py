"""0x5D8490 CScreenCharacter::ResetClassPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5D8490, 213, 'CScreenCharacter', 'CScreenCharacter::ResetClassPanel')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 6, 'set': {'this.m_nClass': 6}},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
