"""0x60FDB0 CScreenCreateChar::UpdateAlignmentPanel, in a made-up world (tools/emu/world.py).

4 sets; they reach 23 of the 24 basic blocks of the original.
'alignment-null' pins arg0.GetControl(0x2) to a zeroed mapped block
(0x20000000) so the alignment switch reads m_nID = 0 at [ret+0xa] and takes
the jump-table bounds guard straight to the switch default's UTIL_ASSERT(FALSE)
at 0x60FE28 (exe __LINE__ 0x2ef6 = 12022) both sides -> EQUAL(assert); same
recipe as 60E7F0's done-button-null, but the control must NOT be NULL: the
exe dereferences [esi+0xa] at 0x60FDF2 before the range check, so a NULL
ret faults the original (NULL verdict, no contract).
0x60FE3E is the dead add esp,0x10 behind the noreturn UtilAssert 0x780C00,
structurally dark.
"""
import world

CASE = world.case(0x60FDB0, 265, 'CScreenCreateChar', 'CScreenCreateChar::UpdateAlignmentPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'alignment-null': {'seed': 0, 'set': {'arg0.GetControl(0x2)': 0x20000000}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
