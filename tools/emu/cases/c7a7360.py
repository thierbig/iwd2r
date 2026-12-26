"""Case 0x7A7360 -- CNetwork::FindPlayerLocationByName(const CString&, BOOLEAN).

exe: an empty name returns -1 (0x7A7372, 0x7A737C).  A slot with the name
counts when bInvisible == 1 (0x7A7398) or its flag == 1 (0x7A739F); otherwise
the search GOES ON (0x7A73A9 `inc esi`), unlike the lookup by name of the id
at 0x7A72B0, so a second player of the same name is found behind a hidden
one.  Flag values other than 1 do not count.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::FindPlayerLocationByName',
    'short': 'slot by name: hidden matches are skipped, not final',
    'exe': 0x7A7360,
    'ours': ('map', '?FindPlayerLocationByName@CNetwork@@QAEHABVCString@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pPlayerID', 'm_pbPlayerVisible'),
    'field_mapped': False,
    'extra': {**lib_model.extra('cstring')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    state = dict(network_fixture.TABLE)
    if inp.get('stale'):
        state.update(m_pPlayerID=[0x11, 0x22, 0x33, 0x44, 0x22, 0x66],
                     m_pbPlayerVisible=[1, 0, 0, 1, 1, 2])
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                      [('sPlayerName', 'str', inp['name']),
                                       ('bInvisible', 'val', inp['hidden'])])
    return m


SETS = {
    'visible': dict(name=b'Drizzt', hidden=0),
    # the first Bruenor (slot 1) is not visible, the second (slot 4) is
    'twice-hidden-first': dict(name=b'Bruenor', hidden=0),
    'twice-any': dict(name=b'Bruenor', hidden=1),
    'hidden': dict(name=b'Wulfgar', hidden=0),
    'hidden-any': dict(name=b'Wulfgar', hidden=1),
    'hidden-any-2': dict(name=b'Wulfgar', hidden=2),
    'flag-2': dict(name=b'Regis', hidden=0),
    'other-case': dict(name=b'drizzt', hidden=1),
    'unknown': dict(name=b'Catti-brie', hidden=1),
    'empty': dict(name=b'', hidden=0),
    # an empty slot that still has an id and is flagged visible
    'empty-stale-slot': dict(name=b'', hidden=1, stale=1),
}
