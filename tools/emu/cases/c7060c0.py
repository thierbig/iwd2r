"""0x7060C0 CGameSprite::Unselect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 18 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x7060C0, 350, 'CGameSprite', 'CGameSprite::Unselect')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
