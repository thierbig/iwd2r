"""0x66D7E0 CUIControlButtonSpellbookSpell::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 48 of the 64
basic blocks of the original.
"""
import world

CASE = world.case(0x66D7E0, 893, 'CUIControlButtonSpellbookSpell', 'CUIControlButtonSpellbookSpell::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 8, 'set': {'MemorizeSpell#0.ret': 6}},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 1, 'set': {'this.m_nID': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
