"""0x724610 CGameSprite::ResetQuickSlots, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x724610, 123, 'CGameSprite', 'CGameSprite::ResetQuickSlots')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
