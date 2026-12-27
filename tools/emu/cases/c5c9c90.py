"""0x5C9C90 CInfGame::ChangeStoreMarkup, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 44 of the 47
basic blocks of the original. unreached 0x5C9E24 and 0x5C9EBE are the operator-new-returns-NULL arms of the two message allocations (world.py m_new always plants a block, so NULL is not steerable); 0x5C9F1C is the add-esp after the noreturn UtilAssert 0x780C00 (line 0x5B21, already covered at 0x5C9F07 by draw-4); the CMessageStoreDemand arm (0x5C9DDA..0x5C9E26) = a connected client whose SetResRef stub loaded a store (m_pVersion "STORV9.0", m_bLocalCopy set via the opt-in .loaded stack-store key), not hosting, demand still pending
"""
import world

CASE = world.case(0x5C9C90, 823, 'CInfGame', 'CInfGame::ChangeStoreMarkup', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 3, 'set': {'SetResRef#0.loaded': 1}, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 5, 'fix': {}},
    'draw-3': {'seed': 1, 'fix': {}},
    'draw-4': {'seed': 3, 'fix': {}},
    'draw-5': {'seed': 5, 'set': {'GetServerStore#0.ret': 0}, 'fix': {}},
    'draw-6': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-7': {'seed': 18, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
