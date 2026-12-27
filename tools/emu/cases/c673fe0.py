"""0x673FE0 CScreenStore::UpdateMainPanel, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 21 of the 25
basic blocks of the original.  draw-7..draw-11 pin m_pMainPanel->m_nID
to each switch arm (0x674080 jmp [eax*4+0x6740D0]: buy/sell 0x6740f0,
identify 0x675380, buy-spell 0x675940, rent-room 0x675e80, buy-drinks
0x676300); draw-12 uses id 3, which both sides route to the default
assert (InfScreenStore.cpp:2259 / exe 0x6740C5 push 0x8d3).
No set reaches the GetControl(0)==NULL assert 0x67403B (the
GetControl callee answers every id) or the dead tails 0x674011 /
0x674050 / 0x6740CA after the noreturn 0x780C00.
"""
import world

CASE = world.case(0x673FE0, 239, 'CScreenStore', 'CScreenStore::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 10},
    'draw-1': {'seed': 350},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 10, 'set': {'this.m_pStore': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_pMainPanel': 0}},
    'draw-5': {'seed': 10, 'set': {'SetEnabled#0.ret': 1}},
    'draw-6': {'seed': 10, 'set': {'SetEnabled#0.ret': 5}},
    'draw-7': {'seed': 10, 'set': {'this.m_pMainPanel.m_nID': 2}},
    'draw-8': {'seed': 10, 'set': {'this.m_pMainPanel.m_nID': 4}},
    'draw-9': {'seed': 10, 'set': {'this.m_pMainPanel.m_nID': 5}},
    'draw-10': {'seed': 10, 'set': {'this.m_pMainPanel.m_nID': 7}},
    'draw-11': {'seed': 10, 'set': {'this.m_pMainPanel.m_nID': 8}},
    'draw-12': {'seed': 10, 'set': {'this.m_pMainPanel.m_nID': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
