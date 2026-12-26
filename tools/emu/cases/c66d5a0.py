"""0x66D5A0 CUIControlButtonSpellbookSpell::SetSpell, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 27 of the 28
basic blocks of the original.
No set reaches 0x66D708 (CDimm::ReleaseResObject).
"""
import world

CASE = world.case(0x66D5A0, 439, 'CUIControlButtonSpellbookSpell', 'CUIControlButtonSpellbookSpell::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
