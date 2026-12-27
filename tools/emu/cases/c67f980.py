"""0x67F980 CUIControlScrollBarStoreBuyDrinksDrink::OnPageDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus steering; they reach 16
of the 21 basic blocks of the original.
assert-10159 pins chitin.m_pEngineStore 0: the test at 0x67F990 comes
before any deref, so the assert 10159 (0x27AF) arm at 0x67F998 fires.
assert-10017 pins chitin.m_pObjectGame 0: engine is non-NULL so the
page-down change path (new top != m_nTopDrinkStock) runs to the second
engine test at 0x67FA35, passes, then pObjectGame tests NULL at
0x67FA5D before its deref -> assert 10017 (0x2721) at 0x67FA61.
Unreached: 0x67F9AD/0x67FA16/0x67FA4E/0x67FA77 are dead add esp,0x10
tails behind noreturn UtilAssert 0x780C00; 0x67FA39 is the defensive
engine re-check at 0x67FA35 -- the engine was already non-NULL at
entry and nothing in the harness clears it mid-run, so structurally
unreachable.
"""
import world

CASE = world.case(0x67F980, 287, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'assert-10159': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    'assert-10017': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
