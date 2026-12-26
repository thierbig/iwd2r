"""0x706B40 CGameSprite::SetDirection, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x706B40, 308, 'CGameSprite', 'CGameSprite::SetDirection', ours=('map', '?SetDirection@CGameSprite@@QAEXABVCPoint@@@Z'))

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_nDirection': 1}},
    'draw-1': {'seed': 321},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
