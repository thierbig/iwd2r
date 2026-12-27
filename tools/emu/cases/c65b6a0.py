"""0x65B6A0 CScreenSave::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 51 of the 55
basic blocks of the original. 0x65B72D dead: eax already proven non-null at 0x65B713/0x65B718 so its re-test can never fail; 0x65B6F8/0x65B773/0x65B7AA are add-esp tails after noreturn UtilAssert 0x780C00; 0x65B860/0x65B875 ride the same translated block as 0x65B856/0x65B873 (QEMU TB-entry hook)
"""
import world

CASE = world.case(0x65B6A0, 630, 'CScreenSave', 'CScreenSave::OnDoneButtonClick')

SETS = {
    'draw-0': {'seed': 26, 'set': {
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
    }, 'fix': {}},
    'draw-1': {'seed': 5, 'fix': {}},
    'draw-2': {'seed': 3, 'set': {
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'CUIControlEdit->GetText#0.ret': b'a.b',
    }, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}, 'fix': {}},
    'draw-4': {'seed': 3, 'set': {'this.m_lPopupStack.n0.data.m_nID': 1}, 'fix': {}},
    'draw-5': {'seed': 3, 'fix': {}},
    'draw-6': {'seed': 3, 'set': {
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'this.m_lPopupStack.n0.data.GetControl(0x3)': 0,
    }, 'fix': {}},
    'draw-7': {'seed': 3, 'set': {
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'CUIControlEdit->GetText#0.ret': b'aux',
    }, 'fix': {}},
    'draw-8': {'seed': 26, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-9': {'seed': 26, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
        'DismissPopup#0.ret': 2,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
