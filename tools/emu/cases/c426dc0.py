"""0x426DC0 CBaldurChitin::GetFirstCDRomDrive.

From the listing 0x426dc0..0x426ea8: each bit 0 to 30 of GetLogicalDrives is one
letter from A; the first drive of type 5 (CD-ROM) gives "X:\\".  Without one, or
once the abort byte +0x49B1 is set (read before every letter), the text is empty
(0x426e58).
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::GetFirstCDRomDrive',
    'short': 'GetFirstCDRomDrive',
    'exe': 0x426DC0,
    'ours': ('map', '?GetFirstCDRomDrive@CBaldurChitin@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'ret': 'gone',
    'objects': {'this': 'CBaldurChitin'},
    'fields': {'abort': ('this', 0x49B1, ('field_49B1',), 1)},
    'args': [('text', 'string')],
    'callees': [
        ('GetLogicalDrives', 'drives', 'win32', []),
        ('GetDriveTypeA', 'kind', 'win32', ['cstr']),
    ],
    'extra': {
        **lib_model.extra('cstring'),
        'empty_orig': 0x8C1758,
        'drives': 0x8472D8,
        'drives_ours': ('map', '?GetLogicalDrives@@YAIXZ'),
        'kind': 0x8472E0,
        'kind_ours': ('map', '?GetDriveTypeA@@YAIPBD@Z'),
    },
}
build = accessor.builder(CASE)


def ask(mask, cd='', **kw):
    kinds = {bytes([ord(c)]) + b':\\': 5 for c in cd}
    return dict(dict(abort=0, text='', ret={
        'GetLogicalDrives': mask, 'GetDriveTypeA': lambda a: kinds.get(a[0], 3)}), **kw)


SETS = {
    'first-of-two': ask(0b111100, 'DE'),
    'only-cd': ask(0b1000, 'D'),
    'letter-a': ask(1, 'A'),
    # no CD drive: every present drive is tried, the text is empty
    'no-cd': ask(0b100100),
    'no-drives': ask(0),
    'not-present': ask(0b100, 'D'),
    'bit-30': ask(1 << 30, '_'),
    'bit-31': ask(1 << 31, '`'),
    'aborted': ask(0b1100, 'D', abort=1),
}
