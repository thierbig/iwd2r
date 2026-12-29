"""0x425710 CBaldurChitin::SetProgressBar.

From the listing 0x425710..0x4257a5: `enabled` equal to 1 marks the engine's
progress bar active and stores `travel`; the caching status of this object gets
all eleven values in order either way; `enabled` equal to 0 initialises the bar,
clears the active mark and stores `travel`.  Any other value does only the middle
part (0x425718 compares with 1, 0x425773 with 0).
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::SetProgressBar',
    'short': 'SetProgressBar',
    'exe': 0x425710,
    'ours': ('map', '?SetProgressBar@CBaldurChitin@@UAEXEHHHEHEHEEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'chitin': 'CChitin'},
    'globals': {'gchitin': 'chitin'},
    'fields': {
        'status': ('this', 0x1D52, ('m_cCachingStatus',), 0),
        'bar': ('chitin', 0x196A, ('cProgressBar',), 0),
        'active': ('chitin', 0x1986, ('cProgressBar', 'm_bProgressBarActivated'), 1),
        'travel': ('chitin', 0x197E, ('cProgressBar', 'm_bTravelActive'), 1),
    },
    'args': [(n, 'val') for n in ('enabled', 'caption', 'copied', 'total', 'btravel', 'parchment',
                                  'waiting', 'reason', 'minibars', 'counter', 'seconds')],
    'callees': [
        ('CCacheStatus::Update', 'update', 'thiscall',
         ['u8', 'u32', 'u32', 'u32', 'u8', 'u32', 'u8', 'u32', 'u8', 'u8', 'u32']),
        ('CProgressBar::Initialize', 'init', 'thiscall', []),
        # the gamepad's copy of the world is dropped with the loading screen
        ('gamepad::ForgetWorld', 'forget', 'cdecl', [], 'ours only'),
    ],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'update': 0x4406B0,
        'update_ours': ('map', '?Update@CCacheStatus@@QAEXEHHHEHEHEEI@Z'),
        'init': 0x78BB60,
        'init_ours': ('map', '?Initialize@CProgressBar@@QAEXXZ'),
        'forget_ours': ('map', '?ForgetWorld@gamepad@platform@@YAXXZ'),
    },
}
build = accessor.builder(CASE)

W = dict(active=0x77, travel=0x66, enabled=1, caption=0x11111, copied=0x22222, total=0x33333,
         btravel=4, parchment=0x55555, waiting=6, reason=0x77777, minibars=8, counter=9,
         seconds=0xAAAAA)
SETS = {
    'on': dict(W),
    'on-no-travel': dict(W, btravel=0),
    'off': dict(W, enabled=0),
    'off-no-travel': dict(W, enabled=0, btravel=0),
    'two': dict(W, enabled=2),
}
