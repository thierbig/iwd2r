"""0x67F240 CUIControlButtonStoreBuySellSell::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets; they reach 4 of the 5 basic blocks of the original.
draw-3 plants chitin.m_pEngineStore = 0 (CBaldurChitin.h 0x1c8c) so the exe
test esi,esi at 0x67f24c falls through to the assert at 0x67f250
(id 0x2642, line 9794 "pStore != NULL"), and both sides record
CUtil::UtilAssert and end EQUAL(assert).
Only miss 0x67f265 = the dead add esp,0x10 behind the noreturn
UtilAssert 0x780c00 - unreachable on both sides.
Ours src/CScreenStore.cpp:6409 is arm-for-arm identical: fetch
m_pEngineStore, assert line 9794, tail-call
CScreenStore::OnSellItemButtonClick 0x67a070.
"""
import world

CASE = world.case(0x67F240, 51, 'CUIControlButtonStoreBuySellSell', 'CUIControlButtonStoreBuySellSell::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
