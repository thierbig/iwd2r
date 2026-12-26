"""0x639A50 CScreenKeymaps::UpdateMainPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 53 of the 53
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x639A50, 876, 'CScreenKeymaps', 'CScreenKeymaps::UpdateMainPanel', real=('CInfGame::sub_5A9780',))

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 0}},
    'draw-1': {'seed': 0, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-2': {'seed': 3, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 3}},
    'draw-3': {'seed': 28, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 3}},
    'draw-4': {'seed': 6, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
