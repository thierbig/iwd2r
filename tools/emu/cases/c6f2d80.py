"""0x6F2D80 CGameSprite::~CGameSprite, in a made-up world (tools/emu/world.py).

0 sets, found by the search in that module; they reach 0 of the 209
basic blocks of the original.
"""
import world

CASE = world.case(0x6F2D80, 3242, 'CGameSprite', 'CGameSprite::~CGameSprite', clean=True)

SETS = {
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
