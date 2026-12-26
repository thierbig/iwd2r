"""0x703700 CGameSprite::Render, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 211
basic blocks of the original.
"""
import world

CASE = world.case(0x703700, 4196, 'CGameSprite', 'CGameSprite::Render', clean=True)

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
