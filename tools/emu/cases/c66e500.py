"""0x66E500 CUIControlButtonSpellbookSpellInfoIcon::SetSpell, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 24 of the 25
basic blocks of the original.
No set reaches 0x66E652 (CDimm::ReleaseResObject).
"""
import world

CASE = world.case(0x66E500, 401, 'CUIControlButtonSpellbookSpellInfoIcon', 'CUIControlButtonSpellbookSpellInfoIcon::SetSpell')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
