"""0x646410 CUIControlButtonMapNote::SetInactiveRender, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x646410, 88, 'CUIControlButtonMapNote', 'CUIControlButtonMapNote::SetInactiveRender')

SETS = {
    'draw-0': {'seed': 10},
    'draw-1': {'seed': 10, 'set': {'arg0': 0}},
    'draw-2': {'seed': 10, 'set': {'this.m_pPanel.GetControl(0x2).m_pArea': None}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
