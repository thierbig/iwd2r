"""0x5B8130 CInfGame::GetContainerType: what kind of container it is.

From the listing 0x5b8130..0x5b8178.  The word at +0x5ca; 0xffff when the
container cannot be taken, without a second try.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetContainerType', 0x5B8130, '?GetContainerType@CInfGame@@QAEGH@Z', ret='u16',
    objects={'this': 'CInfGame', 'box': 'CGameContainer'}, args=[('id', 'val')],
    fields={'array': ('this', 0x372C, ('m_cObjectArray',), 0),
            'type': ('box', 0x5CA, ('m_containerType',), 2)},
    callees=['GetShare', 'ReleaseShare'])
build = accessor.builder(CASE)


def ask(share=0, n=4):
    return {'type': n, 'id': 0x30005, 'ret': {'GetShare': share}, 'out': {'GetShare': '&box'}}


SETS = {'pile': ask(), 'zero': ask(n=0), 'word': ask(n=0xFFFE), 'gone': ask(1), 'bad-id': ask(3), 'held-is-not-retried': ask(4)}
