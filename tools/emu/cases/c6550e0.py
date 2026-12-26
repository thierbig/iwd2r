"""0x6550E0 CScreenOptions::ResetPopupPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 11 of the 15
basic blocks of the original.
No set reaches 0x655147, 0x655153, 0x65516B, 0x65518D.
"""
import world

CASE = world.case(0x6550E0, 181, 'CScreenOptions', 'CScreenOptions::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'arg0': 3}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 0, 'set': {'UpdateHelp#0.ret': 46}},
    'draw-6': {'seed': 0, 'set': {'this+0x30.GetPanel(0x7).m_nID': 48}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
