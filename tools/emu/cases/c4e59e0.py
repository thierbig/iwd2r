"""0x4E59E0 CUIControlEditScrollBar::OnScroll, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 23
basic blocks of the original.
No set reaches 0x4E5AEE, 0x4E5B0B, 0x4E5B10, 0x4E5B2E, 0x4E5B35, 0x4E5B3D.
"""
import world

CASE = world.case(0x4E59E0, 378, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnScroll')

SETS = {
    'draw-0': {'seed': 6, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 1,
        'this.field_142': 100,
        'this.field_144': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 32767,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': -1,
        'this.m_pPanel.GetControl(0x1).field_878': 0,
        'this.m_pPanel.GetControl(0x1).field_87A': 0,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 100,
        'this.field_144': 33,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 32767,
    }},
    'draw-2': {'seed': 9, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 0,
        'this.m_pPanel.GetControl(0x1).field_87A': 10,
        'this.m_pPanel.GetControl(0x1).field_86E': 1,
        'this.field_142': 100,
        'this.field_144': 0,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 3,
    }},
    'draw-3': {'seed': 18, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 1,
        'this.m_pPanel.GetControl(0x1).field_87A': 10,
        'this.m_pPanel.GetControl(0x1).field_86E': 6,
        'this.field_142': 100,
        'this.field_144': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
