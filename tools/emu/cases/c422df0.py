r"""0x422DF0 CBaldurChitin::GetKeyFileName.

Returns the address of a literal (".\Chitin.key").  The addresses never agree
across the images; the characters they hold are compared.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::GetKeyFileName',
    'short': 'GetKeyFileName',
    'exe': 0x422DF0,
    'ours': ('map', '?GetKeyFileName@CBaldurChitin@@UAEPBDXZ'),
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
