"""0x764810 CGameSprite::CheckSpellTarget, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x764810, 103, 'CGameSprite', 'CGameSprite::CheckSpellTarget')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
