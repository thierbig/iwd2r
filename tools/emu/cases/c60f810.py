"""0x60F810 CScreenCreateChar::UpdateMemorizeDivineSpellsPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 38
basic blocks of the original.  ctl-null nulls the first loop button
(arg 2), firing the assertion at 0x60F89C (EQUAL(assert)).  The 8
misses are structurally dead: 0x60F8B1, 0x60F8EA, 0x60F916, 0x60F955
and 0x60F973 are the `add esp` tails behind the noreturn UtilAssert
calls, and 0x60F8D4/0x60F900 (the inlined CGameSpriteSpellList::Get
empty-list asserts) plus 0x60F95D (the m_spells head-null assert) are
unreachable because the caller only calls Get under `nIndex < nSpells`
(nonempty by construction).  m_pObjectGame==0 is untestable: the exe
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
