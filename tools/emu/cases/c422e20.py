"""0x422E20 CBaldurChitin::GetNumberSoundChannels.

`mov al,0x15; ret`: 21 sound channels, a BYTE.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetNumberSoundChannels',
    'short': 'GetNumberSoundChannels',
    'exe': 0x422E20,
    'ours': ('map', '?GetNumberSoundChannels@CBaldurChitin@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u8',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {},
}

build = accessor.builder(CASE)

SETS = {
    'count': {},
}
