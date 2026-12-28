"""0x5D8680 CScreenCharacter::UpdateCharacterList, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 22 of the 25
basic blocks of the original.
Missed: 0x5D86C9, 0x5D86E9, 0x5D8713 are dead add esp,0x10 tails behind
noreturn UtilAssert calls 0x780C00 (ids 2423/2424/2426).
"""
import world

CASE = world.case(0x5D8680, 353, 'CScreenCharacter', 'CScreenCharacter::UpdateCharacterList')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0, 'set': {'this.m_pCharacters': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15},
    # pPanel NULL -> UtilAssert 2424 at 0x5D86D4
    'assert-panel': {'seed': 1, 'set': {'arg0': 0}},
    # pText NULL -> UtilAssert 2426 at 0x5D86FE
    'assert-text': {'seed': 1, 'set': {'arg0': 0x41234, 'arg1': 0,
                                       'x41234.GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
