"""0x67E560 CScreenStore::CheckSpellUsable, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 34 of the 72
basic blocks of the original.
No set reaches the assertion at 0x67E573. No set reaches 0x67E59A, 0x67E5B6
(CGameObjectArray::GetShare), 0x67E5EA, 0x67E63A, 0x67E645, 0x67E658, 0x67E660,
0x67E666, 0x67E674, 0x67E67C, 0x67E682, 0x67E687, 0x67E69E, 0x67E6A9 and 22
further blocks.
"""
import world

CASE = world.case(0x67E560, 721, 'CScreenStore', 'CScreenStore::CheckSpellUsable')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 1, 'chitin.m_pObjectGame.m_nCharacters': 3, 'GetShare#0.ret': 0}},
    'draw-1': {'seed': 1, 'set': {'arg0': 1, 'chitin.m_pObjectGame.m_nCharacters': 2, 'GetShare#0.ret': 0}},
    'draw-2': {'seed': 2, 'set': {'arg0': 1, 'chitin.m_pObjectGame.m_nCharacters': 3, 'GetShare#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
