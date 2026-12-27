"""0x4C4330 CGameEffect::FeedBackImmuneToResource, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 44 of the 50
basic blocks of the original (the search's 41/50 was over its random
seeds -- these pinned draws go further).  Arm-B sets (draw-0/2/4/5/6)
run with a char-nonempty drawn arg0 (b'Potion...'), so the real inline
CResRef compares (no stub records: both sides inline them) take the
operator==-false path 0x4c44a5/0x4c44b9 into GetResObject, and the
release tail runs through CancelRequest 0x4c455c / ReleaseResObject
0x4c4566 -- both calls appear in the --verbose records.  draw-2 pins
GetResObject#0.ret to 0 for the no-handle variant that skips the
release tail.  Still missed, structurally: 0x4c439e/0x4c4515 are
operator-new-returns-NULL arms, and the 0x4c4477-0x4c448b cluster is
dead in the original itself -- [esi+4] is zeroed at 0x4c444e and
nothing writes it before the 0x4c4472 test.
"""
import world

CASE = world.case(0x4C4330, 617, None, 'CGameEffect::FeedBackImmuneToResource', clean=True)

SETS = {
    'draw-0': {'seed': 3, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
    'draw-1': {'seed': 1, 'set': {'FindKey#0.ret': 1, 'FindKey#1.ret': 0}},
    'draw-2': {'seed': 3, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1, 'GetResObject#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 0}},
    'draw-4': {'seed': 605, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
    'draw-5': {'seed': 8, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
    'draw-6': {'seed': 12, 'set': {'FindKey#0.ret': 0, 'FindKey#1.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
