"""0x4E3F80 CUIControlTextDisplay::GetItemTextColor, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches 0x4E3F99, 0x4E3FB4.
"""
import world

CASE = world.case(0x4E3F80, 67, 'CUIControlTextDisplay', 'CUIControlTextDisplay::GetItemTextColor')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_plstStrings.n0.data.m_posBoss': 0,
        'this.m_plstStrings.n1.data.m_posBoss': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.m_posBoss': '&this.m_plstStrings.n2',
        'arg0': 2,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.m_plstStrings.n0.data.m_posBoss': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.m_posBoss': '&this.m_plstStrings.n1',
        'this.m_plstStrings.n2.data.m_posBoss': '&this.m_plstStrings.n2',
        'arg0': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_plstStrings.n0.data.m_posBoss': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n1.data.m_posBoss': '&this.m_plstStrings.n0',
        'this.m_plstStrings.n2.data.m_posBoss': '&this.m_plstStrings.n2',
        'arg0': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
