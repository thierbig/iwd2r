"""0x627560 CScreenInventory::ResetPopupPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 22 of the 27
basic blocks of the original.
No set reaches the assertions at 0x627575, 0x6275A0.
"""
import world

CASE = world.case(0x627560, 332, 'CScreenInventory', 'CScreenInventory::ResetPopupPanel')

SETS = {
    'draw-0': {'seed': 33},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 702},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 26},
    'draw-6': {'seed': 1, 'set': {'this+0x30.GetPanel(0xfffffffc).m_nID': 3}},
    'draw-7': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x7).m_nID': 48,
        'arg0': 3,
        'ResetErrorPanel#0.ret': 0,
    }},
    'draw-8': {'seed': 0, 'set': {'this+0x30.GetPanel(0x7).m_nID': 3, 'arg0': 3, 'ResetErrorPanel#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
