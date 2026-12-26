"""0x693710 CScreenWorld::sub_693710, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 32
basic blocks of the original.
No set reaches 0x69378E, 0x6937DE, 0x69382A, 0x69383E (CUIPanel::GetControl),
0x693847.
"""
import world

CASE = world.case(0x693710, 334, 'CScreenWorld', 'CScreenWorld::sub_693710')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 6, 'set': {
        'this+0x30.GetPanel(0x13).m_bActive': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
    }},
    'draw-5': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
