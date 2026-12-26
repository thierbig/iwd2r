"""0x693410 CScreenWorld::StartMapWorldMultiplayerHost, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches the assertion at 0x693450.
"""
import world

CASE = world.case(0x693410, 138, 'CScreenWorld', 'CScreenWorld::StartMapWorldMultiplayerHost')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
