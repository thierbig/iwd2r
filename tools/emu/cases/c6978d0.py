"""0x6978D0 CUIControlButtonWorldContainerClose::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.  draw-3 plants chitin.m_pEngineWorld = 0
(the exe reads [chitin+0x1c88] at 0x6978EE), so both sides fire the
pWorld != NULL assert at 0x6978F8 (id 0x2ccf, InfScreenWorld.cpp line
11471) and end EQUAL(assert).  The one missed block 0x69790D is the
dead `add esp,0x10` right behind the noreturn CUtil::UtilAssert
0x780C00: no set can reach it.
"""
import world

CASE = world.case(0x6978D0, 159, 'CUIControlButtonWorldContainerClose', 'CUIControlButtonWorldContainerClose::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 31, 'set': {'chitin.m_pEngineWorld': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
