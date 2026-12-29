"""0x5BD530 CInfGame::ClearCharacterSlot, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; the hand-set pair draw-5/
draw-6 pins slot 0's party id and one m_lstGlobalCreatures node to the
same value so the list-walk RemoveAt arm (0x5bd5b3) fires on both
sides.  Together they reach 23 of the 24 basic blocks; the one miss
(0x5bd565) is the dead `add esp,0x10` tail behind the noreturn
UtilAssert of the slot-range check.
"""
import world

CASE = world.case(0x5BD530, 284, 'CInfGame', 'CInfGame::ClearCharacterSlot', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 8, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 2, 'fix': {}},
    'draw-3': {'seed': 18, 'fix': {}},
    'draw-4': {'seed': 37, 'fix': {}},
    'draw-5': {'seed': 0, 'set': {
        'arg0': 0,
        'chitin.m_pObjectGame.m_characters[0]': 12345,
        'chitin.m_pObjectGame.m_lstGlobalCreatures.n0.data': 12345,
    }, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {
        'arg0': 0,
        'chitin.m_pObjectGame.m_characters[0]': 12345,
        'chitin.m_pObjectGame.m_lstGlobalCreatures.count': 1,
        'chitin.m_pObjectGame.m_lstGlobalCreatures.n0.data': 12345,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-7': {'seed': 8, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
