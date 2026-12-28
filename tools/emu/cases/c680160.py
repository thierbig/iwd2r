"""0x680160 CUIControlScrollBarStoreStore::InvalidateItems, in a made-up world (tools/emu/world.py).

4 sets; they reach 9 of the 10 basic blocks of the original.
draw-3 plants chitin.m_pEngineStore = 0 (CBaldurChitin.h 0x1c8c) so the exe
test esi,esi at 0x680186 falls through to the assert at 0x680188 (id 0x290b,
line 10507) - both sides record CUtil::UtilAssert, EQUAL(assert). Only miss
0x68019d = the dead add esp,0x10 behind the noreturn UtilAssert 0x780c00.
Ours src/CScreenStore.cpp:6769 arm-for-arm identical: fetch m_pEngineStore,
assert line 10507, GetManager ([edx+0xcc] +0x36) CSingleLock ctor 0x7e6cbb,
Lock(INFINITE) 0x7e6ce2, UpdateMainPanel 0x673fe0, Unlock/dtor 0x7e6cf7.
"""
import world

CASE = world.case(0x680160, 157, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
