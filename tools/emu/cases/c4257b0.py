"""0x4257B0 CBaldurChitin::BroadcastMultiplayerProgressBarInfo.

From the listing 0x4257b0..0x4257fc: with an open session (the byte exactly 1,
0x4257b5) six values of the engine's progress bar go to the other players through
g_pBaldurChitin's CBaldurMessage.  Every value differs, so a swapped argument shows.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::BroadcastMultiplayerProgressBarInfo',
    'short': 'BroadcastMultiplayerProgressBarInfo',
    'exe': 0x4257B0,
    'ours': ('map', '?BroadcastMultiplayerProgressBarInfo@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': None, 'chitin': 'CChitin', 'baldur': 'CBaldurChitin'},
    'size': {'this': 0x10},
    'globals': {'gchitin': 'chitin', 'gbaldur': 'baldur'},
    'fields': {
        'open': ('chitin', 0x1032, ('cNetwork', 'm_bConnectionEstablished'), 1),
        'seconds': ('chitin', 0x196A, ('cProgressBar', 'm_nSecondsToTimeout'), 4),
        'progress': ('chitin', 0x1976, ('cProgressBar', 'm_nActionProgress'), 4),
        'target': ('chitin', 0x197A, ('cProgressBar', 'm_nActionTarget'), 4),
        'waiting': ('chitin', 0x197F, ('cProgressBar', 'm_bWaiting'), 1),
        'reason': ('chitin', 0x1980, ('cProgressBar', 'm_nWaitingReason'), 4),
        'counter': ('chitin', 0x1985, ('cProgressBar', 'm_bTimeoutVisible'), 1),
        'message': ('baldur', 0x4888, ('m_cBaldurMessage',), 0),
    },
    'callees': [
        ('CBaldurMessage::SendProgressBarStatus', 'send', 'thiscall',
         ['u32', 'u32', 'u8', 'u32', 'u8', 'u32']),
    ],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'send': 0x433BE0,
        'send_ours': ('map', '?SendProgressBarStatus@CBaldurMessage@@QAEEHHEHEI@Z'),
    },
}
build = accessor.builder(CASE)

W = dict(open=1, seconds=0x11111, progress=-2, target=0x33333, waiting=4, reason=0x55555, counter=6)
SETS = {
    'open': dict(W),
    'closed': dict(W, open=0),
    'open-two': dict(W, open=2),
    'zeros': dict(open=1, seconds=0, progress=0, target=0, waiting=0, reason=0, counter=0),
}
