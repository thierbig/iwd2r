"""0x7A1F00 CNetworkWindow::~CNetworkWindow.

m_bInitialized = 0 (0x7A1F28), then the outgoing list (+0x4A) and the incoming
list (+0x2E) are destroyed, in that order.  The list destructor is recorded with
its receiver; how each build frees its nodes is the list's own affair.
"""
import member_fixture

CASE = {
    'name': 'CNetworkWindow::~CNetworkWindow',
    'short': 'flag cleared, both lists destroyed',
    'exe': 0x7A1F00,
    'ours': ('map', '??1CNetworkWindow@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': 0x88,
    'members': ('m_bInitialized',),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'dtor_orig': 0x7FB298,
              'dtor_ours': ('map', '??1?$CList@PAXPAX@@UAE@XZ')},
}

SETS = {
    'initialized': dict(members={'m_bInitialized': ('B', 1)}),
    'not-initialized': dict(members={'m_bInitialized': ('B', 0)}),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx)
    m.add_stub({'name': 'list dtor', 'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0})
    return member_fixture.record_changes(m, CASE)
