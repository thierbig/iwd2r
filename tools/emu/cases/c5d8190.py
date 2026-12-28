"""0x5D8190 CScreenCharacter::UpdatePortraitList, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 22 of the 25
basic blocks of the original.
Missed: 0x5D81D9, 0x5D81F9, 0x5D8223 are dead add esp,0x10 tails behind
noreturn UtilAssert calls 0x780C00 (ids 2079/2080/2082).
"""
import world

CASE = world.case(0x5D8190, 353, 'CScreenCharacter', 'CScreenCharacter::UpdatePortraitList')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1, 'set': {'this.m_pPortraits': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
    # pPanel NULL -> UtilAssert 2080 at 0x5D81E4
    'assert-panel': {'seed': 1, 'set': {'arg0': 0}},
    # pText NULL -> UtilAssert 2082 at 0x5D820E
    'assert-text': {'seed': 1, 'set': {'arg0': 0x41234, 'arg1': 0,
                                       'x41234.GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
