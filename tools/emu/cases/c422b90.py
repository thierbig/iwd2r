"""0x422B90 CBaldurChitin::GetIDSOpenGLDll.

`mov eax,0x7; ret`: the string-table id of one start-up error
message.  Ours returns the resource.h constant, so the number itself is the
comparison.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetIDSOpenGLDll',
    'short': 'GetIDSOpenGLDll',
    'exe': 0x422B90,
    'ours': ('map', '?GetIDSOpenGLDll@CBaldurChitin@@UAEIXZ'),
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
