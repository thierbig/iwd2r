"""0x622C80 CUIControlScrollBarCharGenFeats::OnScrollDown, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 11
basic blocks of the original.
No set reaches the assertions at 0x622C93, 0x622CEA. No set reaches 0x622CD4
(CUIControlScrollBarCharGenFeats::InvalidateItems).
"""
import world

CASE = world.case(0x622C80, 162, 'CUIControlScrollBarCharGenFeats', 'CUIControlScrollBarCharGenFeats::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
