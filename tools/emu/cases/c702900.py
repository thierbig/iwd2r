"""0x702900 CGameSprite::VerbalConstant, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 86 of the 98
basic blocks of the original.
"""
import world

CASE = world.case(0x702900, 1363, 'CGameSprite', 'CGameSprite::VerbalConstant', clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 9, 'set': {'this.m_typeAI.m_nEnemyAlly': 2}},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 6, 'set': {'GetResObject#0.ret': 0}},
    'draw-4': {'seed': 292},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 6, 'set': {'this.m_typeAI.m_nEnemyAlly': 2}},
    'draw-7': {'seed': 30},
    'draw-8': {'seed': 37},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
