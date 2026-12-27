"""0x5DB950 CScreenCharacter::GetPartyInformation, in a made-up world (tools/emu/world.py).

8 sets: the 4 draw seeds found by the search in that module, plus sets
that decide the rest of the original's structure -- the GetShare retry
loop (SHARED then DENIED on the first call, fail-then-skip on a
non-SUCCESS return), and the pGame NULL assert (the ERROR_CODES stub
draws only 0/1, and seed 0's empty party never calls GetShare at all,
so the retry arm was never naturally reachable).  They reach 15 of the
17 basic blocks; 0x5db9a1 is dead behind the noreturn UtilAssert and
0x5db9c6 is the inlined GetCharacterId guard's INVALID_INDEX arm, dead
by loop invariant (the same index < count test runs at both loop ends).
"""
import world

CASE = world.case(0x5DB950, 290, 'CScreenCharacter', 'CScreenCharacter::GetPartyInformation')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 11},
    'retry-shared': {'seed': 1, 'set': {'GetShare#0.ret': 4}},
    'retry-denied': {'seed': 1, 'set': {'GetShare#0.ret': 5}},
    'share-fail': {'seed': 1, 'set': {'GetShare#0.ret': 1}},
    'game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
