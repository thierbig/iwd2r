"""0x6724D0 CScreenStore::OnPortraitLClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 83 of the 115
basic blocks of the original.
"""
import world

CASE = world.case(0x6724D0, 1325, 'CScreenStore', 'CScreenStore::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 14, 'set': {'chitin.cNetwork.m_bIsHost': 0, 'this.m_pMainPanel.0x20': 2}},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'this.m_pMainPanel': 0,
        'arg0': 1,
    }},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 930, 'set': {'this.m_pMainPanel.0x20': 2}},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 1, 'set': {
        'CUIControlBase->InvalidateRect#0.ret': 0,
        'chitin.m_pObjectGame.m_nCharacters': 3,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
