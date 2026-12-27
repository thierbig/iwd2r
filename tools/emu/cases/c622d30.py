"""0x622D30 CUIControlScrollBarCharGenFeats::OnPageUp, in a made-up world (tools/emu/world.py).

5 sets: 4 found by the search in that module, plus neg-1 which plants
m_nTopFeat = -1 and pins arg0 = 9 to prove the zero-extend subtract
(0x622D6B/0x622D72, sets/dec/and clamp 0x622D7A): the exe wraps a negative
member (0xFFFF-9=0xFFF6 at 0x622D87), ours used to clamp to 0 (FIXED in
src).  They reach 7 of the 11 basic blocks of the original.
No set reaches the assertions at 0x622D43, 0x622DA3 (nor the dead
add-esp tails 0x622D58/0x622DB8 behind the noreturn UtilAssert 0x780C00).
"""
import world

CASE = world.case(0x622D30, 172, 'CUIControlScrollBarCharGenFeats', 'CUIControlScrollBarCharGenFeats::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'neg-1': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': -1, 'arg0': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
