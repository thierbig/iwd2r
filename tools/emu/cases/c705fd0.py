"""0x705FD0 CGameSprite::Select, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x705FD0, 231, 'CGameSprite', 'CGameSprite::Select')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
