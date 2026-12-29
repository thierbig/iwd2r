"""0x6437A0 CUIControlButtonMapAreaMap::CenterViewPort, in a made-up world (tools/emu/world.py).

7 sets: 6 found by the search, 1 written by hand; together they reach 36 of the 36
basic blocks of the original.
draw-0..5 (search): field_71E (+0x71E) is set; with a render count of 0 (+0x132) the
full path (view position clamped to the area less the rectangle, SetViewPosition
0x5D11F0, rectangle moved and united, map size 0x7B0BF0, the rectangle scaled by
4/32 with the double-size flag +0xAA, InvalidateRect 0x4D3810, unlock), and with a
render count of 1 only field_764 = pt.
inactive (hand): field_71E is 0: the lock is taken and released, nothing else.
"""


import world

CASE = world.case(0x6437A0, 857, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::CenterViewPort')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.field_71E': 1, 'this.m_nRenderCount': 0, 'arg0.0': 0, 'arg0.4': 0}},
    'draw-1': {'seed': 2, 'set': {'this.field_71E': 1, 'this.m_nRenderCount': 0, 'arg0.0': 50, 'arg0.4': 400}},
    'draw-2': {'seed': 4, 'set': {'this.field_71E': 1, 'this.m_nRenderCount': 0, 'arg0.0': 400, 'arg0.4': 400}},
    'draw-3': {'seed': 6, 'set': {'this.field_71E': 1, 'this.m_nRenderCount': 1, 'arg0.0': 400, 'arg0.4': 0}},
    'draw-4': {'seed': 1, 'set': {'this.field_71E': 1, 'this.m_nRenderCount': 0, 'arg0.0': 0, 'arg0.4': 50}},
    'draw-5': {'seed': 3, 'set': {'this.field_71E': 1, 'this.m_nRenderCount': 0, 'arg0.0': 0, 'arg0.4': 0}},
    'inactive': {'seed': 0, 'set': {'this.field_71E': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
