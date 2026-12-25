"""0x7A5720 CNetwork::RemoveInitializeConnection.

exe: under the second critical section (+0xF6A) release the DirectPlay
interface at +0 when there is one and clear the pointer; then
m_bConnectionInitialized (+0x9C) = 0 (0x7A574A).

DirectPlay is gone (docs/adr/0002-single-player-only.md): no code of ours
stores an interface at +0, so the sets hold NULL there, the exe skips the
release, and the lock around nothing is recorded but not compared.
"""
import member_fixture

CASE = {
    'name': 'CNetwork::RemoveInitializeConnection',
    'short': 'clear m_bConnectionInitialized (no DirectPlay interface)',
    'exe': 0x7A5720,
    'ours': ('map', '?RemoveInitializeConnection@CNetwork@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('field_0', 'm_bConnectionInitialized'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'enter_orig': 0x8472CC, 'leave_orig': 0x8472C8},
}

SETS = {
    'initialized': dict(members={'field_0': ('I', 0), 'm_bConnectionInitialized': ('B', 1)}),
    'not-initialized': dict(members={'field_0': ('I', 0), 'm_bConnectionInitialized': ('B', 0)}),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx)
    if side == 'orig':
        for name in ('enter', 'leave'):
            m.add_stub({'name': name, 'kind': 'iat', 'addr': addrs[name + '_orig'],
                        'conv': 'stdcall', 'nargs': 1, 'pop': 4, 'inline_ok': True})
    return member_fixture.record_changes(m, CASE)
