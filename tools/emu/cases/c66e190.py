"""0x66E190 CUIControlScrollBarSpellbookKnownSpells::OnPageUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches the assertion at 0x66E1A3.
"""
import world

CASE = world.case(0x66E190, 99, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
