"""0x63AA60 CScreenKeymaps::SelectKeymap, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63AA60, 236, 'CScreenKeymaps', 'CScreenKeymaps::SelectKeymap')

SETS = {
    'draw-0': {'seed': 2, 'set': {'this.m_nPage': 0, 'arg0': 0, 'this.m_nSelectedKeymapIndex': 0}},
    'draw-1': {'seed': 5, 'set': {'this.m_nPage': 0, 'arg0': 0, 'this.m_nSelectedKeymapIndex': 3}},
    'draw-2': {'seed': 9, 'set': {'this.m_nPage': 0, 'arg0': 0, 'this.m_nSelectedKeymapIndex': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
