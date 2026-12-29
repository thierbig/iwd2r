"""0x6912A0 CScreenWorld::StopCommand, in a made-up world (tools/emu/world.py).

5 sets: 4 draws found by the search in that module, plus one that pins
m_cUIManager.m_pFocusedControl = 0 so the je of the inlined KillCapture
(exe 0x6912b3) is TAKEN and the join 0x6912C1 counts — entered by
fallthrough (never counted) whenever a control holds the focus. The draws
cover that other arm. They reach all 29 basic blocks of the original.
"""
import world

CASE = world.case(0x6912A0, 283, 'CScreenWorld', 'CScreenWorld::StopCommand')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'no-focus': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
