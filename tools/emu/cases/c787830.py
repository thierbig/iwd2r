"""0x787830 CDimm::PartialServiceRequest, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 32 of the 32
basic blocks of the original. Sets where the resource file is in use: for a file that is gone ours deliberately gives the load up (iwd2r comment in the source), the original keeps it and blocks all other loading.
"""
import world

CASE = world.case(0x787830, 390, 'CDimm', 'CDimm::PartialServiceRequest')

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.m_ppResFiles.0x0.m_nRefCount': 2, 'this.field_CE': 0}},
    'draw-1': {'seed': 5, 'set': {
        'this.m_ppResFiles.0x0.m_nRefCount': 2,
        'this.field_CE': 0,
        'arg1': 238,
        'arg0.m_nID': 239,
        'this.field_D2': 811,
    }},
    'draw-2': {'seed': 7, 'set': {'this.m_ppResFiles.0x0.m_nRefCount': 2}},
    'draw-3': {'seed': 30, 'set': {'this.m_ppResFiles.0x0.m_nRefCount': 2}},
    'draw-4': {'seed': 0, 'set': {'this.m_ppResFiles.0x0.m_nRefCount': 2, 'this.field_274': 0}},
    'draw-5': {'seed': 0, 'set': {'this.m_ppResFiles.0x0.m_nRefCount': 2}},
    'draw-6': {'seed': 1, 'set': {'this.m_ppResFiles.0x0.m_nRefCount': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
