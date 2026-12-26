"""0x684F90 CUIControlButtonStoreCloseBag::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 19
basic blocks of the original.
No set reaches the assertions at 0x684FAA, 0x684FF7. No set reaches 0x68502D.
"""
import world

CASE = world.case(0x684F90, 256, 'CUIControlButtonStoreCloseBag', 'CUIControlButtonStoreCloseBag::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
