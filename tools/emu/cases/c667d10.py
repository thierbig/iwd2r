"""0x667D10 CUIControlScrollBarSinglePlayerParties::InvalidateItems, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 23
basic blocks of the original.
No set reaches the assertion at 0x667D3B. No set reaches 0x667DCD
(CScreenSinglePlayer::UpdatePartySelectionPanel), 0x667DD4.
"""
import world

CASE = world.case(0x667D10, 266, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::InvalidateItems')

SETS = {
    'draw-0': {'seed': 4, 'set': {'chitin.m_pEngineSinglePlayer.m_nPartyCount': 3, 'this.m_pPanel.m_nID': 3}},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 10},
    'draw-3': {'seed': 4, 'set': {
        'chitin.m_pEngineSinglePlayer.m_nPartyCount': 54,
        'this.m_pPanel.m_nID': 3,
        'UpdateModifyCharacterPanel#0.ret': 0,
    }},
    'draw-4': {'seed': 4, 'set': {
        'chitin.m_pEngineSinglePlayer.m_nPartyCount': 3,
        'this.m_pPanel.m_nID': 3,
        'chitin.m_pEngineSinglePlayer.m_nTopParty': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
