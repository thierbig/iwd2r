"""0x5C1090 CInfGame::GetCharactersControlled: a bit per character this player moves.

From the listing 0x5c1090..0x5c1155.  Bit n is the nth in marching order.
Without a network service (dword g_pChitin+0x96e 0) every sprite counts;
otherwise its owner (CGameObject +0x62) must be the local player (+0x104c).
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::GetCharactersControlled', 0x5C1090, '?GetCharactersControlled@CInfGame@@QAEEXZ', ret='u8',
    chitin=True, objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite'},
    fields={**engine_rows.PARTY, 'a-owner': ('a', 0x62, ('m_remotePlayerID',), 4),
            'b-owner': ('b', 0x62, ('m_remotePlayerID',), 4),
            'service': ('chitin', 0x96E, ('cNetwork', 'm_nServiceProvider'), 4),
            'me': ('chitin', 0x104C, ('cNetwork', 'm_idLocalPlayer'), 4)},
    callees=['GetShare', 'ReleaseShare'])
build = accessor.builder(CASE)


def ask(who, *got, service=1, me=70, **kw):
    return {**take(who, *got, **kw), 'a-owner': 70, 'b-owner': 80, 'service': service, 'me': me}


SETS = {
    'alone': ask([1, 2, 3], '&a', '&b', '&a', service=0), 'mine': ask([1, 2, 3], '&a', '&b', '&a'),
    'theirs': ask([1, 2, 3], '&a', '&b', '&a', me=80), 'none': ask([1, 2], '&a', '&b', me=5),
    'six': ask([1, 2, 3, 4, 5, 6], *['&b', '&a'] * 3), 'nobody': ask([]),
    'held': ask([1, 2], 0, 0, '&a', '&a', answers=[5, 4, 0, 0]),
    'gone': ask([1, 2, 3], '&a', 0, '&a', answers=[0, 1, 0]),
}
