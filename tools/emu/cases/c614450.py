"""0x614450 CScreenCreateChar::OnSoundItemSelect, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 22 of the 30
basic blocks of the original.
No set reaches the assertions at 0x6144BB, 0x6144E5, 0x61450C. No set reaches
0x61445B (CGameObjectArray::GetDeny), 0x614582.
"""
import world

CASE = world.case(0x614450, 365, 'CScreenCreateChar', 'CScreenCreateChar::OnSoundItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
