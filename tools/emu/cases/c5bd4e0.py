"""0x5BD4E0 CInfGame::SetCharacterSlot: puts a character in a free slot.

From the listing 0x5bd4e0..0x5bd52f: true and stored when the slot at +0x3816
is free (-1), false and unchanged otherwise.  A slot outside 0..5 asserts.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case('CInfGame::SetCharacterSlot', 0x5BD4E0, '?SetCharacterSlot@CInfGame@@QAEHHH@Z',
                        ret='u32', fields={**engine_rows.portraits(), **engine_rows.portraits(**engine_rows.FIXED)},
                        args=[('slot', 'val'), ('id', 'val')], callees=['UtilAssert'])
build = accessor.builder(CASE)


def ask(slot, ident, *have):
    return {**ids('portrait', 9), **ids('slot', *have), 'slot': slot, 'id': ident}


SETS = {
    'free': ask(1, 50, 7), 'taken': ask(0, 50, 7), 'last': ask(5, 50, 1, 2, 3, 4, 5),
    'last-taken': ask(5, 50, 1, 2, 3, 4, 5, 6), 'free-with-minus-one': ask(2, -1, 7),
    'same-id': ask(0, 7, 7), 'six-asserts': ask(6, 50, 7), 'seven-asserts': ask(7, 50, 7),
}
