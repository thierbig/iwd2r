"""0x4D6CE0 CUIControlEdit::SetActive, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x4D6CE0, 39, 'CUIControlEdit', 'CUIControlEdit::SetActive', slot=0x4)

# the other classes whose vtable holds this body in the slot
CLASSES = ('CUIControlEditMultiLine',
           'CUIControlEditMultiLineScroller',
           'CUIControlEditCharacter',
           'CUIControlEditConnectionWithDefault',
           'CUIControlEditCharGen',
           'CUIControlEditInventoryRequesterAmount',
           'CUIControlEditMultiLineMapNote',
           'CUIControlEditMultiPlayerChat',
           'CUIControlEditSaveName',
           'CUIControlEditSinglePlayerChat',
           'CUIControlEditStoreRequesterAmount',
           'CUIControlEditMultiLineJournalAnnotation',
           'CUIControlEditLua')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
}
SETS.update({f'{cls}-{seed}': {'seed': seed, 'cls': cls} for cls in CLASSES for seed in (0, 2, 1, 3)})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
