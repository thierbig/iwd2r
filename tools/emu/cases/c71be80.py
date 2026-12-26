"""0x71BE80 CGameSprite::CheckLoadState, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 31 of the 43
basic blocks of the original.
"""
import world

CASE = world.case(0x71BE80, 541, 'CGameSprite', 'CGameSprite::CheckLoadState', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 35},
    'draw-2': {'seed': 14},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
