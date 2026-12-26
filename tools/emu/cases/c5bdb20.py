"""0x5BDB20 CInfGame::RemoveCharacterFromFamiliars: one familiar less.

From the listing 0x5bdb20..0x5bdb63.  The first element with the id leaves the list at
+0x38c4 and the answer is true; false when there is none.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case(
    'CInfGame::RemoveCharacterFromFamiliars', 0x5BDB20, '?RemoveCharacterFromFamiliars@CInfGame@@QAEHH@Z', ret='u32',
    fields=engine_rows.portraits(), args=[('id', 'val')],
    lists={'allies': ('this', 0x38A8, ('m_allies',)), 'familiars': ('this', 0x38C4, ('m_familiars',))})
build = accessor.builder(CASE)


def ask(ident, allies=(), familiars=(), party=(1, 2)):
    return {**ids('portrait', *party), 'allies': list(allies), 'familiars': list(familiars), 'id': ident}


SETS = {
    'only': ask(7, [7], [7]), 'first': ask(7, [7, 8, 9], [7, 8]), 'middle': ask(8, [7, 8, 9], [8, 6, 5]),
    'last': ask(9, [7, 8, 9], [5, 6, 9]), 'absent': ask(4, [7, 8], [7, 8]), 'empty': ask(4),
    'twice-goes-once': ask(7, [7, 8, 7], [7, 7]),
}
