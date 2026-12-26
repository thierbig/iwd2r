"""0x66F990 CScreenStart::sub_66F990, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 21
basic blocks of the original.
No set reaches the assertion at 0x66F9B6. No set reaches 0x66F9CB, 0x66FA2C
(CScreenConnection::StartConnection), 0x66FA33, 0x66FA3B, 0x66FA70
(CScreenConnection::StartConnection), 0x66FA79, 0x66FA81.
"""
import world

CASE = world.case(0x66F990, 244, 'CScreenStart', 'CScreenStart::sub_66F990')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
