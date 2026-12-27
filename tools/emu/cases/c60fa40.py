"""0x60FA40 CScreenCreateChar::UpdateMemorizeDomainSpellsPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus one steering set; they
reach 30 of the 37 basic blocks of the original.  ctl-null nulls the
first loop button (arg 2), firing the assertion at 0x60FAB3
(EQUAL(assert)).  spells-null drives the inlined
CSpellResRefList::Get636 (InfGame.h:636/637): the sprite's domain list
is pinned nonempty (count 3) while m_spells.m_nCount is huge and
m_pList NULL, so the je at 0x60FB81 takes the assert arm at 0x60FB83
on both sides (EQUAL(assert), __LINE__ 637) - the caller's
`nIndex < nSpells` guard bounds the domain list, not m_spells, so the
old note's excuse for this arm was wrong.  The 7 remaining misses are
structurally dead: 0x60FAC8, 0x60FB07, 0x60FB39, 0x60FB7B and
0x60FB99 are the `add esp` tails of assert arms whose UtilAssert
(0x780C00) is noreturn in the exe (stubbed mid-block in the emu, so
the hook never fires), and 0x60FAF1/0x60FB23 (the inlined domain-list
Get empty-list assert heads) are je targets that cannot be taken:
begin==0 implies nSpells==0, and the outer `jae 0x60FBBD` at 0x60FAD4
has already routed that iteration to the SetSpell("") else-arm; the
second check compares against the same size the first guard bounds.
"""
import world

CASE = world.case(0x60FA40, 544, 'CScreenCreateChar', 'CScreenCreateChar::UpdateMemorizeDomainSpellsPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
    'ctl-null': {'seed': 1, 'set': {'arg0.GetControl(0x2)': 0}},
    'spells-null': {'seed': 1, 'set': {'arg1.m_domainSpells.m_lists[0].m_List.count': 3,
                                       'chitin.m_pObjectGame.m_spells.m_pList': 0,
                                       'chitin.m_pObjectGame.m_spells.m_nCount': 0xFFFFFFFF}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
