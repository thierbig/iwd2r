"""0x4E2480 CUIControlTextDisplay::GetNumLines, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 3 of the 4
basic blocks of the original.
No set reaches 0x4E24A3.
"""
import world

CASE = world.case(0x4E2480, 58, 'CUIControlTextDisplay', 'CUIControlTextDisplay::GetNumLines')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 2,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
    }},
    'draw-1': {'seed': 6, 'set': {
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 2,
        'this.m_plstStrings.n0.data.0x8': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 2,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
    }},
    'draw-3': {'seed': 2, 'set': {
        'arg0': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
        'this.m_plstStrings.count': 2,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0:node:CDisplayString*:2:0',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
