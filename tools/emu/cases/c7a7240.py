"""Case 0x7A7240 -- CNetwork::GetPlayerName(INT, CString&).

exe: m_pbPlayerVisible[n] `cmp 1` (0x7A7244) selects the copy of
m_psPlayerName[n] (0x7A725A), else the output becomes "" (0x7A726B).  Slot 5
has the flag value 2, which is not visible here.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::GetPlayerName',
    'short': 'player name of a visible slot, empty otherwise',
    'exe': 0x7A7240,
    'ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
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
