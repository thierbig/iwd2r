"""0x6843A0 CUIControlButtonStoreRequesterDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets; they reach 4 of the 5 basic blocks of the original.
draw-3 plants chitin.m_pEngineStore = 0 (CBaldurChitin.h 0x1c8c) so the exe
test esi,esi at 0x6843ae falls through to the assert at 0x6843b0 (id 0x340c,
line 13324) - both sides record CUtil::UtilAssert, EQUAL(assert). Only miss
0x6843c5 = the dead add esp,0x10 behind the noreturn UtilAssert 0x780c00.
Ours src/CScreenStore.cpp:8432 arm-for-arm identical: fetch m_pEngineStore,
assert line 13324, tail-call OnDoneButtonClick 0x67cbd0.
"""
import world

CASE = world.case(0x6843A0, 51, 'CUIControlButtonStoreRequesterDone', 'CUIControlButtonStoreRequesterDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
