"""0x5C04F0 CInfGame::FindAreaID: is an area with this id loaded.

From the listing 0x5c04f0..0x5c051f: the twelve areas at +0x37e2, the id at
CGameArea +0x422; empty places are passed over.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::FindAreaID', 0x5C04F0, '?FindAreaID@CInfGame@@QAEEI@Z', ret='u8',
    objects={'this': 'CInfGame', 'a': 'CGameArea', 'b': 'CGameArea'}, args=[('id', 'val')],
    fields={**{'area%d' % i: ('this', 0x37E2 + 4 * i, ('m_gameAreas', 4 * i), 4) for i in range(12)},
            'a-id': ('a', 0x422, ('m_nInitialAreaID',), 4), 'b-id': ('b', 0x422, ('m_nInitialAreaID',), 4)})
build = accessor.builder(CASE)


def ask(ident, **places):
    return {**{'area%d' % i: 0 for i in range(12)}, **places, 'a-id': 0x1234, 'b-id': 0x5678, 'id': ident}


SETS = {
    'first': ask(0x1234, area0='&a'), 'last': ask(0x5678, area0='&a', area11='&b'),
    'middle': ask(0x5678, area3='&b'), 'absent': ask(0x9999, area0='&a', area11='&b'),
    'none': ask(0x1234), 'zero': ask(0, area5='&a'),
}
