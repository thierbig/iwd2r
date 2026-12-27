"""0x60EB60 CScreenCreateChar::UpdateSkillsPanel, in a made-up world (tools/emu/world.py).

9 sets: 4 draws, top-negative and 4 probes that fire the exe's assertions
(0x60ED27 via pscroll-null, 0x60EE06 via pbtn14-null, 0x60EEA0 via
pbtn15-null, 0x60ED53 via engine-null — the exe INLINES UpdateScrollBar
0x67F640 there). They reach 64 of the 69 basic blocks.
The probes pin the arg receivers as arg0.GetControl(0x68/0xe/0xf) — pins
keyed on the source parameter name silently no-op.

top-negative: m_nTopSkill = -1 is read unsigned (0x60EBFA), so the clamp
makes it 6 on both sides, not 0.

Unreached: the dead tails 0x60ED3C/0x60ED68/0x60EE1B/0x60EEB5 behind the
noreturn UtilAssert 0x780C00, and 0x60EC13 (the clamp's low half, which an
unsigned value never takes).
"""
import world

CASE = world.case(0x60EB60, 1025, 'CScreenCreateChar', 'CScreenCreateChar::UpdateSkillsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'top-negative': {'seed': 0, 'set': {'this.m_nTopSkill': -1}},
    'pscroll-null': {'seed': 0, 'set': {'arg0.GetControl(0x68)': 0}},
    'pbtn14-null': {'seed': 0, 'set': {'arg0.GetControl(0xe)': 0}},
    'pbtn15-null': {'seed': 0, 'set': {'arg0.GetControl(0xf)': 0}},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
