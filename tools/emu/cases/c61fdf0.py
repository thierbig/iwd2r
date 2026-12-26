"""0x61FDF0 CUIControlButtonCharGenHatedRaceSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 36
basic blocks of the original.
No set reaches the assertions at 0x61FE0B, 0x61FF4A. No set reaches 0x61FE29
(CGameObjectArray::GetDeny), 0x61FEA7, 0x61FEC8, 0x61FED7, 0x61FEE1, 0x61FEE8,
0x61FEEF, 0x61FEF6, 0x61FEFD, 0x61FF04, 0x61FF0B, 0x61FF12, 0x61FF19, 0x61FF20
and 8 further blocks.
"""
import world

CASE = world.case(0x61FDF0, 457, 'CUIControlButtonCharGenHatedRaceSelection', 'CUIControlButtonCharGenHatedRaceSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 165, 'chitin.m_pEngineCreateChar.m_nTopHatedRace': 2}},
    'draw-1': {'seed': 2, 'set': {'this.m_nID': 182, 'chitin.m_pEngineCreateChar.m_nTopHatedRace': 30}},
    'draw-2': {'seed': 11, 'set': {'this.m_nID': 167, 'chitin.m_pEngineCreateChar.m_nTopHatedRace': 2}},
    'draw-3': {'seed': 17, 'set': {'this.m_nID': 182, 'chitin.m_pEngineCreateChar.m_nTopHatedRace': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
