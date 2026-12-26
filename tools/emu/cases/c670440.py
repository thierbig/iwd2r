"""0x670440 CUIControlButtonStartMenu::OnLButtonClick, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 52 of the 72
basic blocks of the original.
No set reaches the assertions at 0x670456, 0x670547, 0x6705E9, 0x670665,
0x6706EE, 0x670729. No set reaches 0x67049B, 0x6704CA, 0x6704EF
(CScreenCreateChar::StartCreateChar), 0x67056E (CInfGame::NewGame), 0x6705D9,
0x670641, 0x670650, 0x67067A, 0x6706DE, 0x67073E.
"""
import world

CASE = world.case(0x670440, 775, 'CUIControlButtonStartMenu', 'CUIControlButtonStartMenu::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 0}},
    'draw-1': {'seed': 3, 'set': {'this.m_nID': 2}},
    'draw-2': {'seed': 1, 'set': {'this.m_nID': 0, 'chitin.m_pEngineStart.m_nEngineState': 2}},
    'draw-3': {'seed': 0, 'set': {'this.m_nID': 2}},
    'draw-4': {'seed': 2, 'set': {'this.m_nID': 2}},
    'draw-5': {'seed': 7, 'set': {'this.m_nID': 1}},
    'draw-6': {'seed': 19, 'set': {'this.m_nID': 0}},
    'draw-7': {'seed': 8, 'set': {'this.m_nID': 1}},
    'draw-8': {'seed': 11, 'set': {'this.m_nID': 3}},
    'draw-9': {'seed': 2, 'set': {'this.m_nID': 1}},
    'draw-10': {'seed': 1, 'set': {'this.m_nID': 0}},
    'draw-11': {'seed': 2, 'set': {'this.m_nID': 3}},
    'draw-12': {'seed': 0, 'set': {'this.m_nID': 0, 'StartLoad#0.ret': 0}},
    'draw-13': {'seed': 14, 'set': {'this.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
