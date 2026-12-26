"""0x5FF960 CScreenConnection::UpdateSerialPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 40 of the 52
basic blocks of the original.
No set reaches the assertions at 0x5FF97C, 0x5FF9B5, 0x5FFA40, 0x5FFAED,
0x5FFB23.
"""
import world

CASE = world.case(0x5FF960, 499, 'CScreenConnection', 'CScreenConnection::UpdateSerialPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this+0x30.GetPanel(0x4).GetControl(0x8).m_nID': 2}},
    'draw-2': {'seed': 0, 'set': {'this+0x30.GetPanel(0x4).GetControl(0x1).m_nID': 10}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
