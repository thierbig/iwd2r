"""0x45B540 CTimerWorld::IsDay, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
'day-true' pins m_gameTime = 31500 = TIME_DAY: the remainder of
the day-divide sits on the low bound, so the jb 0x45b550 falls
through into 0x45b552 and the jae 0x45b558 falls through into the
true arm 0x45b55a.  'dusk-false' pins 94500 = TIME_DUSK: same
fallthrough into 0x45b552, but the upper bound compare now takes
the false arm 0x45b560.
"""
import world

CASE = world.case(0x45B540, 35, 'CTimerWorld', 'CTimerWorld::IsDay', ours=('map', '?IsDay@CTimerWorld@@QAEEXZ'), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'day-true': {'seed': 0, 'set': {'this.m_gameTime': 31500}},
    'dusk-false': {'seed': 0, 'set': {'this.m_gameTime': 94500}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
