r"""0x422DE0 CBaldurChitin::GetIniFileName.

Returns the address of a literal (".\Icewind2.ini").  The addresses never agree
across the images; the characters they hold are compared.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetIniFileName',
    'short': 'GetIniFileName',
    'exe': 0x422DE0,
    'ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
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
