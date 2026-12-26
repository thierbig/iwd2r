"""0x706F80 CGameSprite::SetFacing, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 7
basic blocks of the original.
"""
import world

CASE = world.case(0x706F80, 93, 'CGameSprite', 'CGameSprite::SetFacing')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
