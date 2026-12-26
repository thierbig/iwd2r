"""0x679F80 CScreenStore::IsSellItemButtonClickable, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 20 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x679F80, 225, 'CScreenStore', 'CScreenStore::IsSellItemButtonClickable', ret='truth')

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'this.m_lGroupItems.n0.data.m_nCount': 17,
        'this.m_lGroupItems.n1.data.m_nCount': 24,
        'this.m_lGroupItems.n2.data.m_nCount': 6,
    }},
    'draw-1': {'seed': 6, 'set': {
        'this.m_lGroupItems.n0.data.m_nCount': 6,
        'this.m_lGroupItems.n1.data.m_nCount': 15,
        'this.m_lGroupItems.n2.data.m_nCount': 14,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_lGroupItems.n0.data.m_nCount': 26,
        'this.m_lGroupItems.n1.data.m_nCount': 50,
        'this.m_lGroupItems.n2.data.m_nCount': 14,
    }},
    'draw-3': {'seed': 13, 'set': {
        'this.m_lGroupItems.n0.data.m_nCount': 26,
        'this.m_lGroupItems.n1.data.m_nCount': 54,
        'this.m_lGroupItems.n2.data.m_nCount': 35,
    }},
    'draw-4': {'seed': 6, 'set': {
        'this.m_lGroupItems.n0.data.m_nCount': 6,
        'this.m_lGroupItems.n1.data.m_nCount': 15,
        'this.m_lGroupItems.n2.data.m_nCount': 14,
        'this.m_lGroupItems.n2.data.m_bSelected': 1,
        'this.m_pStore.m_header.field_94': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
