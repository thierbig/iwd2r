"""0x63A660 CScreenKeymaps::sub_63A660, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 30 of the 30
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63A660, 319, 'CScreenKeymaps', 'CScreenKeymaps::sub_63A660')

SETS = {
    'draw-0': {'seed': 2, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-1': {'seed': 0, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 0}},
    'draw-2': {'seed': 13, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 3}},
    'draw-3': {'seed': 30, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': -1}},
    'draw-4': {'seed': 19, 'set': {'this.m_nPage': 0, 'this.m_nSelectedKeymapIndex': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
