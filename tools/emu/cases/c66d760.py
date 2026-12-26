"""0x66D760 CUIControlButtonSpellbookSpell::OnLButtonDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x66D760, 121, 'CUIControlButtonSpellbookSpell', 'CUIControlButtonSpellbookSpell::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
