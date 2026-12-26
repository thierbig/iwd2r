"""0x622BE0 CUIControlScrollBarCharGenFeats::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 9
basic blocks of the original.
No set reaches the assertions at 0x622BF3, 0x622C3D.
"""
import world

CASE = world.case(0x622BE0, 148, 'CUIControlScrollBarCharGenFeats', 'CUIControlScrollBarCharGenFeats::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 2}},
    'draw-2': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopFeat': 30}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
