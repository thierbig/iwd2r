"""0x667D10 CUIControlScrollBarSinglePlayerParties::InvalidateItems, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 20 of the 23
basic blocks of the original.
No set reaches the assertion at 0x667D3B.
"""
import world

CASE = world.case(0x667D10, 266, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::InvalidateItems')

SETS = {
    'draw-0': {'seed': 110},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0, 'set': {'this.m_pPanel.m_nID': 3}},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer.m_nPartyCount': 3, 'this.m_pPanel.m_nID': 3}},
    'draw-5': {'seed': 1, 'set': {
        'chitin.m_pEngineSinglePlayer.m_nTopParty': 4,
        'chitin.m_pEngineSinglePlayer.m_nPartyCount': 53,
        'this.m_pPanel.m_nID': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
