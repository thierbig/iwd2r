"""0x621480 CUIControlTextDisplayCharGenPortraits::OnItemSelected, in a made-up world (tools/emu/world.py).

6 sets; they reach 9 of the 11 basic blocks of the original.
'null-engine' plants chitin.m_pEngineCreateChar = 0 so the
pCreateChar != NULL assert at 0x621493 fires on both sides (orig
UtilAssert id 0x3f4c = __LINE__ 16204; ours its own id; both lanes
end ('assert',) and compare EQUAL(assert)).  No set reaches
0x6214a8 / 0x6214ce, the dead `add esp,0x10` tails behind the two
noreturn UtilAssert 0x780c00 calls (pCreateChar assert and the
m_nID switch default at 0x6214b8, which pushes 0x3f59 = __LINE__
16217).
"""
import world

CASE = world.case(0x621480, 120, 'CUIControlTextDisplayCharGenPortraits', 'CUIControlTextDisplayCharGenPortraits::OnItemSelected')

SETS = {
    'draw-0': {'seed': 986},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
    'null-engine': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
