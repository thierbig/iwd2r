"""Case 0x7A7220 -- CNetwork::GetPlayerID(INT).

exe: m_pbPlayerVisible[n] `cmp 1` (0x7A7224) selects m_pPlayerID[n]
(+0x74E), else 0.  Slot 5 has the flag value 2, which is not visible here.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::GetPlayerID',
    'short': 'player id of a visible slot',
    'exe': 0x7A7220,
    'ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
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
