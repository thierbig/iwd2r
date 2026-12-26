"""0x60E710 CScreenCreateChar::UpdateGenderPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 18
basic blocks of the original.
No set reaches the assertion at 0x60E745.
"""
import world

CASE = world.case(0x60E710, 196, 'CScreenCreateChar', 'CScreenCreateChar::UpdateGenderPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'arg0.GetControl(0x3).m_nID': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
