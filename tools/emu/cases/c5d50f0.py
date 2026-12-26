"""0x5D50F0 CScreenCharacter::ResetBiography, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 13 of the 17
basic blocks of the original.
No set reaches the assertion at 0x5D51C4. No set reaches 0x5D5114, 0x5D515A,
0x5D51DA.
"""
import world

CASE = world.case(0x5D50F0, 246, None, 'CScreenCharacter::ResetBiography')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 17},
    'draw-6': {'seed': 28},
    'draw-7': {'seed': 0, 'set': {'GetBestClass#0.ret': 6}},
    'draw-8': {'seed': 3, 'set': {'GetBestClass#0.ret': 3}},
    'draw-9': {'seed': 3, 'set': {'GetBestClass#0.ret': 2}},
    'draw-10': {'seed': 1},
    'draw-11': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
