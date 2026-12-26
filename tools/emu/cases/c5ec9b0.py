"""0x5EC9B0 CUIControlButtonJournalAnnotate::OnLButtonUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5EC9B0, 28, 'CUIControlButtonJournalAnnotate', 'CUIControlButtonJournalAnnotate::OnLButtonUp', slot=0x1c)

# the other classes whose vtable holds this body in the slot
CLASSES = ('CUIControlButtonCharacterBiographyRevert',
           'CUIControlButtonCharacterBiographyClear',
           'CUIControlButtonCharGenBiography',
           'CUIControlButtonCharGenBiographyClear',
           'CUIControlButtonCharGenBiographyRevert')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 7},
}
SETS.update({f'{cls}-{seed}': {'seed': seed, 'cls': cls} for cls in CLASSES for seed in (0, 4, 7)})
SETS.update({f'{cls}-disabled': {'seed': 0, 'cls': cls, 'set': {'this.m_bEnabled': 0}}
             for cls in ('CUIControlButtonJournalAnnotate',) + CLASSES})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
