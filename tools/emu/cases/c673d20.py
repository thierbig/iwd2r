"""0x673D20 CScreenStore::ResetMainPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 39 of the 63
basic blocks of the original.
No set reaches the assertions at 0x673DA8, 0x673DCE, 0x673EA1. No set reaches
0x673E04, 0x673E39, 0x673E64 (CScreenStore::UpdateIdentifyItems), 0x673E6B,
0x673E79, 0x673E7F, 0x673E91, 0x673E99, 0x673EB9, 0x673ED7, 0x673EDD, 0x673EE5,
0x673EEE, 0x673EFA and 2 further blocks.
"""
import world

CASE = world.case(0x673D20, 662, 'CScreenStore', 'CScreenStore::ResetMainPanel')

SETS = {
    'draw-0': {'seed': 27, 'set': {'this.m_pMainPanel.m_nID': 2}},
    'draw-1': {'seed': 33},
    'draw-2': {'seed': 0, 'set': {'this.m_pMainPanel.m_nID': 8}},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 10, 'set': {'this.m_pMainPanel.m_nID': 2}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 0, 'set': {'this.m_pMainPanel': 0}},
    'draw-7': {'seed': 27},
    'draw-8': {'seed': 29},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
