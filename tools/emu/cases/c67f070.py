"""0x67F070 CUIControlButtonStoreBuySellBuy::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets; they reach 4 of the 5 basic blocks of the original.
draw-3 plants chitin.m_pEngineStore = 0 (CBaldurChitin.h 0x1c8c) so the exe
test esi,esi at 0x67f07e falls through to the assert at 0x67f080 (id 0x260a,
line 9738) - both sides record CUtil::UtilAssert, EQUAL(assert). Only miss
0x67f095 = the dead add esp,0x10 behind the noreturn UtilAssert 0x780c00.
Ours src/CScreenStore.cpp:6380 arm-for-arm identical: fetch m_pEngineStore,
assert line 9738, tail-call OnBuyItemButtonClick 0x678050.
"""
import world

CASE = world.case(0x67F070, 51, 'CUIControlButtonStoreBuySellBuy', 'CUIControlButtonStoreBuySellBuy::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
