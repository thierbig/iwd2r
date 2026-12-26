"""0x70EC00 CGameSprite::FetchCommonStrings, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
"""
import world

CASE = world.case(0x70EC00, 104, 'CGameSprite', 'CGameSprite::FetchCommonStrings')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
