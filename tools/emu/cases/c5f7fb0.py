"""0x5F7FB0 CUIControlScrollBarCharacterSkills::OnScrollUp, in a made-up world (tools/emu/world.py).

5 sets: the 3 found by the search in that module plus 2 hand-written.
The exe loads m_nTopSkill zero-extended (0x5f7fdd xor eax,eax / mov
ax,[esi+0x2ba]), decrements and applies a SIGNED max(eax,0)
(0x5f7fe6 dec, 0x5f7fe9 test/setl/dec/and), stores the WORD
(0x5f7ff1), calls InvalidateItems 0x5f82e0, then the INLINED
UpdateScrollBar head re-reads m_pEngineCharacter (assert 0x5f800d) and
calls AdjustScrollBar 0x4e4c80 with the WORDs of m_nTopSkill /
ds:0x84ea68 / 9 (0x5f8025..0x5f803c).
`top-negative` (m_nTopSkill = -1) found the src bug the old note
explained away: the exe wraps a negative value (0xFFFF-1 -> stores
0xfffe = SHORT -2 and passes 0xfffe to AdjustScrollBar), ours clamped
to 0; fixed to match (static_cast<SHORT>(max(static_cast<USHORT>(...)
- 1, 0)), same shape as the Feats sibling 0x5F6930).
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f7fc3 (UtilAssert 0x780c00, line 0x470b = 18187)
on both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f800d and the dead
`add esp,0x10` tails 0x5f7fd8/0x5f8022 - 0x5f800d sits in the exe's
INLINED UpdateScrollBar head (ours keeps UpdateScrollBar out of line,
"NOTE: Uninline"), and the only way to null m_pEngineCharacter between
the two asserts would be inside the InvalidateItems 0x5f82e0 call,
which takes no such pointer; with the plant set the FIRST assert
(noreturn) fires long before.  The tails sit behind the noreturn
UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x5F7FB0, 148, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 5}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 2}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': 5}},
    # m_nTopSkill = -1: the exe loads the WORD zero-extended (0x5f7fdd xor
    # eax,eax / mov ax,[esi+0x2ba]) before the dec/signed-max (0x5f7fe6 dec,
    # 0x5f7fe9 setl), so 0xFFFF decrements to 0xFFFE and the signed max keeps
    # it -> the store (0x5f7ff1) writes 0xfffe = SHORT -2 and the inlined
    # UpdateScrollBar tail passes it to AdjustScrollBar 0x4e4c80 as 0xfffe.
    'top-negative': {'seed': 0, 'set': {'chitin.m_pEngineCharacter.m_nTopSkill': -1}},
    # m_pEngineCharacter null -> assert 0x5f7fc3 (UtilAssert 0x780c00, line
    # 0x470b = 18187) on both sides, EQUAL(assert).
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
