"""0x659430 CUIControlButtonOptionsPopupCancel::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search in that module, 1 written by hand ('no-options'). They
reach 4 of the 5 basic blocks of the original. The hand set reaches the assertion at
0x659440 (UtilAssert 0x1059: g_pBaldurChitin->m_pEngineOptions is NULL).
No set reaches 0x659455, the dead add esp behind that assert, which does not return.
"""


import world

CASE = world.case(0x659430, 51, 'CUIControlButtonOptionsPopupCancel', 'CUIControlButtonOptionsPopupCancel::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-options': {'seed': 0, 'set': {'chitin.m_pEngineOptions': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
