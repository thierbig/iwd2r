"""0x708D50 CGameSprite::RenderSpriteCover, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 21 of the 23
basic blocks of the original.
"""
import world

CASE = world.case(0x708D50, 610, 'CGameSprite', 'CGameSprite::RenderSpriteCover', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
