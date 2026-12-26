"""0x6931E0 CScreenWorld::StartMovieMultiplayerHost, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 23 of the 28
basic blocks of the original.
No set reaches 0x69330C, 0x69332F, 0x693353, 0x693378, 0x69338F.
"""
import world

CASE = world.case(0x6931E0, 514, 'CScreenWorld', 'CScreenWorld::StartMovieMultiplayerHost')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
