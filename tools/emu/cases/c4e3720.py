"""0x4E3720 CUIControlTextDisplay::SetItemMarker, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 8
basic blocks of the original.
No set reaches the assertion at 0x4E3729. No set reaches 0x4E373E, 0x4E374F,
0x4E3753, 0x4E375A.
"""
import world

CASE = world.case(0x4E3720, 74, 'CUIControlTextDisplay', 'CUIControlTextDisplay::SetItemMarker')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-1': {'seed': 1, 'set': {
        'arg0': '&this.m_plstStrings.n1:node:CDisplayString*:1:1',
        'this.m_plstStrings.count': 3,
    }},
    'draw-2': {'seed': 2, 'set': {
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:0:1',
        'this.m_plstStrings.count': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
