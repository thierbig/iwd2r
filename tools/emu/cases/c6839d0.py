"""0x6839D0 CUIControlButtonStoreBuyDrinksDrink::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 14
basic blocks of the original.
'no-store' pins m_pEngineStore to 0 so both sides fire the pStore assert
(0x6839FB / ours line 12811).
Still unreachable: 0x683A10 / 0x683A62, dead add-esp tails behind the
noreturn assert.
"""
import world

CASE = world.case(0x6839D0, 208, 'CUIControlButtonStoreBuyDrinksDrink', 'CUIControlButtonStoreBuyDrinksDrink::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 13},
    'no-store': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
