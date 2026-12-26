"""0x765C50 CGameSprite::DisplayFeats, in a made-up world (tools/emu/world.py).

1 sets, found by the search in that module; they reach 21 of the 27
basic blocks of the original.
"""
import world

CASE = world.case(0x765C50, 410, 'CGameSprite', 'CGameSprite::DisplayFeats')

SETS = {
    'draw-0': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
