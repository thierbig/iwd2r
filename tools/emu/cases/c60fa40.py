"""0x60FA40 CScreenCreateChar::UpdateMemorizeDomainSpellsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 37
basic blocks of the original.
No set reaches the assertions at 0x60FAB3, 0x60FAF1, 0x60FB23, 0x60FB83.
"""
import world

CASE = world.case(0x60FA40, 544, 'CScreenCreateChar', 'CScreenCreateChar::UpdateMemorizeDomainSpellsPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
