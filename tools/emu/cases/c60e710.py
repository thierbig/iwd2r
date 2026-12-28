"""0x60E710 CScreenCreateChar::UpdateGenderPanel, in a made-up world (tools/emu/world.py).

5 sets; they reach 16 of the 18 basic blocks of the original.
'null-control' pins arg0.GetControl(0x2) to NULL so the
pGender != NULL assert at 0x60e745 fires on both sides (orig
UtilAssert id 0x111b = __LINE__ 4379; ours its own id; both lanes
end ('assert',) and compare EQUAL(assert)).  The switch default
itself is already reached (draw-1 pins GetControl(0x3).m_nID = 0,
which underflows the m_nID-2 jump-table bound check); no set reaches
0x60e75a / 0x60e793, the dead `add esp,0x10` tails behind the two
noreturn UtilAssert 0x780c00 calls (pGender assert, switch default
pushing 0x307f = __LINE__ 12415).
"""
import world

CASE = world.case(0x60E710, 196, 'CScreenCreateChar', 'CScreenCreateChar::UpdateGenderPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'arg0.GetControl(0x3).m_nID': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'null-control': {'seed': 0, 'set': {'arg0.GetControl(0x2)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
