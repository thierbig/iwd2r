"""0x4E1990 CUIControlEditMultiLineScroller::AdjustVisibleIndex, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
No set reaches 0x4E19FE.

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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
