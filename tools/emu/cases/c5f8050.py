"""0x5F8050 CUIControlScrollBarCharacterSkills::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets: the 3 found by the search in that module plus 2 hand-written.
The exe increments the WORD member in place (0x5f807b inc WORD PTR
[esi+0x2ba]), calls InvalidateItems 0x5f82e0, then the INLINED
UpdateScrollBar head re-reads m_pEngineCharacter (assert 0x5f8099,
line 0x46f2 = 18162) and calls AdjustScrollBar 0x4e4c80 with the WORDs
of m_nTopSkill / ds:0x84ea68 / 9 (0x5f80b1..0x5f80c9).
`top-wrap` (m_nTopSkill = 32767) proves the increment is a plain 16-bit
inc: the exe wraps to 0x8000 = SHORT -32768 and ours (int increment +
truncating store) matches; no clamp anywhere.
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f8063 (UtilAssert 0x780c00, line 0x4723 = 18211)
on both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f8099 and the dead
`add esp,0x10` tails 0x5f8078/0x5f80ae - 0x5f8099 sits in the exe's
INLINED UpdateScrollBar head (ours keeps UpdateScrollBar out of line,
"NOTE: Uninline"), and the only way to null m_pEngineCharacter between
the two asserts would be inside the InvalidateItems 0x5f82e0 call,
which takes no such pointer; with the plant set the FIRST assert
(noreturn) fires long before.  The tails sit behind the noreturn
UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x5F8050, 129, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 30}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 30}},
    # m_nTopSkill = 32767: the exe increments the WORD in place (0x5f807b
    # inc WORD PTR [esi+0x2ba]) and wraps to 0x8000 = SHORT -32768; ours
    # increments the SHORT as int and truncates on store, same result.
    'top-wrap': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 32767}},
    # m_pEngineCharacter null -> assert 0x5f8063 (UtilAssert 0x780c00,
    # line 0x4723 = 18211) on both sides, EQUAL(assert).
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
