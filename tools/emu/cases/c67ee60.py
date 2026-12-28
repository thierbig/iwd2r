"""0x67EE60 CUIControlButtonStoreBarPanel::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
draw-5 plants chitin.m_pEngineStore = 0 so the exe's `test edi,edi`
at 0x67EE9E falls through to the assertion at 0x67EEA2 (id 0x25D1,
InfScreenStore.cpp line 9681); both sides record CUtil::UtilAssert
and end EQUAL(assert). The last miss 0x67EEB7 (`add esp,0x10`) is the
dead tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x67EE60, 125, 'CUIControlButtonStoreBarPanel', 'CUIControlButtonStoreBarPanel::Render')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 3, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
