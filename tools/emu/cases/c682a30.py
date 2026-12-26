"""0x682A30 CUIControlButtonStoreStoreSpell::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 30
basic blocks of the original.
No set reaches the assertions at 0x682A65, 0x682B3C.
"""
import world

CASE = world.case(0x682A30, 457, 'CUIControlButtonStoreStoreSpell', 'CUIControlButtonStoreStoreSpell::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 724},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
