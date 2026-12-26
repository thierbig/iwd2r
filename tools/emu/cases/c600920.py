"""0x600920 CScreenConnection::ResetErrorPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 37
basic blocks of the original.
No set reaches the assertions at 0x60097A, 0x600A0A, 0x600A72, 0x600A93.
"""
import world

CASE = world.case(0x600920, 537, 'CScreenConnection', 'CScreenConnection::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.m_nNumErrorButtons': 9, 'arg0.m_nID': 22}},
    'draw-1': {'seed': 2, 'set': {'this.m_nNumErrorButtons': 1, 'arg0.m_nID': 19}},
    'draw-2': {'seed': 0, 'set': {'this.m_nNumErrorButtons': 9, 'arg0.m_nID': 23}},
    'draw-3': {'seed': 11, 'set': {'this.m_nNumErrorButtons': 1, 'arg0.m_nID': 22}},
    'draw-4': {'seed': 20, 'set': {'this.m_nNumErrorButtons': 20, 'arg0.m_nID': 22}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
