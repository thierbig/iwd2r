r"""0x422E00 CBaldurChitin::GetLogFileName.

Returns the address of a literal (".\Icewind2.log").  The addresses never agree
across the images; the characters they hold are compared.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetLogFileName',
    'short': 'GetLogFileName',
    'exe': 0x422E00,
    'ours': ('map', '?GetLogFileName@CBaldurChitin@@UAEPBDXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'cstr',
    'objects': {'this': 'CBaldurChitin'},
    'extra': {},
}

build = accessor.builder(CASE)

SETS = {
    'name': {},
}
