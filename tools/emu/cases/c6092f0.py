"""0x6092F0 CScreenCreateChar::UpdateCharacterList, in a made-up world (tools/emu/world.py).

7 sets; they reach 22 of the 25 basic blocks of the original.
assert-panel pins arg0 to 0 (UtilAssert 2015 at 0x609344); assert-text pins
arg0 to a plain address and 'x41234.GetControl(0x1)': 0 to NULL (pText
UtilAssert 2017 at 0x60936E).
Missed: 0x609339, 0x609359, 0x609383 -- dead add esp,0x10 tails behind the
noreturn UtilAssert 0x780C00, unreachable.
"""
import world

CASE = world.case(0x6092F0, 353, 'CScreenCreateChar', 'CScreenCreateChar::UpdateCharacterList')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 8, 'set': {'this.m_pCharacters': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15},
    # pPanel NULL -> UtilAssert 2015 at 0x609344
    'assert-panel': {'seed': 8, 'set': {'arg0': 0}},
    # GetControl(dwTextId) returns NULL -> pText UtilAssert 2017 at 0x60936E
    'assert-text': {'seed': 8, 'set': {'arg0': 0x41234, 'arg1': 1,
                                       'x41234.GetControl(0x1)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
