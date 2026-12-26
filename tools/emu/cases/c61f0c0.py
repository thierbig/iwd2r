"""0x61F0C0 CUIControlButtonCharGenColorChoice::GetColorRange, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 23 of the 27
basic blocks of the original.
No set reaches the assertions at 0x61F0D3, 0x61F1E2.
"""
import world

CASE = world.case(0x61F0C0, 322, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::GetColorRange')

SETS = {
    'draw-0': {'seed': 35},
    'draw-1': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nRange': 3}},
    'draw-2': {'seed': 20},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nRange': 3}},
    'draw-6': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_tHairColor.m_nSizeY': 37}},
    'draw-7': {'seed': 20, 'set': {'this.m_nID': 31}},
    'draw-8': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_tHairColor.m_nSizeY': 8}},
    'draw-9': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_tHairColor.m_nSizeY': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
