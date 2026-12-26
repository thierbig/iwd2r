"""CVidMode::CheckResults3d(int) -- exe 0x7BEA80.

With a nonzero argument, drains glGetError (at most 255 calls) and returns
FALSE when there was an error.  The exe also formats "%s: %d occurences" lines
into strings that go nowhere; the case compares them by content (`Format`),
which pins the error names and the counting.
"""
import struct

import lib_model
from vid3d_fixture import Fixture, draw_case

NAMES = ('glGetError',)
CASE = draw_case(0x7BEA80, 'CVidMode::CheckResults3d', '?CheckResults3d@CVidMode@@QAEHH@Z', 'thiscall',
                 NAMES, 'u32', extra=lib_model.extra('cstring'))

SETS = {
    'off': {'rc': 0, 'errors': [0x500]},
    'clean': {'rc': 1, 'errors': []},
    'each_twice': {'rc': 1, 'errors': [e for e in (0x500, 0x501, 0x502, 0x503, 0x504, 0x505, 0x506) for _ in '12']},
    'single_each': {'rc': 1, 'errors': [0x505, 0x504, 0x503, 0x502, 0x501, 0x500, 7]},
    'one': {'rc': 5, 'errors': [0x502]},
    'alternating': {'rc': 1, 'errors': [0x500, 0x500, 0x500, 0x501, 0x500, 0x502, 0x502]},
    'never_ends': {'rc': 1, 'errors': [0x501] * 300},
    'below_range': {'rc': 1, 'errors': [0x4FF, 0x4FF]},
}


class _Lib(lib_model.Lib):
    def s_format(self, m, a):
        super().s_format(m, a)
        return 0, [self.get(a[0])]


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, (), 'thiscall', this=0x100, args=[('rc', struct.pack('<i', inp['rc']), 'val')])
    lib = _Lib(f.m, side, addrs)
    if side == 'orig':
        f.put(0x8C1758, '<I', lib.empty)                 # afxEmptyString, copied by the inline constructor
    errors = list(inp['errors'])
    f.stub('glGetError', action=lambda _f, _a: (errors.pop(0) if errors else 0, []))
    return f.m
