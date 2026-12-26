"""0x5BD650 CInfGame::GetCharacterSlot: the id in a slot (+0x3816).

From the listing 0x5bd650..0x5bd685; a slot outside 0..5 asserts.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case('CInfGame::GetCharacterSlot', 0x5BD650, '?GetCharacterSlot@CInfGame@@QAEHH@Z',
                        ret='u32', fields={**engine_rows.portraits(), **engine_rows.portraits(**engine_rows.FIXED)},
                        args=[('slot', 'val')], callees=['UtilAssert'])
build = accessor.builder(CASE)
SETS = {'slot%d' % i: {**ids('slot', 11, 12, 13, 14, 15), **ids('portrait', 21, 22), 'slot': i}
        for i in range(8)}
SETS['minus-one'] = dict(SETS['slot0'], slot=-1)
