"""0x634DD0 CUIControlButtonInventoryHistoryAbilities::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 10
basic blocks of the original.
No set reaches the assertion at 0x634DF8.
"""
import world

CASE = world.case(0x634DD0, 159, 'CUIControlButtonInventoryHistoryAbilities', 'CUIControlButtonInventoryHistoryAbilities::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
