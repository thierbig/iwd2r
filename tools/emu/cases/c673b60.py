"""0x673B60 CScreenStore::CheckEnablePanels, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 40
basic blocks of the original. 0x673b8b 0x673bb5 0x673bdc 0x673c34 0x673c6d 0x673c8f are add-esp after the noreturn UtilAssert 0x780C00 (asserts 0x807/0x809/0x80b/0x834/0x7af/0x203b); 0x673c79 is the line-0x203b assert arm, dead by domination: the loop at 0x673c37 bounds edi to 0..3 (cmp at 0x673ccc/0x673cd1) so its edi<0||edi>=4 guard cannot fail
"""
import world

CASE = world.case(0x673B60, 412, 'CScreenStore', 'CScreenStore::CheckEnablePanels')

SETS = {
    'draw-0': {'seed': 2, 'set': {'this.m_pMainPanel.m_nID': 5}, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 2, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {'this.m_pMainPanel': 0}, 'fix': {}},
    'draw-4': {'seed': 2, 'set': {
        'this.m_pMainPanel.m_nID': 5,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
