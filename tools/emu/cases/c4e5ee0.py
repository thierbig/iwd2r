"""0x4E5EE0 CUIControlEditScrollBar::OnPageDown, in a made-up world (tools/emu/world.py).

7 sets, most of them found by the search in that module; they reach 30 of the 33
basic blocks of the original.
No set reaches 0x4E5F5E, 0x4E6021, 0x4E602B.
above-0x7fff differs without the fix: the original drops bit 15 of the count.
"""
import world

CASE = world.case(0x4E5EE0, 436, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnPageDown')

SETS = {
    'draw-0': {'seed': 6, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 60,
        'this.field_144': 33,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 3,
    }},
    'draw-1': {'seed': 21, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 4,
        'this.m_pPanel.GetControl(0x1).field_87A': 0,
        'this.m_pPanel.GetControl(0x1).field_86E': 1,
        'this.field_142': 1,
        'this.field_144': 100,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 1,
    }},
    'draw-2': {'seed': 18, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 4,
        'this.m_pPanel.GetControl(0x1).field_87A': 4,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 1,
        'this.field_144': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 4294967295,
    }},
    'draw-3': {'seed': 14, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 4,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 60,
        'this.field_144': 100,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 0,
    }},
    'draw-4': {'seed': 8, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 0,
        'this.field_142': 100,
        'this.field_144': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 32767,
    }},
    'draw-5': {'seed': 20, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 0,
        'this.m_pPanel.GetControl(0x1).field_87A': 0,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 100,
        'this.field_144': 100,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 4294967295,
    }},
    'above-0x7fff': {'seed': 6, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 60,
        'this.field_144': 33,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 0xFFFF,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
