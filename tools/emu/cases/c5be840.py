"""0x5BE840 CInfGame::FindEmptyItemPersonalInventory: first free backpack place.

From the listing 0x5be840..0x5be8fb.  The backpack is slots 18..41 (24 places,
the word at 0x855128) of the equipment at CGameSprite +0x4ad8; -1 when it is
full, the character is missing or the place in the party is empty.
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::FindEmptyItemPersonalInventory', 0x5BE840, '?FindEmptyItemPersonalInventory@CInfGame@@QAEFF@Z',
    ret='u16', chitin=True, args=[('place', 'val')],
    objects={'this': 'CInfGame', 'a': 'CGameSprite'},
    fields={**engine_rows.PARTY, **{'slot%d' % i: ('a', 0x4AD8 + 4 * i, ('m_equipment', 'm_items', 4 * i), 4)
                                    for i in range(16, 44)}},
    callees=['GetShare', 'ReleaseShare'])
build = accessor.builder(CASE)


def ask(place, *free, answers=0):
    return {**take([1, 2], *['&a'] * 4, answers=answers), 'place': place,
            **{'slot%d' % i: 0 if i in free else 0x500 + i for i in range(16, 44)}}


SETS = {
    'first': ask(0, 18, 20), 'later': ask(1, 30), 'last': ask(0, 41), 'full': ask(0),
    'before-the-pack': ask(0, 16, 17), 'after-the-pack': ask(0, 42), 'all-free': ask(0, *range(16, 44)),
    'gone': ask(0, 18, answers=1), 'held': ask(0, 19, answers=[4, 5, 0]), 'no-such-place': ask(2, 18, answers=3),
}
