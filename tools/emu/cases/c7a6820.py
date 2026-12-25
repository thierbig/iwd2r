"""Case 0x7A6820 -- CNetwork::UnselectSession().

exe: m_bSessionSelected = 0 (+0x121) and m_nSession = -1 (+0x122); the GUID
of the last selection stays.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::UnselectSession',
    'short': 'clear the session selection, keep the GUID',
    'exe': 0x7A6820,
    'ours': ('map', '?UnselectSession@CNetwork@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bSessionEnumerated', 'm_bSessionSelected', 'm_nSession', 'm_nTotalSessions', 'm_guidSession'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    state = dict(inp, m_bSessionEnumerated=1, m_nTotalSessions=3, m_guidSession=b'\xA5' * 16)
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state)
    return m


SETS = {
    'selected': dict(m_bSessionSelected=1, m_nSession=2),
    'nothing-selected': dict(m_bSessionSelected=0, m_nSession=-1),
}
