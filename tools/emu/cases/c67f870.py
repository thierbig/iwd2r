"""0x67F870 CUIControlScrollBarStoreBuyDrinksDrink::OnPageUp, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus steering; they reach 14
of the 19 basic blocks of the original.
assert-10119 pins chitin.m_pEngineStore 0: the test at 0x67F87E comes
before any deref, so the assert 10119 (0x2787) arm at 0x67F884 fires.
assert-10569 pins chitin.m_pObjectGame 0 plus
chitin.m_pEngineStore.m_nTopDrinkItem 4: a non-zero scroll top makes
new top = max(top-arg,0) differ from top (0x67F8C3 je not taken), so
the store + call 0x67FBA0 + passing engine re-test at 0x67F90D reach
the pObjectGame test, which sees NULL at 0x67F935 before its deref ->
assert 10569 (0x2721) at 0x67F939.
Unreached: 0x67F899/0x67F8F1/0x67F926/0x67F94F are dead add esp,0x10
tails behind noreturn UtilAssert 0x780C00; 0x67F911 is the defensive
engine re-check arm -- the engine was already non-NULL at entry and
nothing in the harness clears it mid-run, so structurally unreachable.
"""
import world

CASE = world.case(0x67F870, 261, 'CUIControlScrollBarStoreBuyDrinksDrink', 'CUIControlScrollBarStoreBuyDrinksDrink::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
    'assert-10119': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    'assert-10569': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopDrinkItem': 4,
        'chitin.m_pObjectGame': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
