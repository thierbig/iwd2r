"""0x758440 CGameSprite::Panic, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 26 of the 28
basic blocks of the original.
"""
import world

CASE = world.case(0x758440, 657, 'CGameSprite', 'CGameSprite::Panic', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 14},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
