"""Case 0x7A7290 -- CNetwork::GetRawPlayerName(INT, CString&).

exe: copies m_psPlayerName[n] (+0x736) whatever the visible flag says.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::GetRawPlayerName',
    'short': 'player name of any slot',
    'exe': 0x7A7290,
    'ours': ('map', '?GetRawPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pPlayerID', 'm_pbPlayerVisible'),
    'field_mapped': False,
    'extra': {**lib_model.extra('cstring')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, network_fixture.TABLE,
                                      [('nPlayerNumber', 'val', inp['n']),
                                       ('sPlayerName', 'str', b'before')])
    return m


SETS = {f'slot-{n}': dict(n=n) for n in range(network_fixture.PLAYERS)}
