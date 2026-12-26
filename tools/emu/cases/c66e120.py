"""0x66E120 CUIControlScrollBarSpellbookKnownSpells::OnScrollDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches the assertion at 0x66E134.
"""
import world

CASE = world.case(0x66E120, 106, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
