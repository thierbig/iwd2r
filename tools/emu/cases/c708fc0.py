"""0x708FC0 CGameSprite::RenderDamageArrow, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 56
basic blocks of the original.
"""
import world

CASE = world.case(0x708FC0, 1039, 'CGameSprite', 'CGameSprite::RenderDamageArrow', clean=True)

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 639},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
