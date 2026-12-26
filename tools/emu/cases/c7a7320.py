"""Case 0x7A7320 -- CNetwork::FindPlayerLocationByID(PLAYER_ID, BOOLEAN).

exe: id 0 returns -1 (0x7A7329).  A slot with the id counts when
bInvisible == 1 (0x7A733F `cmp bl,cl`) or its flag == 1 (0x7A7343); otherwise
the search goes on (0x7A734C), so a second slot with the id is found behind a
hidden one.  Flag values other than 1 do not count.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::FindPlayerLocationByID',
    'short': 'slot by id: hidden matches are skipped, not final',
    'exe': 0x7A7320,
    'ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_pPlayerID', 'm_pbPlayerVisible'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    state = {k: network_fixture.TABLE[k] for k in CASE['members']}
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                      [('playerID', 'val', inp['id']),
                                       ('bInvisible', 'val', inp['hidden'])])
    return m


SETS = {
    'visible': dict(id=0x11, hidden=0),
    # the first 0x22 (slot 1) is not visible, the second (slot 4) is
    'twice-hidden-first': dict(id=0x22, hidden=0),
    'twice-any': dict(id=0x22, hidden=1),
    'hidden': dict(id=0x33, hidden=0),
    'hidden-any': dict(id=0x33, hidden=1),
    'hidden-any-2': dict(id=0x33, hidden=2),
    'flag-2': dict(id=0x66, hidden=0),
    'unknown': dict(id=0x77, hidden=1),
    'id-0': dict(id=0, hidden=1),
}
