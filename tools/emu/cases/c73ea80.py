"""0x73EA80 CGameSprite::MoveToObjectFormation, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 33 of the 44
basic blocks of the original.
"""
import world

CASE = world.case(0x73EA80, 833, 'CGameSprite', 'CGameSprite::MoveToObjectFormation', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 19},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-5': {'seed': 5, 'set': {'GetOffsets#0.ret': 0}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
