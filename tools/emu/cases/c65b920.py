"""0x65B920 CScreenSave::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original. The 2 misses (0x65b98d, 0x65b9c2) are the
dead add esp,0x10 tails behind the noreturn UtilAssert 0x780c00 — both
assert arms (line 1252 pPanel!=NULL via both inlined-GetTopPopup null
paths, and line 1268 default) DO run on both sides (EQUAL(assert)).
"""
import world

CASE = world.case(0x65B920, 231, 'CScreenSave', 'CScreenSave::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
