"""0x60F810 CScreenCreateChar::UpdateMemorizeDivineSpellsPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus one steering set; they
reach 31 of the 38 basic blocks of the original.  ctl-null nulls the
first loop button (arg 2), firing the assertion at 0x60F89C
(EQUAL(assert)).  spells-null drives the inlined CSpellResRefList Get
(InfGame.h:652/653 via our CSpellResRefList::Get): the stubbed
GetSpellsAtLevel list is pinned nonempty (count 3) while
m_spells.m_nCount is huge and m_pList NULL, so the je at 0x60F95B takes
the assert arm at 0x60F95D on both sides (EQUAL(assert), __LINE__ 653)
- the caller's `nIndex < nSpells` guard bounds the GetSpellsAtLevel
list, not m_spells, so the old note's excuse for this arm was wrong.
The 7 remaining misses are structurally dead: 0x60F8B1, 0x60F8EA,
0x60F916, 0x60F955 and 0x60F973 are the `add esp` tails of assert arms
whose UtilAssert (0x780C00) is noreturn in the exe (stubbed mid-block
in the emu, so the hook never fires), and 0x60F8D4/0x60F900 (the
inlined CGameSpriteSpellList::Get empty-list assert heads) are je
targets that cannot be taken: begin==0 implies nSpells==0, and the
outer `jae 0x60F997` at 0x60F8BD has already routed that iteration to
the SetSpell("") else-arm; the second check compares against the same
size the first guard bounds.  m_pObjectGame==0 is untestable: the exe
derefs m_pObjectGame+0x4BFC without a null check at 0x60F92F and simply
faults (harness NULL verdict).
"""
import world

CASE = world.case(0x60F810, 559, 'CScreenCreateChar', 'CScreenCreateChar::UpdateMemorizeDivineSpellsPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 7},
    'ctl-null': {'seed': 1, 'set': {'arg0.GetControl(0x2)': 0}},
    'spells-null': {'seed': 1, 'set': {'GetSpellsAtLevel#0.ret.m_List.count': 3,
                                       'chitin.m_pObjectGame.m_spells.m_pList': 0,
                                       'chitin.m_pObjectGame.m_spells.m_nCount': 0xFFFFFFFF}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
