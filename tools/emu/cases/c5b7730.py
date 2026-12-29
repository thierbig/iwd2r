"""0x5B7730 CInfGame::CanTakeContainerItem, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module (misc07 hand-added); they
reach 21 of the 21 basic blocks of the original.
"""
import world

CASE = world.case(0x5B7730, 282, 'CInfGame', 'CInfGame::CanTakeContainerItem')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {'GetItem#0.ret': 0}, 'fix': {}},
    'draw-3': {'seed': 4, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 10, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # Gold arm: GetItem returns a placed CItem whose cResRef is pinned to
    # b'MISC07' (Task 249 mechanic: CResRef leaves take bytes pins), so the
    # real compare (exe 0x78abb0 / ours CResRef::operator==(const char*))
    # runs over real bytes and takes the TRUE arm.
    'misc07': {'seed': 0,
               'set': {'GetItem#0.ret': '&item07:CItem',
                       'item07.cResRef': b'MISC07\0\0'},
               'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
