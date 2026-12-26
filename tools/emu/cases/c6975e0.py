"""0x6975E0 CUIControlButtonWorldContainerIcon::Render, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 22 of the 28
basic blocks of the original.
No set reaches the assertions at 0x6976CA, 0x6976E7. No set reaches 0x69764A
(CResRef::operator!=), 0x6976B8.
"""
import world

CASE = world.case(0x6975E0, 505, 'CUIControlButtonWorldContainerIcon', 'CUIControlButtonWorldContainerIcon::Render')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_bActive': 1,
        'this.m_nRenderCount': 0,
        'arg0': 1,
        'this.m_resRef': b'ICON',
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.m_bActive': 0,
        'this.m_nRenderCount': 0,
        'arg0': 1,
        'this.m_resRef': b'',
    }},
    'draw-2': {'seed': 3, 'set': {
        'this.m_bActive': 1,
        'this.m_nRenderCount': 2,
        'arg0': 0,
        'this.m_resRef': b'ICON',
    }},
    'draw-3': {'seed': 8, 'set': {
        'this.m_bActive': 0,
        'this.m_nRenderCount': 1,
        'arg0': 1,
        'this.m_resRef': b'ICON',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
