"""0x61A580 CUIControlScrollBarCharGenSkills::OnScroll, in a made-up world (tools/emu/world.py).

6 sets: 3 draws from the search, plus three sets for arms the draws
cannot reach (drawn field_144 is 0..11 and field_142 1..12, so the
product SKILL_COUNT*field_144 never goes negative and the AX store never
truncates).  max-neg plants field_144 = -32768 so the exe's
setle/dec/and max (0x61A5C0..0x61A5C6) clamps the negative product to 0
- ours' max(SKILL_COUNT * field_144, 0) matches.  neg-div plants
field_142 = -3: exe idiv (0x61A5D0) and ours' C++ division both truncate
toward zero, store 0x10000 - 538 = 0xFDE6.  They reach 6 of the 9 basic
blocks.  assert-null-engine plants m_pEngineCreateChar = 0 and drives
the pCreateChar assert head 0x61A593 (EQUAL(assert)).
0x61A5F0 stays unreachable: the inlined UpdateScrollBar preamble
re-tests the same m_pEngineCreateChar after nothing writes it, so the
first assert at 0x61A593 always wins; 0x61A5A8/0x61A605 are dead
add-esp tails behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x61A580, 167, 'CUIControlScrollBarCharGenSkills', 'CUIControlScrollBarCharGenSkills::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'max-neg': {'seed': 0, 'set': {'this.field_144': -32768, 'this.field_142': 4}},
    'neg-div': {'seed': 0, 'set': {'this.field_144': 101, 'this.field_142': -3}},
    'assert-null-engine': {'seed': 40, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
