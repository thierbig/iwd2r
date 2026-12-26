"""0x73C8C0 CGameSprite::sub_73C8C0, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 22
basic blocks of the original.
"""
import world

CASE = world.case(0x73C8C0, 191, 'CGameSprite', 'CGameSprite::sub_73C8C0', clean=True)

SETS = {
    'draw-0': {'seed': 19, 'set': {'arg0.m_typeAI.m_nRace': 112}},
    'draw-1': {'seed': 944, 'set': {'this.m_typeAI.m_nRace': 153}},
    'draw-2': {'seed': 0, 'set': {'this.m_typeAI.m_nRace': 6, 'arg0.m_typeAI.m_nRace': 112}},
    'draw-3': {'seed': 0, 'set': {'this.m_typeAI.m_nRace': 153, 'arg0.m_typeAI.m_nRace': 4}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
