"""0x4E3E70 CUIControlTextDisplay::GetItem, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 19
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4E3E70, 258, 'CUIControlTextDisplay', 'CUIControlTextDisplay::GetItem')

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n0.data.0x18': 2,
        'this.m_plstStrings.n1.data.0x18': 0,
        'this.m_plstStrings.n2.data.0x18': 0,
        'arg0': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2',
        'this.m_plstStrings.n0.data.0x18': 2,
        'this.m_plstStrings.n1.data.0x18': 1,
        'this.m_plstStrings.n2.data.0x18': 0,
        'arg0': 3,
    }},
    'draw-2': {'seed': 9, 'set': {
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2',
        'this.m_plstStrings.n0.data.0x18': 3,
        'this.m_plstStrings.n1.data.0x18': 0,
        'this.m_plstStrings.n2.data.0x18': 1,
        'arg0': 0,
    }},
    'draw-3': {'seed': 11, 'set': {
        'this.m_plstStrings.count': 3,
        'this.m_plstStrings.n0.data.0x8': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.0x8': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.0x8': '&this.m_plstStrings.n2',
        'this.m_plstStrings.n0.data.0x18': 2,
        'this.m_plstStrings.n1.data.0x18': 0,
        'this.m_plstStrings.n2.data.0x18': 0,
        'arg0': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
