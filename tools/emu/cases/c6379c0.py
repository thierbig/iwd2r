"""0x6379C0 CScreenJournal::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 25 of the 31
basic blocks of the original.
No set reaches the assertion at 0x637A15.
"""
import world

CASE = world.case(0x6379C0, 389, 'CScreenJournal', 'CScreenJournal::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 14, 'set': {'this.m_dwErrorState': 1}},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 776, 'set': {'this.m_dwErrorState': 1}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 26},
    'draw-7': {'seed': 9, 'set': {'this.m_dwErrorState': 1, 'DismissPopup#0.ret': 1, 'RestParty#0.ret': 0}},
    'draw-8': {'seed': 9, 'set': {'DismissPopup#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
