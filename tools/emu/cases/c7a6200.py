"""Case 0x7A6200 -- CNetwork::GetSessionName(INT, CString&).

exe: signed range test against 0 (0x7A6204 `test/jl`) and m_nTotalSessions
(0x7A6208 `cmp/jge`), else CString::operator= from m_psSessionName[n]
(0x7A6210 lea +0x12A, 0x7A621C) and TRUE.  Out of range returns FALSE and
leaves the output alone.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::GetSessionName',
    'short': 'session name by index, FALSE out of range',
    'exe': 0x7A6200,
    'ours': ('map', '?GetSessionName@CNetwork@@QAEEHAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nTotalSessions', 'm_psSessionName'),
    'field_mapped': False,
    'extra': {**lib_model.extra('cstring')},
    'returns': 'u8',
}

SESSIONS = {
    'm_nTotalSessions': 3,
    'm_psSessionName': [b'Targos', b'', b'Kuldahar Pass', b'stale'],
}


def build(side, inp, pe, addrs, ctx):
    state = dict(SESSIONS, m_nTotalSessions=inp.get('total', 3))
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                      [('nSession', 'val', inp['n']), ('sName', 'str', b'before')])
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
