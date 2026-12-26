"""0x5E7FF0 CScreenCharacter::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

21 sets, found by the search in that module; they reach 80 of the 93
basic blocks of the original.
No set reaches the assertions at 0x5E8047, 0x5E82CC, 0x5E8398. No set reaches
0x5E8126 (CScreenCharacter::DismissPopup), 0x5E8132 (CInfGame::RestParty),
0x5E8146.
"""
import world

CASE = world.case(0x5E7FF0, 1095, 'CScreenCharacter', 'CScreenCharacter::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 32, 'set': {'arg0': 0}},
    'draw-1': {'seed': 9, 'set': {'this.m_nErrorState': 6, 'chitin.m_pObjectGame.m_nCharacters': 11}},
    'draw-2': {'seed': 12, 'set': {'arg0': 2, 'this.m_nNumErrorButtons': 3}},
    'draw-3': {'seed': 27},
    'draw-4': {'seed': 10},
    'draw-5': {'seed': 12},
    'draw-6': {'seed': 9, 'set': {'this.m_nErrorState': 7}},
    'draw-7': {'seed': 9, 'set': {'this.m_nErrorState': 6}},
    'draw-8': {'seed': 26},
    'draw-9': {'seed': 32},
    'draw-10': {'seed': 10, 'set': {'arg0': 0}},
    'draw-11': {'seed': 26, 'set': {'this.m_nErrorState': 3}},
    'draw-12': {'seed': 26, 'set': {'this.m_nErrorState': 2}},
    'draw-13': {'seed': 12, 'set': {'this.m_nErrorState': 7}},
    'draw-14': {'seed': 0},
    'draw-15': {'seed': 9},
    'draw-16': {'seed': 9, 'set': {'this.m_nErrorState': 3}},
    'draw-17': {'seed': 26, 'set': {'this.m_nErrorState': 1}},
    'draw-18': {'seed': 26, 'set': {'chitin.m_pObjectGame.m_nCharacters': 2, 'this.m_nErrorState': 7}},
    'draw-19': {'seed': 31},
    'draw-20': {'seed': 10, 'set': {'this.m_nErrorState': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
