"""0x66D760 CUIControlButtonSpellbookSpell::OnLButtonDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x66D760, 121, 'CUIControlButtonSpellbookSpell', 'CUIControlButtonSpellbookSpell::OnLButtonDown', slot=0x18)

# the other classes whose vtable holds this body in the slot
CLASSES = ('CUIControlButtonWorldContainerSlot',)

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 20},
}
SETS.update({f'{cls}-{seed}': {'seed': seed, 'cls': cls} for cls in CLASSES for seed in (5, 0, 1, 13, 20)})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
