"""0x74F6D0 CGameSprite::MoveGlobal, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 29 of the 30
basic blocks of the original.
"""
import world

CASE = world.case(0x74F6D0, 348, 'CGameSprite', 'CGameSprite::MoveGlobal', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'GetArea#0.ret': 0}},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-6': {'seed': 7},
    'draw-7': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
