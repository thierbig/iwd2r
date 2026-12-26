"""0x703270 CGameSprite::SetFootstepChannel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x703270, 190, 'CGameSprite', 'CGameSprite::SetFootstepChannel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
