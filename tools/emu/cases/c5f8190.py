"""0x5F8190 CUIControlScrollBarCharacterSkills::OnPageDown, in a made-up world (tools/emu/world.py).

8 sets: the 4 found by the search in that module plus 4 hand-written.
The exe clamps the argument with `cmp eax,9 / jb` (UNSIGNED, clamp 8 =
SKILL_SLOTS-1) at 0x5f81bf: page-big and page-huge drive the clamp block
0x5f81c4; page-huge (0xFFFFFFFF) proves ours compares unsigned too (a
signed min would give nStep = -1 and take m_nTopSkill DOWN instead of up
by 8).
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f81a3 (UtilAssert 0x780c00, line 0x4757 = 18263) on
both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f81e7 and its neighbors
0x5f81fc/0x5f81b8 - 0x5f81e7 sits in the exe's INLINED UpdateScrollBar
(ours keeps it out of line, "NOTE: Uninline"), and the only way to null
m_pEngineCharacter between the two asserts would be inside the
InvalidateItems call, which takes no such pointer; with the plant set the
FIRST assert (noreturn) fires long before.  0x5f81b8/0x5f81fc are the
`add esp,0x10` tails behind the noreturn UtilAssert.
"""
import world

CASE = world.case(0x5F8190, 145, 'CUIControlScrollBarCharacterSkills', 'CUIControlScrollBarCharacterSkills::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    # nLines > 8 -> the clamp block 0x5f81c4 (mov eax,8).
    'page-big': {'seed': 1, 'set': {'arg0': 100}},
    # nLines == 8 -> the clamp boundary, no clamp, add 8.
    'page-boundary': {'seed': 2, 'set': {'arg0': 8}},
    # Huge unsigned arg: exe's jb clamps to 8; a signed compare in ours
    # would read -1 and SUBTRACT instead.  Decides signed vs unsigned min.
    'page-huge': {'seed': 3, 'set': {'arg0': 0xFFFFFFFF}},
    # m_pEngineCharacter null -> assert 0x5f81a3 (line 18263), EQUAL(assert).
    'engine-null': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
