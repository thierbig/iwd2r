"""0x4E3770 CUIControlTextDisplay::SetItemTextColor, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 19
basic blocks of the original.
No set reaches the assertion at 0x4E37D9. No set reaches 0x4E37C7, 0x4E37EE,
0x4E381E, 0x4E3822, 0x4E3829.
"""
import world

CASE = world.case(0x4E3770, 269, 'CUIControlTextDisplay', 'CUIControlTextDisplay::SetItemTextColor')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-2': {'seed': 17, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-3': {'seed': 9, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-4': {'seed': 12, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
