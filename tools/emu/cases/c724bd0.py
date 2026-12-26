"""0x724BD0 CGameSprite::AddShapeshift, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x724BD0, 106, 'CGameSprite', 'CGameSprite::AddShapeshift', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'as it was before the fix, 1': {'seed': 21},
    'as it was before the fix, 2': {'seed': 31},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
