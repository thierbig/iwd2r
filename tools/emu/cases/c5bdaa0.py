"""0x5BDAA0 CInfGame::AddCharacterToFamiliars: one more familiar.

From the listing 0x5bdaa0..0x5bdb14.  False and unchanged when the id is in the party,
an ally or a familiar already; otherwise it goes to the end of the list at
+0x38c4 and the answer is true.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case(
    'CInfGame::AddCharacterToFamiliars', 0x5BDAA0, '?AddCharacterToFamiliars@CInfGame@@QAEHH@Z', ret='u32',
    fields=engine_rows.portraits(), args=[('id', 'val')],
    lists={'allies': ('this', 0x38A8, ('m_allies',)), 'familiars': ('this', 0x38C4, ('m_familiars',))})
build = accessor.builder(CASE)


def ask(ident, allies=(), familiars=(), party=(1, 2)):
    return {**ids('portrait', *party), 'allies': list(allies), 'familiars': list(familiars), 'id': ident}


SETS = {
    'new': ask(9), 'third': ask(9, [7, 8], [5]), 'in-party': ask(2), 'last-in-party': ask(6, party=(1, 2, 3, 4, 5, 6)),
    'ally': ask(7, [6, 7]), 'familiar': ask(5, [7], [4, 5]), 'no-id': ask(-1, [7]), 'no-id-twice': ask(-1, [-1]),
    'zero': ask(0),
}
