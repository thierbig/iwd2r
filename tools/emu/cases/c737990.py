"""0x737990 CGameSprite::CheckReputation, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 53 of the 57
basic blocks of the original.
"""
import world

CASE = world.case(0x737990, 1372, 'CGameSprite', 'CGameSprite::CheckReputation', clean=True)

SETS = {
    'draw-0': {'seed': 28, 'set': {'this.m_derivedStats.m_nReputation': 0}},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 18},
    'draw-3': {'seed': 24},
    'draw-4': {'seed': 28},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
