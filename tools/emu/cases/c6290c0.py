"""0x6290C0 CScreenInventory::UpdateErrorPanel, in a made-up world (tools/emu/world.py).

5 sets: 4 found by the search, 1 written by hand; together they reach 10 of the 11
basic blocks of the original.
draw-0..3 (search): m_nNumErrorButtons (+0x4F8) drives the signed loop; each round:
GetControl 0x4D2CA0 with the index, IsErrorButtonClickable 0x62A060, SetEnabled 0x4D57C0.
no-button (hand): one error button and GetControl returns NULL: the assert 0xC77
(line 3191) fires on both sides (UtilAssert 0x780C00 at 0x6290F4).
No set reaches 0x6290F9: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x6290C0, 94, 'CScreenInventory', 'CScreenInventory::UpdateErrorPanel')

SETS = {
    'draw-0': {'seed': 10},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 18},
    'no-button': {'seed': 0, 'set': {'this.m_nNumErrorButtons': 1, 'arg0.GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
