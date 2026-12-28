"""0x45B5A0 CTimerWorld::IsDawn, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
'dawn-true' pins m_gameTime = 27000 = TIME_DAWN: the remainder of
the day-divide sits on the low bound, so the jb 0x45b5b0 falls
through into 0x45b5b2 and the jae 0x45b5b8 falls through into the
true arm 0x45b5ba.  'day-false' pins 31500 = TIME_DAY: same
fallthrough into 0x45b5b2, but the upper bound compare now takes
the false arm 0x45b5c0.
"""
import world

CASE = world.case(0x45B5A0, 35, 'CTimerWorld', 'CTimerWorld::IsDawn', ours=('map', '?IsDawn@CTimerWorld@@QAEEXZ'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'dawn-true': {'seed': 0, 'set': {'this.m_gameTime': 27000}},
    'day-false': {'seed': 0, 'set': {'this.m_gameTime': 31500}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
