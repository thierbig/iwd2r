"""0x422BD0 CBaldurChitin::GetIDSSetGameBitDepth.

`mov eax,0xa; ret`: the string-table id of one start-up error
message.  Ours returns the resource.h constant, so the number itself is the
comparison.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetIDSSetGameBitDepth',
    'short': 'GetIDSSetGameBitDepth',
    'exe': 0x422BD0,
    'ours': ('map', '?GetIDSSetGameBitDepth@CBaldurChitin@@UAEIXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {},
}

build = accessor.builder(CASE)

SETS = {
    'id': {},
}
