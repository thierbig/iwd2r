"""0x61F0C0 CUIControlButtonCharGenColorChoice::GetColorRange, in a made-up world (tools/emu/world.py).

12 sets; they reach 24 of the 27 basic blocks of the original.
No set reaches 0x61f0e8, 0x61f1e2, 0x61f1f8: dead tails behind the
noreturn UtilAssert 0x780C00 (0x61f1e2 is the exe's twin assert at
source line 14840, laid after the default-arm one at 14837; dead in
the exe too, ours keeps only the live one).
engine-null pins m_pEngineCreateChar NULL -> the 14792 assert
(0x61f0d3, EQUAL(assert)); bad-range pins m_nRange 7 -> the
default-arm assert at 0x61f1cc (line 14837, EQUAL(assert)).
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
    'engine-null': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar': 0}},
    'bad-range': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nRange': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
