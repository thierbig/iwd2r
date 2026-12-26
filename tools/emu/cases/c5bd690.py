"""0x5BD690 CInfGame::GetCharacterSlotFromId: the slot of a character.

From the listing 0x5bd690..0x5bd6ae: the first of the six ids at +0x3816 that
equals the asked one, -1 when none does; an id of -1 finds the first free slot.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case('CInfGame::GetCharacterSlotFromId', 0x5BD690,
                        '?GetCharacterSlotFromId@CInfGame@@QAEHH@Z', ret='u32',
                        fields=engine_rows.portraits(**engine_rows.FIXED), args=[('id', 'val')])
build = accessor.builder(CASE)
SETS = {'id%d' % i: {**ids('slot', 100, 101, 102, 103), 'id': i} for i in (99, 100, 103, -1)}
SETS['full'] = {**ids('slot', 1, 2, 3, 4, 5, 6), 'id': -1}
SETS['last'] = {**ids('slot', 1, 2, 3, 4, 5, 6), 'id': 6}
SETS['twice'] = {**ids('slot', 7, 8, 7), 'id': 7}
