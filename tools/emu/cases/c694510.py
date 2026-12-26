"""0x694510 CScreenWorld::BeginChatMessage, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 24 of the 25
basic blocks of the original.
No set reaches 0x6945BB.
"""
import world

CASE = world.case(0x694510, 267, 'CScreenWorld', 'CScreenWorld::BeginChatMessage')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 22,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
    'draw-1': {'seed': 7, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 21,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
    'draw-2': {'seed': 10, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 19,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
    'draw-3': {'seed': 21, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'this+0x30.GetPanel(0x16).GetControl(0x3):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).GetControl(0x5):type': 'CUIControlEdit',
        'this+0x30.GetPanel(0x16).m_nID': 21,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
