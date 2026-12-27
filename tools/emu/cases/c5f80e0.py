"""0x5F80E0 CUIControlScrollBarCharacterSkills::OnPageUp, in a made-up world (tools/emu/world.py).

8 sets: the 4 found by the search in that module plus 4 hand-written,
mirroring the Feats sibling 0x5F6A80.
The exe clamps the argument with `cmp ecx,9 / jb` (UNSIGNED, clamp 8 =
SKILL_SLOTS-1) at 0x5f8112: page-big and page-huge drive the clamp block
0x5f8114; page-huge (0xFFFFFFFF) proves ours compares unsigned too (a
signed min would give nStep = -1 and move m_nTopSkill UP instead of down
by 8).
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f80f3 (UtilAssert 0x780c00, line 0x473b = 18235) on
both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f8153 and its dead
`add esp,0x10` tails 0x5f8108/0x5f8168 - 0x5f8153 sits in the exe's
INLINED UpdateScrollBar head (ours keeps it out of line, "NOTE:
Uninline": assert 18162 then AdjustScrollBar(m_nTopSkill, SKILL_COUNT,
SKILL_SLOTS) = 0x4e4c80, with the exe holding SKILL_COUNT as the WORD
global ds:0x84ea68 where ours inlines the #define), and the only way to
null m_pEngineCharacter between the two asserts would be inside the
InvalidateItems 0x5f82e0 call, which takes no such pointer; with the
plant set the FIRST assert (noreturn) fires long before.  The tails sit
behind the noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x5F80E0, 172, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    # nLines > 8 -> the clamp block 0x5f8114 (mov ecx,8).
    'page-big': {'seed': 1, 'set': {'arg0': 100}},
    # nLines == 8 -> the clamp boundary, no clamp, subtract 8.
    'page-boundary': {'seed': 2, 'set': {'arg0': 8}},
    # Huge unsigned arg: exe's jb clamps to 8; a signed compare in ours
    # would read -1 and ADD instead of subtract.  Decides signed vs
    # unsigned min.
    'page-huge': {'seed': 3, 'set': {'arg0': 0xFFFFFFFF}},
    # m_pEngineCharacter null -> assert 0x5f80f3 (line 18235), EQUAL(assert).
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
