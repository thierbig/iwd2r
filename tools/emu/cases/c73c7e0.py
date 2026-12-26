"""0x73C7E0 CGameSprite::sub_73C7E0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 21
basic blocks of the original.
"""
import world

CASE = world.case(0x73C7E0, 221, 'CGameSprite', 'CGameSprite::sub_73C7E0', clean=True)

SETS = {
    'draw-0': {'seed': 94, 'set': {'this.m_typeAI.m_nSubRace': 2}},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
