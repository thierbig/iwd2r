"""0x6813C0 CUIControlButtonStoreStoreItem::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 20
basic blocks of the original.
No set reaches the assertion at 0x6813D9. No set reaches 0x68145A, 0x6814AE.
"""
import world

CASE = world.case(0x6813C0, 307, 'CUIControlButtonStoreStoreItem', 'CUIControlButtonStoreStoreItem::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 352},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
