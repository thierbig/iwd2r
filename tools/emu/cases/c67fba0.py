"""0x67FBA0 CUIControlScrollBarStoreBuyDrinksDrink::InvalidateItems, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.
draw-3 plants chitin.m_pEngineStore = 0 so the exe's `test esi,esi`
at 0x67FBC4 falls through to the assertion at 0x67FBC8 (id 0x27f7,
InfScreenStore.cpp line 10231); both sides record CUtil::UtilAssert
and end EQUAL(assert). The last miss 0x67FBDD (`add esp,0x10`) is the
dead tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x67FBA0, 157, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
