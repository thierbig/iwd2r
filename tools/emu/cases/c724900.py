"""0x724900 CGameSprite::sub_724900, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x724900, 23, 'CGameSprite', 'CGameSprite::sub_724900')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
