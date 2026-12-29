"""0x692850 CScreenWorld::UnhideInterface, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original.
No set reaches 0x692907, and none can: it is the defaults arm of the
inlined GetNewViewSize, taken when the game area read at 0x6928d4 is
NULL — but the SAME pointer was already tested at 0x692899, whose je
0x6929ce exits on NULL. Between the two reads nothing stores to the
game or chitin (0x69288a..0x6928da only reads [esi+0xf36]), so within
one single-threaded run the pointer cannot pass the first test and
fail the second. The compiler just re-materialized the source's
second GetVisibleArea() call. Ours mirrors the structure
(CScreenWorld.cpp:4636), no src change.
"""
import world

CASE = world.case(0x692850, 446, 'CScreenWorld', 'CScreenWorld::UnhideInterface')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 386},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
