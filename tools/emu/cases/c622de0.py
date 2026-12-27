"""0x622DE0 CUIControlScrollBarCharGenFeats::OnPageDown, in a made-up world (tools/emu/world.py).

5 sets: 4 found by the search in that module, plus wrap-max which plants
m_nTopFeat = 0x7FF8 and pins arg0 = 9 to prove the plain 16-bit add
(0x622E19 add WORD PTR [esi+0x14ac],ax - no zero-extend, no clamp, the
opposite of sibling OnPageUp 0x622D30): both sides store 0x8001 and hand
32769 to AdjustScrollBar 0x4E4C80.  They reach 7 of the 11 basic blocks
of the original.
No set reaches the assertions at 0x622DF3, 0x622E37 (nor the dead
add-esp tails 0x622E08/0x622E4C behind the noreturn UtilAssert 0x780C00).
"""
import world

CASE = world.case(0x622DE0, 145, 'CUIControlScrollBarCharGenFeats', 'CUIControlScrollBarCharGenFeats::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'wrap-max': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 32760, 'arg0': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
