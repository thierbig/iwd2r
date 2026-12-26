"""0x5B7FF0 CInfGame::GetNumGroundSlots: how many items lie in a container.

From the listing 0x5b7ff0..0x5b8036.  The count of its item list (+0x5ba) as a
word; 0 when the container cannot be taken, without a second try.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetNumGroundSlots', 0x5B7FF0, '?GetNumGroundSlots@CInfGame@@QAEFH@Z', ret='u16',
    objects={'this': 'CInfGame', 'box': 'CGameContainer'}, args=[('id', 'val')],
    fields={'array': ('this', 0x372C, ('m_cObjectArray',), 0),
            'items': ('box', 0x5BA, ('m_lstItems', 'm_nCount'), 4)},
    callees=['GetShare', 'ReleaseShare'])
build = accessor.builder(CASE)


def ask(share=0, n=3):
    return {'items': n, 'id': 0x30005, 'ret': {'GetShare': share}, 'out': {'GetShare': '&box'}}


SETS = {'three': ask(), 'none': ask(n=0), 'word': ask(n=0x12345), 'gone': ask(1), 'bad-id': ask(3), 'held-is-not-retried': ask(4)}
