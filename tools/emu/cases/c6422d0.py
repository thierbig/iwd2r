"""0x6422D0 CScreenMap::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 22 of the 31
basic blocks of the original.
No set reaches the assertion at 0x642325. No set reaches 0x6423BB
(CScreenMap::DismissPopup), 0x6423C2 (CInfGame::RestParty), 0x6423D7.
"""
import world

CASE = world.case(0x6422D0, 389, 'CScreenMap', 'CScreenMap::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 14, 'set': {'this.m_nErrorState': 1, 'arg0': 3}},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 9, 'set': {'this.m_nErrorState': 0}},
    'draw-6': {'seed': 12, 'set': {'RestParty#0.ret': 2}},
    'draw-7': {'seed': 12, 'set': {'this.m_nErrorState': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
