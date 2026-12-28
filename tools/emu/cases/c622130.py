"""0x622130 CUIControlButtonCharGenSubRaceSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets reaching 24 of the 24 basic blocks of the original.
deny-retry flips the first GetDeny result to SHARED(4) so the do-while
loop-back to 0x622170 is taken (then SUCCESS(0) on the second call);
row-3 pins this.m_nID to 4 so the jump-table arm 0x622204 (nRow=3) runs.
"""
import world

CASE = world.case(0x622130, 465, 'CUIControlButtonCharGenSubRaceSelection', 'CUIControlButtonCharGenSubRaceSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    'deny-retry': {'seed': 0, 'set': {'GetDeny#0.ret': 4, 'GetDeny#1.ret': 0}},
    'row-3': {'seed': 0, 'set': {'this.m_nID': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
