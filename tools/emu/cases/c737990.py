"""0x737990 CGameSprite::CheckReputation, in a made-up world (tools/emu/world.py).

6 sets; the search found the five draw sets (53 of the 57 basic blocks
of the original), the pgame-null set was added by hand: with
chitin.m_pObjectGame planted to 0 both sides fire the UTIL_ASSERT
(pGame != NULL, 0x7379AC, __LINE__ 7570) and still agree
(EQUAL(assert)); that opens 7379AC and its dead tail 7379C1
(noreturn UtilAssert 0x780C00).

Still missed, both unreachable: 737EAD is the never-taken arm of the
rotated-loop guard (the slot < 6 check at 737EA7 runs once with slot 0;
the back edge at 737EE2 re-enters below it, so slot >= 6 is dead), and
737EC1 is a fall-through block start inside the
m_bConnectionEstablished broadcast loop (mid-TB starts never fire the
block hook; the walk enters 737EB4 and falls through).
"""
import world

CASE = world.case(0x737990, 1372, 'CGameSprite', 'CGameSprite::CheckReputation', clean=True)

SETS = {
    'draw-0': {'seed': 28, 'set': {'this.m_derivedStats.m_nReputation': 0}},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 18},
    'draw-3': {'seed': 24},
    'draw-4': {'seed': 28},
    'pgame-null': {'seed': 9, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
