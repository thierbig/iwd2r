"""0x658A60 CUIControlButtonOptionsGameCommand::OnLButtonClick, in a made-up world (tools/emu/world.py).

21 sets, found by the search in that module; they reach 99 of the 140
basic blocks of the original.
No set reaches the assertions at 0x658A97, 0x658ABF, 0x658BF7, 0x658D03,
0x658D7E, 0x658DED, 0x658E64, 0x658EAC, 0x658F63, 0x658FD2, 0x65905A. No set
reaches 0x658B24, 0x658BDA (CInfGame::SynchronousUpdate), 0x658C48
(CScreenOptions::SummonPopup), 0x658C83, 0x658D3E, 0x658DB9, 0x658E28,
0x658F9E, 0x658FCA, 0x658FEA, 0x658FF4, 0x659004 (CGameOptions::CGameOptions),
0x65900B, 0x65900D and 4 further blocks.

Without the fix (0x658E88, the engine is chosen through the screen itself) the
set draw-8 differs.
"""
import world

CASE = world.case(0x658A60, 1702, 'CUIControlButtonOptionsGameCommand', 'CUIControlButtonOptionsGameCommand::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6, 'set': {'this.m_nID': 7, 'this.m_pPanel.m_nID': 13}},
    'draw-1': {'seed': 25, 'set': {'this.m_nID': 6, 'this.m_pPanel.m_nID': 8}},
    'draw-2': {'seed': 5, 'set': {'this.m_nID': 13, 'this.m_pPanel.m_nID': 7}},
    'draw-3': {'seed': 17, 'set': {'this.m_nID': 6, 'this.m_pPanel.m_nID': 13}},
    'draw-4': {'seed': 12, 'set': {'this.m_nID': 9, 'this.m_pPanel.m_nID': 13}},
    'draw-5': {'seed': 0, 'set': {'this.m_nID': 8, 'this.m_pPanel.m_nID': 2}},
    'draw-6': {'seed': 15, 'set': {'this.m_nID': 10, 'this.m_pPanel.m_nID': 2}},
    'draw-7': {'seed': 6, 'set': {'this.m_nID': 11, 'this.m_pPanel.m_nID': 13}},
    'draw-8': {'seed': 10, 'set': {'this.m_nID': 13, 'this.m_pPanel.m_nID': 13}},
    'draw-9': {'seed': 15, 'set': {'this.m_nID': 14, 'this.m_pPanel.m_nID': 2}},
    'draw-10': {'seed': 0, 'set': {'this.m_nID': 6, 'this.m_pPanel.m_nID': 7}},
    'draw-11': {'seed': 15, 'set': {'this.m_nID': 6, 'this.m_pPanel.m_nID': 2}},
    'draw-12': {'seed': 17, 'set': {'this.m_nID': 5, 'this.m_pPanel.m_nID': 13}},
    'draw-13': {'seed': 6, 'set': {'this.m_nID': 11, 'this.m_pPanel.m_nID': 2}},
    'draw-14': {'seed': 1, 'set': {'this.m_nID': 9, 'this.m_pPanel.m_nID': 14}},
    'draw-15': {'seed': 19, 'set': {'this.m_nID': 6, 'this.m_pPanel.m_nID': 2}},
    'draw-16': {'seed': 21, 'set': {'this.m_nID': 2, 'this.m_pPanel.m_nID': 2}},
    'draw-17': {'seed': 21, 'set': {'this.m_nID': 10, 'this.m_pPanel.m_nID': 2}},
    'draw-18': {'seed': 1, 'set': {'this.m_nID': 9, 'this.m_pPanel.m_nID': 8}},
    'draw-19': {'seed': 1, 'set': {
        'this.m_nID': 9,
        'this.m_pPanel.m_nID': 2,
        'CUIControlBase->KillFocus#0.ret': 0,
    }},
    'draw-20': {'seed': 1, 'set': {
        'this.m_nID': 9,
        'this.m_pPanel.m_nID': 13,
        'CUIControlBase->KillFocus#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
