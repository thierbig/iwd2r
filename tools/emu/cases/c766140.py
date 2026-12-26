"""0x766140 CGameSprite::JumpToArea, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 34 of the 37
basic blocks of the original.
"""
import world

CASE = world.case(0x766140, 574, 'CGameSprite', 'CGameSprite::JumpToArea', clean=True)

SETS = {
    'draw-0': {'seed': 3, 'set': {'GetArea#0.ret': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0, 'set': {'this.m_pArea': 0}},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 28},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
