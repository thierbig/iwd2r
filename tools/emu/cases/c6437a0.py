"""0x6437A0 CUIControlButtonMapAreaMap::CenterViewPort, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 34 of the 36
basic blocks of the original.
No set reaches 0x6437DF, 0x6437F0.
"""
import world

CASE = world.case(0x6437A0, 857, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::CenterViewPort')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.field_71E': 1,
        'this.m_nRenderCount': 0,
        'arg0.0x0': 0,
        'arg0.0x4': 0,
    }},
    'draw-1': {'seed': 2, 'set': {
        'this.field_71E': 1,
        'this.m_nRenderCount': 0,
        'arg0.0x0': 400,
        'arg0.0x4': 400,
    }},
    'draw-2': {'seed': 3, 'set': {
        'this.field_71E': 1,
        'this.m_nRenderCount': 1,
        'arg0.0x0': 50,
        'arg0.0x4': 400,
    }},
    'draw-3': {'seed': 4, 'set': {
        'this.field_71E': 1,
        'this.m_nRenderCount': 0,
        'arg0.0x0': 400,
        'arg0.0x4': 400,
    }},
    'draw-4': {'seed': 5, 'set': {
        'this.field_71E': 1,
        'this.m_nRenderCount': 0,
        'arg0.0x0': 50,
        'arg0.0x4': 50,
    }},
    'draw-5': {'seed': 1, 'set': {
        'this.field_71E': 1,
        'this.m_nRenderCount': 0,
        'arg0.0x0': 0,
        'arg0.0x4': 0,
    }},
    'draw-6': {'seed': 6, 'set': {
        'this.field_71E': 1,
        'this.m_nRenderCount': 0,
        'arg0.0x0': 50,
        'arg0.0x4': 400,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
