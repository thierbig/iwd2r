"""0x693860 CScreenWorld::CancelEngine, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
The docstring used to claim every block was reached - it lied: the
assert block 0x6938cb (UtilAssert 0x780c00, __LINE__ 0x23a4 = 9124)
was unreached, because no set pinned an invalid state id.  New set
assert-positive pins field_EA4 = 9: unsigned-ja over 8 lands at
0x6938b5, cmp 0x16 not above, cmp 0x15 not above-equal, cmp 0x13
not equal -> jne 0x6938cb taken on both sides; exe records
UtilAssert(0x23a4, 0x8b5df8, 0x8a636c), ours UtilAssert(0x1447).
The old 8 sets covered 17: the plain-ret blocks for -1/0/7 and
19/21/22 via the default state and the ja chain at 0x6938b5, and
the three stop handlers pinned directly (6 -> StopCommand 0x6912a0,
8 -> StopContainer 0x690eb0, 17 -> StopDeath 0x692e80 via the je
at 0x69386e), each followed by the field_EA4 = -1 store at
0x693883/0x693896/0x6938a9.
"""
import world

CASE = world.case(0x693860, 134, 'CScreenWorld', 'CScreenWorld::CancelEngine')

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 21},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 21, 'set': {'this.field_EA4': 6}},
    'draw-4': {'seed': 21, 'set': {'this.field_EA4': 17}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 0, 'set': {'this.field_EA4': 8}},
    'draw-7': {'seed': 12, 'set': {'this.field_EA4': 8}},
    'assert-positive': {'seed': 0, 'set': {'this.field_EA4': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
