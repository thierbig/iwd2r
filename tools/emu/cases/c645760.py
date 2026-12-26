"""0x645760 CUIControlButtonMapAreaMap::RemoveNote, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 20 of the 27
basic blocks of the original.
No set reaches the assertions at 0x645788, 0x6457B8. No set reaches 0x645822,
0x64583C, 0x64586B.

Left out: the bytes of the list node that is freed.
"""
import world

CASE = world.case(0x645760, 325, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::RemoveNote')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_7BE.count': 1,
        'chitin.m_pEngineMap+0x30.GetPanel(0x2).GetControl(0x23aa0100).m_nID': 1,
        'chitin.m_pEngineMap+0x30.GetPanel(0x2).GetControl(0x7).m_nID': 1,
    }},
    'draw-1': {'seed': 0, 'set': {'this.field_7BE.count': 1}},
    'draw-2': {'seed': 6, 'set': {'this.field_7BE.count': 0}},
    'draw-3': {'seed': 4, 'set': {'this.field_7BE.count': 20}},
    'draw-4': {'seed': 8, 'set': {'this.field_7BE.count': 20}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
