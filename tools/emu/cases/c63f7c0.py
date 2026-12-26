"""0x63F7C0 CUIControlButtonLoadError::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 22 of the 25
basic blocks of the original.
"""
import world

CASE = world.case(0x63F7C0, 274, 'CUIControlButtonLoadError', 'CUIControlButtonLoadError::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 10, 'set': {
        'chitin.m_pEngineLoad.m_lPopupStack.count': 1,
        'chitin.m_pEngineLoad.m_lPopupStack.n0.data.m_nID': 2,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineLoad.m_lPopupStack.count': 1,
        'chitin.m_pEngineLoad.m_lPopupStack.n0.data.m_nID': 1,
    }},
    'draw-2': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_lPopupStack.count': 0,
        'chitin.m_pEngineLoad.m_lPopupStack.n0.data.m_nID': 3,
    }},
    'draw-3': {'seed': 1, 'set': {
        'chitin.m_pEngineLoad.m_lPopupStack.count': 1,
        'chitin.m_pEngineLoad.m_lPopupStack.n0.data.m_nID': 2,
        'OnErrorButtonClick#0.ret': 2,
        'this.m_nID': 3,
    }},
    'draw-4': {'seed': 2, 'set': {
        'chitin.m_pEngineLoad.m_lPopupStack.count': 1,
        'chitin.m_pEngineLoad.m_lPopupStack.n0.data.m_nID': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
