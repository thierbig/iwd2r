"""0x724930 CGameSprite::AddKnownSpell, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 14 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x724930, 262, 'CGameSprite', 'CGameSprite::AddKnownSpell')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 202},
    'draw-5': {'seed': 3, 'set': {'arg1.0x0': 1}},
    'draw-6': {'seed': 3, 'set': {'Add#0.ret': 1, 'this.m_spells[3].m_spellsByClass.m_nHighestLevel': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
