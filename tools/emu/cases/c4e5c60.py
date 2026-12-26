"""0x4E5C60 CUIControlEditScrollBar::OnScrollDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 21 of the 22
basic blocks of the original.
No set reaches 0x4E5CFF.
"""
import world

CASE = world.case(0x4E5C60, 261, 'CUIControlEditScrollBar', 'CUIControlEditScrollBar::OnScrollDown')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 40,
        'this.m_pPanel.GetControl(0x1).field_86E': 6,
        'this.field_142': 100,
        'this.field_144': 7,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 32767,
    }},
    'draw-1': {'seed': 6, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 4,
        'this.m_pPanel.GetControl(0x1).field_86E': 30,
        'this.field_142': 60,
        'this.field_144': 0,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 1,
    }},
    'draw-2': {'seed': 6, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 11,
        'this.m_pPanel.GetControl(0x1).field_87A': 0,
        'this.m_pPanel.GetControl(0x1).field_86E': 30,
        'this.field_142': 60,
        'this.field_144': 0,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 1,
    }},
    'draw-3': {'seed': 0, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': -1,
        'this.m_pPanel.GetControl(0x1).field_878': 4,
        'this.m_pPanel.GetControl(0x1).field_87A': 0,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 100,
        'this.field_144': 0,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 1,
        'arg0': 32767,
    }},
    'draw-4': {'seed': 1, 'set': {
        'this.m_nTextDisplayID': -1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': -1,
        'this.m_pPanel.GetControl(0x1).field_878': 1,
        'this.m_pPanel.GetControl(0x1).field_87A': 10,
        'this.m_pPanel.GetControl(0x1).field_86E': 2,
        'this.field_142': 100,
        'this.field_144': 7,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 3,
    }},
    'draw-5': {'seed': 12, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 4,
        'this.m_pPanel.GetControl(0x1).field_87A': 10,
        'this.m_pPanel.GetControl(0x1).field_86E': 1,
        'this.field_142': 100,
        'this.field_144': 7,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 0,
    }},
    'draw-6': {'seed': 13, 'set': {
        'this.m_nTextDisplayID': 1,
        'GetControl(0x1):type': 'CUIControlEditMultiLineScroller*',
        'GetControl(0x4):type': 'CUIControlScrollBar*',
        'this.m_pPanel.GetControl(0x1).field_892': 4,
        'this.m_pPanel.GetControl(0x1).field_878': 0,
        'this.m_pPanel.GetControl(0x1).field_87A': 4,
        'this.m_pPanel.GetControl(0x1).field_86E': 0,
        'this.field_142': 1,
        'this.field_144': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_142': 60,
        'this.m_pPanel.GetControl(0x1).m_pPanel.GetControl(0x4).field_146': 0,
        'arg0': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
