"""0x6379C0 CScreenJournal::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 23 of the 31
basic blocks of the original.
No set reaches the assertions at 0x637A15, 0x637A90. No set reaches 0x637A89.
"""
import world

CASE = world.case(0x6379C0, 389, 'CScreenJournal', 'CScreenJournal::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 14, 'set': {'this.m_dwErrorState': 1}},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 14},
    'draw-5': {'seed': 14, 'set': {'this.m_dwErrorState': 0}},
    'draw-6': {'seed': 9, 'set': {'RestParty#0.ret': 3}},
    'draw-7': {'seed': 9, 'set': {'this.m_nNumErrorButtons': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
