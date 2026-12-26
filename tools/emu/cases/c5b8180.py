"""0x5B8180 CInfGame::CompressContainer: closes the gaps in a container.

From the listing 0x5b8180..0x5b81b8.  Takes the container for itself (no second
try), CGameContainer::CompressContainer, lets it go.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::CompressContainer', 0x5B8180, '?CompressContainer@CInfGame@@QAEXH@Z', ret='void',
    objects={'this': 'CInfGame', 'box': 'CGameContainer'}, args=[('id', 'val')],
    fields={'array': ('this', 0x372C, ('m_cObjectArray',), 0)},
    callees=['GetDeny', 'ReleaseDeny', ('CompressContainer', 'pack', 'thiscall', [])],
    extra={'pack': 0x4801A0, 'pack_ours': ('map', '?CompressContainer@CGameContainer@@QAEXXZ')})
build = accessor.builder(CASE)


def ask(share=0):
    return {'id': 0x30005, 'ret': {'GetDeny': share}, 'out': {'GetDeny': '&box'}}


SETS = {'plain': ask(), 'gone': ask(1), 'bad-id': ask(3), 'held-is-not-retried': ask(4)}
