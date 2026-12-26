"""0x694210 CScreenWorld::CopyChatEditBox, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 32
basic blocks of the original.
No set reaches 0x6942FE (CUIManager::SetCapture), 0x694310.
"""
import world

CASE = world.case(0x694210, 320, 'CScreenWorld', 'CScreenWorld::CopyChatEditBox')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg1.m_nID': 21, 'arg0.m_nID': 22}},
    'draw-1': {'seed': 1, 'set': {'arg1.m_nID': 22, 'arg0.m_nID': 23}},
    'draw-2': {'seed': 3, 'set': {'arg1.m_nID': 22, 'arg0.m_nID': 19}},
    'draw-3': {'seed': 24, 'set': {'arg1.m_nID': 23, 'arg0.m_nID': 23}},
    'draw-4': {'seed': 2, 'set': {'arg1.m_nID': 21, 'arg0.m_nID': 22}},
    'draw-5': {'seed': 4, 'set': {'arg1.m_nID': 22, 'arg0.m_nID': 21}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
