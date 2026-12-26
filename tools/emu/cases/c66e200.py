"""0x66E200 CUIControlScrollBarSpellbookKnownSpells::OnPageDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 9
basic blocks of the original.
No set reaches the assertion at 0x66E214.
"""
import world

CASE = world.case(0x66E200, 122, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
