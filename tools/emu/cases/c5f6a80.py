"""0x5F6A80 CUIControlScrollBarCharacterFeats::OnPageUp, in a made-up world (tools/emu/world.py).

8 sets: the 4 found by the search in that module plus 4 hand-written.
The exe clamps the argument with `cmp ecx,9 / jb` (UNSIGNED, clamp 8 =
FEAT_SLOTS-1) at 0x5f6aaf: page-big and page-huge drive the clamp block
0x5f6ab4; page-huge (0xFFFFFFFF) proves ours compares unsigned too (a
signed min would give nStep = -1 and move m_nTopFeat UP instead of down
by 8).
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f6a93 (UtilAssert 0x780c00, line 0x42fc = 17148) on
both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f6af3 and its neighbors
0x5f6b08/0x5f6aa8 - 0x5f6af3 sits in the exe's INLINED UpdateScrollBar
head (ours keeps it out of line, "NOTE: Uninline": assert 17070 then
AdjustScrollBar(m_nTopFeat, FEAT_COUNT, FEAT_SLOTS) = 0x4e4c80, with the
exe holding FEAT_COUNT as the WORD global ds:0x84ea66 where ours inlines
the #define), and the only way to null m_pEngineCharacter between the two
asserts would be inside the InvalidateItems 0x5f6ca0 call, which takes no
such pointer; with the plant set the FIRST assert (noreturn) fires long
before.  0x5f6aa8/0x5f6b08 are the `add esp,0x10` tails behind the
noreturn UtilAssert.
"""
import world

CASE = world.case(0x5F6A80, 172, 'CUIControlScrollBarCharacterFeats', 'CUIControlScrollBarCharacterFeats::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    # nLines > 8 -> the clamp block 0x5f6ab4 (mov ecx,8).
    'page-big': {'seed': 1, 'set': {'arg0': 100}},
    # nLines == 8 -> the clamp boundary, no clamp, subtract 8.
    'page-boundary': {'seed': 2, 'set': {'arg0': 8}},
    # Huge unsigned arg: exe's jb clamps to 8; a signed compare in ours
    # would read -1 and ADD instead of subtract.  Decides signed vs
    # unsigned min, same shape as 0x5F8190 OnPageDown.
    'page-huge': {'seed': 3, 'set': {'arg0': 0xFFFFFFFF}},
    # m_pEngineCharacter null -> assert 0x5f6a93 (line 17148), EQUAL(assert).
    'engine-null': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
