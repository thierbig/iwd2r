"""0x425C10 CBaldurChitin::OnMultiplayerPlayerJoin.

From the listing 0x425c10..0x425c9d: with an open session (g_pChitin+0x1032) that
this machine hosts (+0x1033, any value but 0), the game of this object is marked
as joined (+0x1B94) and g_pBaldurChitin's CBaldurMessage sends the new player,
by name, the version and then the nightmare setting.  The player id is unused.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerPlayerJoin',
    'short': 'OnMultiplayerPlayerJoin',
    'exe': 0x425C10,
    'ours': ('map', '?OnMultiplayerPlayerJoin@CBaldurChitin@@UAEXIABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'chitin': 'CChitin', 'baldur': 'CBaldurChitin',
                'game': 'CInfGame'},
    'globals': {'gchitin': 'chitin', 'gbaldur': 'baldur'},
    'fields': {
        'open': ('chitin', 0x1032, ('cNetwork', 'm_bConnectionEstablished'), 1),
        'hosting': ('chitin', 0x1033, ('cNetwork', 'm_bIsHost'), 1),
        'pgame': ('this', 0x1C54, ('m_pObjectGame',), 4),
        'joined': ('game', 0x1B94, ('m_bAnotherPlayerJoinedGame',), 1),
        'message': ('baldur', 0x4888, ('m_cBaldurMessage',), 0),
    },
    'args': [('player', 'val'), ('name', 'string')],
    'callees': [
        # its CString comes by value: the argument is the character pointer
        ('CBaldurMessage::VersionServer', 'version', 'thiscall', ['cstr']),
        ('CBaldurMessage::SendSettingsNightmareMode', 'nightmare', 'thiscall', ['string']),
    ],
    'extra': {
        **lib_model.extra('cstring'),
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'version': 0x43BD00,
        'version_ours': ('map', '?VersionServer@CBaldurMessage@@QAEEVCString@@@Z'),
        'nightmare': 0x43D3D0,
        'nightmare_ours': ('map', '?SendSettingsNightmareMode@CBaldurMessage@@QAEHABVCString@@@Z'),
    },
}
build = accessor.builder(CASE)

W = dict(open=1, hosting=1, pgame='&game', joined=0, player=0x12345678, name='Ana')
SETS = {
    'host': dict(W),
    'host-no-game': dict(W, pgame=0),
    'closed': dict(W, open=0),
    'client': dict(W, hosting=0),
    'high-values': dict(W, open=2, hosting=0x80, joined=7),
    'no-name': dict(W, name=''),
}
