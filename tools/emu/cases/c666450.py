"""0x666450 CUIControlButtonSinglePlayerModifyCharacterCreate::~CUIControlButtonSinglePlayerModifyCharacterCreate, in a made-up world (tools/emu/world.py).

4 sets; the first three were found by the search in that module, the
last is written by hand. They reach all 8 basic blocks of the original:
'draw-3' has no text lines (m_pText NULL, the je 0x6664A4), the arm the
seeds never take.
"""
import world

CASE = world.case(0x666450, 151, 'CUIControlButtonSinglePlayerModifyCharacterCreate', 'CUIControlButtonSinglePlayerModifyCharacterCreate::~CUIControlButtonSinglePlayerModifyCharacterCreate')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # No text lines: the destructor skips the delete and goes straight to the font.
    'draw-3': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
