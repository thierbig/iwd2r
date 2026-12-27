"""0x609750 CScreenCreateChar::ResetCustomSoundsPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module plus a hand-steered pgame-null
set; they reach 19 of the 24 basic blocks of the original. pgame-null
steers the game-NULL path and fires the assertion at 0x60978D; the run
ends in UtilAssert, so the later same-gate assertions stay unreachable.
"""
import world

CASE = world.case(0x609750, 419, 'CScreenCreateChar', 'CScreenCreateChar::ResetCustomSoundsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'pgame-null': {'seed': 4, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
