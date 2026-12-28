"""0x45B5D0 CTimerWorld::IsDusk, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
'dusk-true' pins m_gameTime = 94500 = TIME_DUSK: the remainder of
the day-divide sits on the low bound, so the jb 0x45b5e0 falls
through into 0x45b5e2 and the jae 0x45b5e8 falls through into the
true arm 0x45b5ea.  'night-false' pins 99000 = TIME_NIGHT: same
fallthrough into 0x45b5e2, but the upper bound compare now takes
the false arm 0x45b5f0.
"""
import world

CASE = world.case(0x45B5D0, 35, 'CTimerWorld', 'CTimerWorld::IsDusk', ours=('map', '?IsDusk@CTimerWorld@@QAEEXZ'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'dusk-true': {'seed': 0, 'set': {'this.m_gameTime': 94500}},
    'night-false': {'seed': 0, 'set': {'this.m_gameTime': 99000}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
