"""0x425CB0 CBaldurChitin::OnMultiplayerPlayerVisible.

From the listing 0x425cb0..0x425d0d: with an open session that this machine hosts
and a game, FindPlayerLocationByID(id, 0) gives the player's place; a place from 0
to below CMultiplayerSettings::MAX_PLAYERS (the byte in each image) gets its
permissions reset with ResetPermissionsForPlayer(place, 0).
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerPlayerVisible',
    'short': 'OnMultiplayerPlayerVisible',
    'exe': 0x425CB0,
    'ours': ('map', '?OnMultiplayerPlayerVisible@CBaldurChitin@@UAEXI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'chitin': 'CChitin', 'game': 'CInfGame'},
    'globals': {'gchitin': 'chitin'},
    'fields': {
        'network': ('chitin', 0x952, ('cNetwork',), 0),
        'open': ('chitin', 0x1032, ('cNetwork', 'm_bConnectionEstablished'), 1),
        'hosting': ('chitin', 0x1033, ('cNetwork', 'm_bIsHost'), 1),
        'pgame': ('this', 0x1C54, ('m_pObjectGame',), 4),
        'settings': ('game', 0x1BB2, ('m_multiplayerSettings',), 0),
    },
    'args': [('player', 'val')],
    'callees': [
        ('CNetwork::FindPlayerLocationByID', 'find', 'thiscall', ['u32', 'u8']),
        ('CMultiplayerSettings::ResetPermissionsForPlayer', 'reset', 'thiscall', ['u32', 'u8']),
    ],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'find': 0x7A7320,
        'find_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        'reset': 0x518220,
        'reset_ours': ('map', '?ResetPermissionsForPlayer@CMultiplayerSettings@@QAEXHE@Z'),
    },
}
build = accessor.builder(CASE)

def ask(place, **kw):
    out = dict(open=1, hosting=1, pgame='&game', player=0x12345678,
               ret={'CNetwork::FindPlayerLocationByID': place})
    return dict(out, **kw)


SETS = {
    **{'place %d' % n: ask(n) for n in (0, 3, 5, 6, 7, -1, -2, 0x7FFFFFFF)},
    'closed': ask(1, open=0),
    'client': ask(1, hosting=0),
    'no-game': ask(1, pgame=0),
    'high-values': ask(1, open=0x80, hosting=2),
}
