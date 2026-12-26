"""0x6A02A0 CScreenWorldMap::SetChatEditBoxStatus, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 10
basic blocks of the original.
No set reaches the assertion at 0x6A02BE.
"""
import world

CASE = world.case(0x6A02A0, 109, 'CScreenWorldMap', 'CScreenWorldMap::SetChatEditBoxStatus')

SETS = {
    'draw-0': {'seed': 71, 'set': {'arg1': 1}},
    'draw-1': {'seed': 71, 'set': {'arg1': 1, 'this.m_pMainPanel': None}},
    'draw-2': {'seed': 71, 'set': {'arg1': 1, 'this.m_pMainPanel.m_nID': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
