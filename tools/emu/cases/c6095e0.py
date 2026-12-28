"""0x6095E0 CScreenCreateChar::UpdatePortraitList, in a made-up world (tools/emu/world.py).

7 sets; they reach 22 of the 25 basic blocks of the original.
assert-panel pins arg0 to 0 (UtilAssert 2120 at 0x609634);
assert-text pins arg0 to a plain address and the pure control lookup
'x41234.GetControl(0x1)': 0 to NULL (pText UtilAssert 2122 at 0x60965E) --
the pin key is the receiver's runtime name (x41234), not 'arg0'.
Missed: 0x609629, 0x609649, 0x609673 -- dead add esp,0x10 tails behind the
noreturn UtilAssert 0x780C00, unreachable.
"""
import world

CASE = world.case(0x6095E0, 353, 'CScreenCreateChar', 'CScreenCreateChar::UpdatePortraitList')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 2, 'set': {'this.m_pPortraits': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
    # pPanel NULL -> UtilAssert 2120 at 0x609634
    'assert-panel': {'seed': 1, 'set': {'arg0': 0}},
    # GetControl(dwTextId) returns NULL -> pText UtilAssert 2122 at 0x60965E
    'assert-text': {'seed': 1, 'set': {'arg0': 0x41234, 'arg1': 1,
                                       'x41234.GetControl(0x1)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
