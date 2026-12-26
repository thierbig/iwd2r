"""0x754870 CGameSprite::SetDialog, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
"""
import world

CASE = world.case(0x754870, 266, 'CGameSprite', 'CGameSprite::SetDialog')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
