"""0x4E23A0 CUIControlTextDisplay::HighlightItem, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 10
basic blocks of the original.
No set reaches the assertion at 0x4E23B3. No set reaches 0x4E23C8, 0x4E23DA,
0x4E2402.
"""
import world

CASE = world.case(0x4E23A0, 126, 'CUIControlTextDisplay', 'CUIControlTextDisplay::HighlightItem')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_posHighlightedItem': 0,
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_posHighlightedItem': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
