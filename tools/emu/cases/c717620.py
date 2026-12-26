"""0x717620 CGameSprite::GetInternalButtonList, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 32 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x717620, 558, 'CGameSprite', 'CGameSprite::GetInternalButtonList', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0, 'set': {'this.m_internalButtonList': 0}},
    'draw-2': {'seed': 10},
    'draw-3': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
