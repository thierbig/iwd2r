"""0x5F6B30 CUIControlScrollBarCharacterFeats::OnPageDown, in a made-up world (tools/emu/world.py).

8 sets: the 4 found by the search in that module plus 4 hand-written.
The exe clamps the argument with `cmp eax,9 / jb` (UNSIGNED): page-big and
page-huge drive the clamp block 0x5f6b64; page-huge (0xFFFFFFFF) proves ours
compares unsigned too (a signed min would give nStep = -1 and take
m_nTopFeat DOWN by 0x80000001 instead of up by 8).
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f6b43 (UtilAssert 0x780c00, line 0x4318 = 17176) on
both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f6b87 and its neighbors
0x5f6b9c/0x5f6b58 - 0x5f6b87 sits in the exe's INLINED UpdateScrollBar
(ours keeps it out of line, "NOTE: Inlined"), and the only way to null
m_pEngineCharacter between the two asserts would be inside the
InvalidateItems call, which takes no such pointer; with the plant set the
FIRST assert (noreturn) fires long before.  0x5f6b58/0x5f6b9c are the
`add esp,0x10` tails behind the noreturn UtilAssert.
"""
import world

CASE = world.case(0x5F6B30, 145, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    # nLines > 8 -> the clamp block 0x5f6b64 (mov eax,8).
    'page-big': {'seed': 1, 'set': {'arg0': 100}},
    # nLines == 8 -> the clamp boundary, no clamp, add 8.
    'page-boundary': {'seed': 2, 'set': {'arg0': 8}},
    # Huge unsigned arg: exe's jb clamps to 8; a signed compare in ours
    # would read -1 and SUBTRACT instead.  Decides signed vs unsigned min.
    'page-huge': {'seed': 3, 'set': {'arg0': 0xFFFFFFFF}},
    # m_pEngineCharacter null -> assert 0x5f6b43 (line 17176), EQUAL(assert).
    'engine-null': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
