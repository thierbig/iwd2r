"""0x706D50 CGameSprite::GetDirection, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x706D50, 123, 'CGameSprite', 'CGameSprite::GetDirection', ours=('map', '?GetDirection@CGameSprite@@QAEFABVCPoint@@@Z'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 35},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
