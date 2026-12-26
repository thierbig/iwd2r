"""0x4E3720 CUIControlTextDisplay::SetItemMarker, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches the assertion at 0x4E3729. No set reaches 0x4E373E.
"""
import world

CASE = world.case(0x4E3720, 74, 'CUIControlTextDisplay', 'CUIControlTextDisplay::SetItemMarker')

SETS = {
    'draw-0': {'seed': 5, 'set': {
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
    }},
    'draw-1': {'seed': 0, 'set': {
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
    }},
    'draw-2': {'seed': 1, 'set': {
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:3:0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1:node:CDisplayString*:2:1',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
