"""0x426DC0 CBaldurChitin::GetFirstCDRomDrive.

From the listing 0x426dc0..0x426ea8: each bit 0 to 30 of GetLogicalDrives is one
letter from A; the first drive of type 5 (CD-ROM) gives "X:\\".  Without one, or
once the abort byte +0x49B1 is set (read before every letter), the text is empty
(0x426e58).
"""
import accessor
import lib_model
import struct

CASE = {
    'name': 'CBaldurChitin::GetFirstCDRomDrive',
    'short': 'GetFirstCDRomDrive',
    'exe': 0x426DC0,
    'ours': ('map', '?GetFirstCDRomDrive@CBaldurChitin@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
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


# The exe builds the answer in a stack-temp CString and copy-constructs it into
# the sret on return; ours compiles with NRVO and formats straight into the
# sret (src/CBaldurChitin.cpp:2419 sDrive IS the returned object).  lib_model's
# helpers record a 'CString store' whenever put() targets a non-stack cell, so
# the same source-level calls produce one-sided records: ours would log one per
# Format plus one per GetBuffer on the sret, the exe one final s_ctor_copy
# store.  Swap those three helpers for record-free twins with identical
# memory/return behaviour (same fresh-buffer write, same GetBuffer pointer and
# alloc semantics).  The answer text is still compared: the 'at the end' report
# row reads the sret through lib.get on both sides.  Same shape as the
# c4215f0 NRVO-tail divergence (kept, one-sided, equal content).
def _quiet_format(m, a):
    args = list(a[2:])
    text = m.lib._formatted(m.lib.chars(a[1]), lambda: args.pop(0))
    m.uc.mem_write(a[0], struct.pack('<I', m.lib.new_chars(text)))
    return 0, None


def _quiet_getbuffer(m, a):
    text = m.lib.get(a[0])
    ptr = m.lib.new_chars(text, alloc=max(lib_model._signed(a[1]), len(text)))
    m.uc.mem_write(a[0], struct.pack('<I', ptr))
    return m.lib.u32(a[0]), None


def _quiet_ctor_copy(m, a):
    m.uc.mem_write(a[0], struct.pack('<I', m.lib.new_chars(m.lib.get(a[1]))))
    return a[0], None


def _quiet_assign_lit(m, a):
    # the empty tail `sDrive = ""` on ours (operator=(char const*))
    m.uc.mem_write(a[0], struct.pack('<I', m.lib.new_chars(m.lib.chars(a[1]) if a[1] else b'')))
    return a[0], None


_QUIET = {'s_format': _quiet_format,
          's_getbuffer': _quiet_getbuffer,
          's_ctor_copy': _quiet_ctor_copy,
          's_assign_lit': _quiet_assign_lit}


def build(side, inp, pe, addrs, ctx):
    m = accessor._build(CASE, side, inp, pe, addrs, ctx)
    for spec in m.stubs.values():
        quiet = _QUIET.get(spec.get('name'))
        if quiet:
            spec['action'] = quiet
    return m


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
