"""0x6906F0 CScreenWorld::SetCurrentXP, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
Every block is reached.

Left out: the freeing of a member list that the stand-in answers as a number.
"""
import world

CASE = world.case(0x6906F0, 225, 'CScreenWorld', 'CScreenWorld::SetCurrentXP')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
