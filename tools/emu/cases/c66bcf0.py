"""0x66BCF0 CScreenSpellbook::ResetSpellInfoPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 28 of the 33
basic blocks of the original.
No set reaches the assertions at 0x66BDC3, 0x66BE3E. No set reaches 0x66BEB2
(CDimm::ReleaseResObject).
"""
import world

CASE = world.case(0x66BCF0, 492, 'CScreenSpellbook', 'CScreenSpellbook::ResetSpellInfoPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
