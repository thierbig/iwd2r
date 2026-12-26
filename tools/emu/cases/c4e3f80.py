"""0x4E3F80 CUIControlTextDisplay::GetItemTextColor, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E3F80, 67, 'CUIControlTextDisplay', 'CUIControlTextDisplay::GetItemTextColor')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2',
        'arg0': 3,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.m_plstStrings.count': 2,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2',
        'arg0': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2',
        'arg0': 0,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2',
        'arg0': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
