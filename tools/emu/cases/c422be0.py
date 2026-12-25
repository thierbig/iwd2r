"""0x422BE0 CBaldurChitin::GetIDSBadDeskTopBitDepth.

`mov eax,0xb; ret`: the string-table id of one start-up error
message.  Ours returns the resource.h constant, so the number itself is the
comparison.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetIDSBadDeskTopBitDepth',
    'short': 'GetIDSBadDeskTopBitDepth',
    'exe': 0x422BE0,
    'ours': ('map', '?GetIDSBadDeskTopBitDepth@CBaldurChitin@@UAEIXZ'),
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
