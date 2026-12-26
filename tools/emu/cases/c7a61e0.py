"""Case 0x7A61E0 -- CNetwork::GetPasswordRequiredForSelectedSession().

exe: signed range test of m_nSession (0x7A61E6 `test/jl`, 0x7A61EA `cmp/jge`
against m_nTotalSessions), then the raw byte m_pbSessionPasswordRequired[n]
(0x7A61F2, +0x62A); 0 out of range.  Flag value 2 must come back as 2.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::GetPasswordRequiredForSelectedSession',
    'short': 'password flag of the selected session',
    'exe': 0x7A61E0,
    'ours': ('map', '?GetPasswordRequiredForSelectedSession@CNetwork@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nSession', 'm_nTotalSessions', 'm_pbSessionPasswordRequired'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    state = dict(m_nSession=inp['n'], m_nTotalSessions=inp.get('total', 3),
                 m_pbSessionPasswordRequired=[0, 1, 2, 1])
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state)
    return m


SETS = {
    'first': dict(n=0),
    'second': dict(n=1),
    'last': dict(n=2),
    'one-past': dict(n=3),
    'negative': dict(n=-1),
    'int-min': dict(n=-0x80000000),
    'none-listed': dict(n=0, total=0),
}
