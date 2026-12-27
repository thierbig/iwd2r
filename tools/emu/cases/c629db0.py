"""0x629DB0 CScreenInventory::OnAbilitiesButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module plus a hand-steered pgame-null
set; they reach 20 of the 25 basic blocks of the original. pgame-null
steers the game-NULL path and fires the assertion at 0x629DFA; the run
ends in UtilAssert, so the tail and the error arm stay unreachable.
"""
import world

CASE = world.case(0x629DB0, 353, 'CScreenInventory', 'CScreenInventory::OnAbilitiesButtonClick')

SETS = {
    'draw-0': {'seed': 16},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 19},
    'draw-3': {'seed': 20},
    'pgame-null': {'seed': 21, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
