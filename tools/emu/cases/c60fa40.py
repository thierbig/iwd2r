"""0x60FA40 CScreenCreateChar::UpdateMemorizeDomainSpellsPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 29 of the 37
basic blocks of the original.  ctl-null nulls the first loop button
(arg 2), firing the assertion at 0x60FAB3 (EQUAL(assert)).  The 8
misses are structurally dead: 0x60FAC8, 0x60FB07, 0x60FB39, 0x60FB7B
and 0x60FB99 are the `add esp` tails behind the noreturn UtilAssert
calls, and 0x60FAF1/0x60FB23 (the inlined domain-list Get empty-list
asserts) plus 0x60FB83 (the m_spells head-null assert) are unreachable
because the caller only calls Get under `nIndex < nSpells` (nonempty by
construction); m_pObjectGame==0 faults unmapped at 0x60FB55 anyway.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
