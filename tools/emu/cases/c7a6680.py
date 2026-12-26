"""Case 0x7A6680 -- CNetwork::SelectSession(INT).

exe: m_bSessionEnumerated non-zero (0x7A6686 `test al,al`), signed range test
(0x7A668E, 0x7A6692), then m_nSession, the GUID copy into m_guidSession
(+0x22A -> +0x66A) and m_bSessionSelected = 1, returning 1.  A refused call
returns 0 and stores nothing.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::SelectSession',
    'short': 'select an enumerated session: index, GUID, flag',
    'exe': 0x7A6680,
    'ours': ('map', '?SelectSession@CNetwork@@QAEEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bSessionEnumerated', 'm_bSessionSelected', 'm_nSession', 'm_nTotalSessions', 'm_pSessionGuid', 'm_guidSession'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}

GUIDS = [bytes(range(16 * i, 16 * i + 16)) for i in range(1, 5)]


def build(side, inp, pe, addrs, ctx):
    state = dict(m_bSessionEnumerated=inp.get('listed', 1), m_nTotalSessions=inp.get('total', 3),
                 m_nSession=-1, m_pSessionGuid=GUIDS, m_guidSession=b'\xA5' * 16)
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                      [('nSession', 'val', inp['n'])])
    return m


SETS = {
    'first': dict(n=0),
    'second': dict(n=1),
    'last': dict(n=2),
    'one-past': dict(n=3),
    'negative': dict(n=-1),
    'int-min': dict(n=-0x80000000),
    'none-listed': dict(n=0, total=0),
    'not-enumerated': dict(n=1, listed=0),
    'enumerated-2': dict(n=1, listed=2),
}
