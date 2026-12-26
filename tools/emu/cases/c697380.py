"""0x697380 CUIControlScrollBarWorldContainer::UpdateScrollBar, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 13 of the 21
basic blocks of the original.
No set reaches the assertions at 0x697394, 0x6973BC, 0x697457. No set reaches
0x6973F5.
"""
import world

CASE = world.case(0x697380, 294, 'CUIControlScrollBarWorldContainer', 'CUIControlScrollBarWorldContainer::UpdateScrollBar')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 0,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 2,
    }},
    'draw-1': {'seed': 2, 'set': {
        'this.m_nID': 53,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 0,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 1,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_nID': 54,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 1,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 1,
    }},
    'draw-3': {'seed': 4, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 2,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 2,
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 1,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 2,
    }},
    'draw-5': {'seed': 7, 'set': {
        'this.m_nID': 52,
        'chitin.m_pEngineWorld.m_nTopGroupRow': 5,
        'chitin.m_pEngineWorld.m_nTopContainerRow': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
