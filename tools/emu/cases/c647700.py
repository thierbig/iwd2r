"""0x647700 CScreenMovies::OnPlayButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 21 of the 24
basic blocks of the original.
Missed: 0x647763, 0x6477C2, 0x6477E9 are dead add esp,0x10 tails behind
noreturn UtilAssert calls 0x780C00 (ids 735/745/747).
"""
import world

CASE = world.case(0x647700, 352, 'CScreenMovies', 'CScreenMovies::OnPlayButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
    # GetPanel(2) NULL -> UtilAssert 745 at 0x6477AD
    'assert-panel': {'seed': 1, 'set': {'this+0x30.GetPanel(0x2)': 0}},
    # GetControl(0) NULL on the fabricated panel -> UtilAssert 747 at 0x6477D4
    'assert-text': {'seed': 1, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
