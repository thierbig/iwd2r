"""0x6266E0 CScreenInventory::UpdatePersonalItemStatus, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 21 of the 22
basic blocks of the original (62674c is the dead re-test of a pointer
that GetTailPosition just proved non-NULL).
"""
import world

CASE = world.case(0x6266E0, 159, 'CScreenInventory', 'CScreenInventory::UpdatePersonalItemStatus')

SETS = {
    'draw-0': {'seed': 11, 'fix': {}},
    'draw-1': {'seed': 36, 'fix': {}},
    'draw-2': {'seed': 11, 'set': {'this.m_lPopupStack.count': 1}, 'fix': {}},
    'draw-3': {'seed': 46, 'fix': {}},
    'draw-4': {'seed': 36, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # popup m_nID == 6 -> UpdateAbilitiesPanel (62675c/626763)
    'draw-6': {'seed': 11, 'set': {'this.m_lPopupStack.count': 1,
                                   'this.m_lPopupStack.n0.data': '&p0:CUIPanel', 'p0.m_nID': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
