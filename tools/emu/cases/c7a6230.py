"""Case 0x7A6230 -- CNetwork::GetSessionGUID(INT, GUID&).

exe: signed range test (0x7A6234 `test/jl`, 0x7A6238 `cmp/jge`), then the four
dwords of m_pSessionGuid[n] (0x7A6243 lea +0x22A) into the output and TRUE;
out of range returns FALSE and leaves the output alone.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::GetSessionGUID',
    'short': 'session GUID by index, FALSE out of range',
    'exe': 0x7A6230,
    'ours': ('map', '?GetSessionGUID@CNetwork@@QAEEHAAUGUID@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nTotalSessions', 'm_pSessionGuid'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}

GUIDS = [bytes(range(16 * i, 16 * i + 16)) for i in range(1, 5)]


def build(side, inp, pe, addrs, ctx):
    state = dict(m_nTotalSessions=inp.get('total', 3), m_pSessionGuid=GUIDS)
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                      [('nSession', 'val', inp['n']), ('guid', 'ref', b'\xA5' * 16)])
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
