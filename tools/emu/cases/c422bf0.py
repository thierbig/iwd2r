"""0x422BF0 CBaldurChitin::GetIDSWindowsFonts.

`mov eax,0xc; ret`: the string-table id of one start-up error
message.  Ours returns the resource.h constant, so the number itself is the
comparison.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetIDSWindowsFonts',
    'short': 'GetIDSWindowsFonts',
    'exe': 0x422BF0,
    'ours': ('map', '?GetIDSWindowsFonts@CBaldurChitin@@UAEIXZ'),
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
