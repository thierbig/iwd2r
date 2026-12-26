"""0x6257C0 CScreenInventory::OnKeyDown, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 46 of the 100
basic blocks of the original.
No set reaches the assertions at 0x625AB6, 0x625AF3. No set reaches 0x625846,
0x625855, 0x625860, 0x625865, 0x62586F, 0x625874, 0x62587E, 0x625883
(CScreenInventory::OnCancelButtonClick), 0x62588A, 0x62588F, 0x625897,
0x6258A5, 0x6258B4, 0x6258BE and 36 further blocks.
"""
import world

CASE = world.case(0x6257C0, 1084, 'CScreenInventory', 'CScreenInventory::OnKeyDown')

SETS = {
    'draw-0': {'seed': 858, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 16, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 953, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-3': {'seed': 66, 'set': {'this.m_lPopupStack.count': 0, 'this.m_bCtrlKeyDown': 1}},
    'draw-4': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1, 'arg0': 373}},
    'draw-5': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-6': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-7': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
