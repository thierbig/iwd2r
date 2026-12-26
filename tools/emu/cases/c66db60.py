"""0x66DB60 CUIControlButtonSpellbookSpell::OnRButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
No set reaches the assertion at 0x66DB8B.
"""
import world

CASE = world.case(0x66DB60, 204, 'CUIControlButtonSpellbookSpell', 'CUIControlButtonSpellbookSpell::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
