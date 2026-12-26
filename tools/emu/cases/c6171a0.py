"""0x6171A0 CScreenCreateChar::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 27 of the 70
basic blocks of the original.
No set reaches the assertions at 0x6172BA, 0x617321, 0x6173B1. No set reaches
0x6171F1 (CGameObjectArray::GetDeny), 0x6172B2, 0x6172D2, 0x6172DC, 0x6172E3,
0x6172EF, 0x6172F7, 0x617309, 0x617311, 0x617329, 0x617333, 0x61733A, 0x6173A9,
0x6173C9 and 22 further blocks.
"""
import world

CASE = world.case(0x6171A0, 921, 'CScreenCreateChar', 'CScreenCreateChar::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_lPopupStack.n2.data.m_nID': 7}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
