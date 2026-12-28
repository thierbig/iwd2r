"""0x77AB90 CUIControlPortraitBase::ActivateToolTip, in a made-up world (tools/emu/world.py).

15 sets (3 search draws + the 4 sibling classes sharing vtable slot 0x4c x
the same 3 seeds); they reach 10 of the 12 basic blocks of the original.
0x77ABB9 is dead: the inlined CInfGame::GetCharacterId bounds check leaves
complementary branches jge 0x77ac37 (return INVALID) / jl 0x77abbd (index),
so nothing falls through into its mov esi,edx. 0x77ABC7 is the TB-start
counter artifact: entered mid-TB by fallthrough from 0x77abc0, provably
executed whenever the portrait id is valid (--one trace: GetShare 0x599a50
takes that id, SetCharacterToolTip 0x706720 + ReleaseShare 0x599e70 fire on
both sides). The exe inlines GetCharacterId here (cmp cx,[pGame+0x3846]
signed, portraits at [pGame+0x382e]); ours calls it out-of-line
(src/CInfGame.cpp) - arm-for-arm same. Ours' twins: base
src/CUIControlFactory.cpp:3660, store src/CScreenStore.cpp:8185.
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
