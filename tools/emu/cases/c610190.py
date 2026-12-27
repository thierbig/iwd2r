"""0x610190 CScreenCreateChar::UpdateHatedRacePanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 33 of the 39
basic blocks of the original.  The three *-null sets null the loop button
(arg 22), the scroll bar (arg 1) and chitin's m_pEngineCreateChar, firing
the assertions at 0x61022A, 0x6102E9, 0x610311 (EQUAL(assert)).
The 6 misses are unreachable: 0x610209, 0x61023F, 0x6102FE, 0x610326 and
0x61034F are the `add esp` tails behind the noreturn UtilAssert calls, and
0x610339 asserts m_pObjectGame == NULL while the loop above dereferences
m_pObjectGame every iteration, so no set can both reach it and stay non-null.
"""
import world

CASE = world.case(0x610190, 520, 'CScreenCreateChar', 'CScreenCreateChar::UpdateHatedRacePanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'this.field_1624': 0}},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'ctl-null': {'seed': 0, 'set': {'arg0.GetControl(0x16)': 0}},
    'sbar-null': {'seed': 3, 'set': {'arg0.GetControl(0x1)': 0}},
    'engine-null': {'seed': 4, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
