"""0x733290 CGameSprite::ClearStoredPaths, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x733290, 59, 'CGameSprite', 'CGameSprite::ClearStoredPaths')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
