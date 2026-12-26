"""Case 0x7A72B0 -- CNetwork::FindPlayerIDByName(const CString&, BOOLEAN).

exe: an empty name returns 0 before any slot is read (0x7A72C2 compare with
"", 0x7A72CC `je`).  Then the FIRST slot with the name decides: with
bInvisible non-zero (0x7A72FE `test/jne`) or the slot's flag non-zero
(0x7A7309 `test/je`) its id, else 0 (0x7A730B back to the zero return); a
later slot of the same name is never looked at.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::FindPlayerIDByName',
    'short': 'player id by name: empty name is nobody, first match decides',
    'exe': 0x7A72B0,
    'ours': ('map', '?FindPlayerIDByName@CNetwork@@QAEIABVCString@@E@Z'),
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
