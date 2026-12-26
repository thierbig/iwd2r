"""Case 0x7A7280 -- CNetwork::GetRawPlayerID(INT).

exe: m_pPlayerID[n] (+0x74E) whatever the visible flag says.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::GetRawPlayerID',
    'short': 'player id of any slot',
    'exe': 0x7A7280,
    'ours': ('map', '?GetRawPlayerID@CNetwork@@QAEIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pPlayerID', 'm_pbPlayerVisible'),
    'field_mapped': False,
    'extra': {**lib_model.extra('cstring')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, network_fixture.TABLE,
                                      [('nPlayerNumber', 'val', inp['n'])])
    return m


SETS = {f'slot-{n}': dict(n=n) for n in range(network_fixture.PLAYERS)}
