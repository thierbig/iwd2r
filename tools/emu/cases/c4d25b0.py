"""0x4D25B0 CUIControlBase::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D25B0, 129, 'CUIControlBase', 'CUIControlBase::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 2, 'set': {'this.m_pPanel.m_bActive': 1, 'this.m_bToolTipActive': 1}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 2, 'set': {'this.m_pPanel.m_bActive': 1, 'this.m_pPanel.m_pManager.field_76': 3}},
    'draw-3': {'seed': 2, 'set': {
        'this.m_bActive': 1,
        'this.m_pPanel.m_bActive': 1,
        'this.m_pPanel.m_pManager.field_76': 3,
    }},
    'draw-4': {'seed': 2, 'set': {
        'this.m_bActive': 1,
        'this.m_pPanel.m_bActive': 1,
        'this.m_pPanel.m_pManager.field_1C': 102,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
