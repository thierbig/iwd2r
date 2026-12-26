"""0x779AD0 CUIControlButtonJournalAnnotate::OnLButtonDblClk, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
Every block is reached.
Without the fix the function does not exist in our build, and the case fails.
"""
import world

CASE = world.case(0x779AD0, 33, 'CUIControlButtonJournalAnnotate', 'CUIControlButtonJournalAnnotate::OnLButtonDblClk', slot=0x20)

# the other classes whose vtable holds this body in the slot
CLASSES = ('CUIControlButtonCharacterBiographyRevert',
           'CUIControlButtonCharacterBiographyClear',
           'CUIControlButtonCharGenBiography',
           'CUIControlButtonCharGenBiographyClear',
           'CUIControlButtonCharGenBiographyRevert')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 7},
}
SETS.update({f'{cls}-{seed}': {'seed': seed, 'cls': cls} for cls in CLASSES for seed in (0, 1, 4, 7)})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
