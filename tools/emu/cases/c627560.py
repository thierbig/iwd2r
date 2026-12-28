"""0x627560 CScreenInventory::ResetPopupPanel, in a made-up world (tools/emu/world.py).

12 sets; they reach 24 of the 27 basic blocks of the original.
assert-pgame fires the pGame-NULL assert 2042 at 0x627575, assert-panel
fires the pPanel-NULL assert 2045 at 0x6275A0, default-arm drives the
switch default (assert 2088 at 0x62768C) via a panel id of 100.
Missed: 0x62758A, 0x6275B5, 0x6276A2 -- dead add esp,0x10 tails behind
the noreturn UtilAssert 0x780C00, unreachable.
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
    # pGame NULL -> UtilAssert 2042 at 0x627575
    'assert-pgame': {'seed': 0, 'set': {'arg0': 3, 'chitin.m_pObjectGame': 0}},
    # GetPanel returns NULL -> UtilAssert 2045 at 0x6275A0
    'assert-panel': {'seed': 0, 'set': {'arg0': 3, 'this+0x30.GetPanel(0x3)': 0}},
    # panel id 100 -> switch default -> UtilAssert 2088 at 0x62768C
    'default-arm': {'seed': 0, 'set': {'arg0': 3, 'this+0x30.GetPanel(0x3).m_nID': 0x64}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
