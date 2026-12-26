"""0x77AB90 CUIControlPortraitBase::ActivateToolTip, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 12
basic blocks of the original.
No set reaches 0x77ABB9, 0x77ABC7.
"""
import world

CASE = world.case(0x77AB90, 171, 'CUIControlPortraitBase', 'CUIControlPortraitBase::ActivateToolTip', slot=0x4c)

# the other classes whose vtable holds this body in the slot
CLASSES = ('CUIControlPortraitInventory',
           'CUIControlPortraitStore',
           'CUIControlPortraitGeneral',
           'CUIControlPortraitWorld')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 7},
}
SETS.update({f'{cls}-{seed}': {'seed': seed, 'cls': cls} for cls in CLASSES for seed in (0, 5, 7)})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
