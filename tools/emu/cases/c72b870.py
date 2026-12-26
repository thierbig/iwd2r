"""0x72B870 CGameSprite::ResolveTargetPoint, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 16
basic blocks of the original.
"""
import world

CASE = world.case(0x72B870, 219, 'CGameSprite', 'CGameSprite::ResolveTargetPoint', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
