"""0x4E59E0 CUIControlEditScrollBar::OnScroll, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 21 of the 23
basic blocks of the original.
No set reaches 0x4E5AEE, 0x4E5B3D.
"""
import world

CASE = world.case(0x4E59E0, 378, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_nTextDisplayID': 5,
        'this.m_pPanel.GetControl(0x5):type': 'CUIControlEditMultiLineScroller',
        'this.field_142': 50,
        'this.field_144': 0,
        'this.m_pPanel.GetControl(0x5).field_878': 4,
        'this.m_pPanel.GetControl(0x5).field_87A': 4,
        'this.m_pPanel.GetControl(0x5).field_86E': 2,
        'this.m_pPanel.GetControl(0x5).field_892': 7,
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7):type': 'CUIControlEditScrollBar',
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7).field_146': 0,
    }},
    'draw-1': {'seed': 10, 'set': {
        'this.m_nTextDisplayID': 5,
        'this.m_pPanel.GetControl(0x5):type': 'CUIControlEditMultiLineScroller',
        'this.field_142': 50,
        'this.field_144': 3,
        'this.m_pPanel.GetControl(0x5).field_878': 4,
        'this.m_pPanel.GetControl(0x5).field_87A': 9,
        'this.m_pPanel.GetControl(0x5).field_86E': 5,
        'this.m_pPanel.GetControl(0x5).field_892': 7,
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7):type': 'CUIControlEditScrollBar',
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7).field_146': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_nTextDisplayID': 5,
        'this.m_pPanel.GetControl(0x5):type': 'CUIControlEditMultiLineScroller',
        'this.field_142': 50,
        'this.field_144': 3,
        'this.m_pPanel.GetControl(0x5).field_878': 9,
        'this.m_pPanel.GetControl(0x5).field_87A': 9,
        'this.m_pPanel.GetControl(0x5).field_86E': 5,
        'this.m_pPanel.GetControl(0x5).field_892': -1,
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7):type': 'CUIControlEditScrollBar',
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7).field_146': 0,
    }},
    'draw-3': {'seed': 12, 'set': {
        'this.m_nTextDisplayID': 5,
        'this.m_pPanel.GetControl(0x5):type': 'CUIControlEditMultiLineScroller',
        'this.field_142': 10,
        'this.field_144': 9,
        'this.m_pPanel.GetControl(0x5).field_878': 9,
        'this.m_pPanel.GetControl(0x5).field_87A': 9,
        'this.m_pPanel.GetControl(0x5).field_86E': 1,
        'this.m_pPanel.GetControl(0x5).field_892': 7,
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7):type': 'CUIControlEditScrollBar',
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7).field_146': 0,
    }},
    'draw-4': {'seed': 17, 'set': {
        'this.m_nTextDisplayID': 5,
        'this.m_pPanel.GetControl(0x5):type': 'CUIControlEditMultiLineScroller',
        'this.field_142': 50,
        'this.field_144': 0,
        'this.m_pPanel.GetControl(0x5).field_878': 4,
        'this.m_pPanel.GetControl(0x5).field_87A': 4,
        'this.m_pPanel.GetControl(0x5).field_86E': 2,
        'this.m_pPanel.GetControl(0x5).field_892': 7,
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7):type': 'CUIControlEditScrollBar',
        'this.m_pPanel.GetControl(0x5).m_pPanel.GetControl(0x7).field_146': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
