"""0x63F7C0 CUIControlButtonLoadError::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets found by the search reach 22 of the 25 basic blocks of the original:
the top popup with the id 1 (0x63F892: OnErrorButtonClick(m_nID - 1)),
with the id 2 (0x63F853..0x63F890: DismissPopup under a second lock) and
no top popup (0x63F899: OnErrorButtonClick(m_nID - 1)).

2 sets written by hand:
  'other-popup'  the top popup has the id 3: neither case, only unlocked
  'no-engine'    m_pEngineLoad is NULL: the assertion (original line 3101)
                 on both sides

Together 23 of the 25 blocks. Not reached: 0x63F800, the dead add esp
behind the noreturn assert, and 0x63F848, the xor eax, eax behind a test
of a pointer that was tested not to be NULL three instructions before.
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
    'other-popup': {'seed': 0, 'set': {
        'chitin.m_pEngineLoad.m_lPopupStack.count': 1,
        'chitin.m_pEngineLoad.m_lPopupStack.n0.data.m_nID': 3,
    }},
    'no-engine': {'seed': 0, 'set': {'chitin.m_pEngineLoad': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
