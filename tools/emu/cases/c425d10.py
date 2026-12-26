"""0x425D10 CBaldurChitin::OnMultiplayerPlayerLeave.

From the listing 0x425d10..0x425e53: nothing without an open session.  The host
(mark exactly 1, 0x425d3e) looks the player up with FindPlayerLocationByID(id,
0) and, unless the answer is -1, resets the permissions of that place, drops the
player from the settings, sends the settings with an empty name and queues the
dropped player.  Any other machine only drops a player it finds.  The host works
on this object's game and message, the others on g_pBaldurChitin's game.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::OnMultiplayerPlayerLeave',
    'short': 'OnMultiplayerPlayerLeave',
    'exe': 0x425D10,
    'ours': ('map', '?OnMultiplayerPlayerLeave@CBaldurChitin@@UAEXIABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'chitin': 'CChitin', 'game': 'CInfGame'},
    'globals': {'gchitin': 'chitin', 'gbaldur': 'this'},
    'fields': {
        'network': ('chitin', 0x952, ('cNetwork',), 0),
        'open': ('chitin', 0x1032, ('cNetwork', 'm_bConnectionEstablished'), 1),
        'hosting': ('chitin', 0x1033, ('cNetwork', 'm_bIsHost'), 1),
        'local': ('chitin', 0x10DC, ('cNetwork', 'm_nLocalPlayer'), 4),
        'pgame': ('this', 0x1C54, ('m_pObjectGame',), 4),
        'message': ('this', 0x4888, ('m_cBaldurMessage',), 0),
        'settings': ('game', 0x1BB2, ('m_multiplayerSettings',), 0),
    },
    'args': [('player', 'val'), ('name', 'string')],
    'callees': [
        ('CNetwork::FindPlayerLocationByID', 'find', 'thiscall', ['u32', 'u8']),
        ('CMultiplayerSettings::ResetPermissionsForPlayer', 'reset', 'thiscall', ['u32', 'u8']),
        ('CUtil::UtilAssert', 'fail', 'cdecl', ['gone', 'gone', 'gone', 'cstr']),
    ('CMultiplayerSettings::OnDropPlayer', 'drop', 'thiscall', ['u32']),
        ('CBaldurMessage::SendFullSettingsToClients', 'send', 'thiscall', ['string']),
        ('CBaldurMessage::AddDroppedPlayer', 'queue', 'thiscall', ['u32']),
    ],
    'extra': {
        **lib_model.extra('cstring'),
        'empty_orig': 0x8C1758,
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'fail': 0x780C00,
        'fail_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'find': 0x7A7320,
        'find_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        'reset': 0x518220,
        'reset_ours': ('map', '?ResetPermissionsForPlayer@CMultiplayerSettings@@QAEXHE@Z'),
        'drop': 0x519270,
        'drop_ours': ('map', '?OnDropPlayer@CMultiplayerSettings@@QAEXI@Z'),
        'send': 0x42B2B0,
        'send_ours': ('map', '?SendFullSettingsToClients@CBaldurMessage@@QAEHABVCString@@@Z'),
        'queue': 0x42D6E0,
        'queue_ours': ('map', '?AddDroppedPlayer@CBaldurMessage@@QAEHI@Z'),
    },
}
build = accessor.builder(CASE)

def ask(where, **kw):
    out = dict(open=1, hosting=1, local=0, pgame='&game', player=0x12345678, name='Ana',
               ret={'CNetwork::FindPlayerLocationByID': where})
    return dict(out, **kw)


SETS = {
    'closed': ask(2, open=0),
    'host': ask(2),
    'host-place-zero': ask(0),
    'host-unknown': ask(-1),
    'host-minus-two': ask(-2),
    # the host's own place is read as a byte (0x425d4b): -1 raises no assertion
    'host-local-none': ask(2, local=-1),
    'client': ask(2, hosting=0),
    'client-unknown': ask(-1, hosting=0),
    'hosting-two': ask(2, hosting=2),
}
