"""0x5F8230 CUIControlScrollBarCharacterSkills::OnScroll, in a made-up world (tools/emu/world.py).

6 sets: the 3 found by the search in that module plus 3 hand-written.
The exe computes m_nTopSkill = max(field_144 * WORD ds:0x84ea68, 0) /
field_142 (0x5f825b movsx field_144; 0x5f8264 zero-extends the SKILL
count global where ours inlines the #define 16; setle/dec/and max;
0x5f8278 movsx field_142; cdq/idiv), stores the WORD and calls
InvalidateItems 0x5f82e0, then the INLINED UpdateScrollBar head re-reads
m_pEngineCharacter (second assert 0x5f82a0) and calls AdjustScrollBar
0x4e4c80 with the WORDs of m_nTopSkill / ds:0x84ea68 / 9.
`top-negative` proves ours reads field_144 signed like the exe's movsx:
a zero-extended read would multiply 65535*16 and store garbage instead
of the clamped 0.  `denom-negative` proves the divisor is signed too
(48/-3 = -16 stored; a zero-extended divisor would floor the quotient
to 0); it also drives the inlined-tail re-read of the stored negative
m_nTopSkill into AdjustScrollBar (0x5f82ba; SHORT params, so the exe's
zero-extended WORD read and ours' sign-extended one agree on the low
word at the call boundary).
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f8243 (UtilAssert 0x780c00, line 0x4773 = 18291) on
both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f82a0 and its dead
`add esp,0x10` tails 0x5f8258/0x5f82b5 - 0x5f82a0 sits in the exe's
INLINED UpdateScrollBar head (ours keeps it out of line, "NOTE:
Uninline"), and the only way to null m_pEngineCharacter between the two
asserts would be inside the InvalidateItems 0x5f82e0 call, which takes
no such pointer; with the plant set the FIRST assert (noreturn) fires
long before.  The tails sit behind the noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x5F8230, 167, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnScroll')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_144': 1,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': 10,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': 5,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.field_144': 0,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': 5,
    }},
    # field_144 = -1: exe's movsx (0x5f825b) makes the product negative so
    # the setle/dec/and max clamps it to 0 -> m_nTopSkill = 0; a zero-
    # extended read would give 65535*16/10 and a garbage store.
    'top-negative': {'seed': 0, 'set': {
        'this.field_144': -1,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': 10,
    }},
    # field_142 = -3 with positive field_144: exe's movsx divisor
    # (0x5f8278) gives 48/-3 = -16 stored (WORD 0xfff0) and re-read by the
    # inlined UpdateScrollBar tail into AdjustScrollBar 0x4e4c80
    # (0x5f82ba); a zero-extended divisor would floor the quotient to 0.
    'denom-negative': {'seed': 0, 'set': {
        'this.field_144': 3,
        'chitin.m_pEngineCharacter.m_nTopSkill': 5,
        'this.field_142': -3,
    }},
    # m_pEngineCharacter null -> assert 0x5f8243 (line 18291), EQUAL(assert).
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
