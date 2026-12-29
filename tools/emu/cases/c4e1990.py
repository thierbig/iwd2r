"""0x4E1990 CUIControlEditMultiLineScroller::AdjustVisibleIndex, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original (measured).
The exe inlines CUIControlScrollBar::AdjustScrollBar at 0x4e19d9..0x4e1a11;
'clamp' drives the min() arm 0x4E19FE (field_86E=20 over the span
field_87A-field_878=18: the quotient 22 exceeds field_142=20, so the
jge 0x4e1a00 falls through and the field_144 store takes field_142).
0x4e19d5 is the scrollbar's field_146 guard (pinned 0).

Without the fix (commit 89383ee19) the sets draw-0, draw-2, draw-4, draw-5
differ.
"""
import world

CASE = world.case(0x4E1990, 253, 'CUIControlEditMultiLineScroller', 'CUIControlEditMultiLineScroller::AdjustVisibleIndex')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.field_892': 4,
        'this.field_878': 11,
        'this.field_87A': 0,
        'this.field_86E': 6,
    }},
    'draw-1': {'seed': 17, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.field_892': 4,
        'this.field_878': 11,
        'this.field_87A': 40,
        'this.field_86E': 30,
    }},
    'draw-2': {'seed': 7, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.field_892': 4,
        'this.field_878': 11,
        'this.field_87A': 10,
        'this.field_86E': 0,
    }},
    'draw-3': {'seed': 0, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.field_892': -1,
        'this.field_878': 11,
        'this.field_87A': 10,
        'this.field_86E': 2,
    }},
    'draw-4': {'seed': 6, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.field_892': 4,
        'this.field_878': 4,
        'this.field_87A': 0,
        'this.field_86E': 6,
    }},
    'draw-5': {'seed': 8, 'set': {
        'GetControl():type': 'CUIControlScrollBar*',
        'this.field_892': 4,
        'this.field_878': 11,
        'this.field_87A': 10,
        'this.field_86E': 6,
    }},
    # the exe inlines CUIControlScrollBar::AdjustScrollBar at 0x4e19d9..0x4e1a11
    # (field_146 guard at 0x4e19d5, span test at 0x4e19e6); the min() clamp arm
    # 0x4E19FE fires when field_86E exceeds the span: 20*20/(20-2)=22 > 20, so
    # jge 0x4e1a00 is NOT taken and the field_144 store takes field_142=20.
    'clamp': {'seed': 2, 'set': {
        'this.m_pPanel.GetControl(0x4):type': 'CUIControlScrollBar',
        'this.field_892': 4,
        'this.field_878': 2,
        'this.field_87A': 20,
        'this.field_86E': 20,
        'this.m_pPanel.GetControl(0x4).field_142': 20,
        'this.m_pPanel.GetControl(0x4).field_146': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
