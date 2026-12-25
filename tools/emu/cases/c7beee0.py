"""0x7BEEE0 CVidPalette::~CVidPalette

Frees the palette only when the type at +0x14 is 1 (range) and the owner flag
at +0x16 is set (0x7beee0-0x7beef2).
"""

from vid_small import object_case, side_addr, small

CASE = small('CVidPalette::~CVidPalette', 0x7BEEE0,
             '??1CVidPalette@@QAE@XZ',
             'CVidPalette', 0x24, 'void', extra={
    'del': 0x7FC984, 'del_ours': ('map', '??_V@YAXPAX@Z')})


def fixture(m, side, inp, addrs, this, alloc):
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': side_addr(addrs, side, 'del'), 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None]})


build = object_case(0x24, args=(), fixture=fixture)

SETS = {
    'owned-range': dict(mem={0x14: b'\x01\x00\x01'}),
    'owned-null': dict(mem={0x08: b'\x00' * 4, 0x14: b'\x01\x00\x01'}),
    'borrowed-range': dict(mem={0x14: b'\x01\x00\x00'}),
    'resource': dict(mem={0x14: b'\x00\x00\x01'}),
    'other-type': dict(mem={0x14: b'\x01\x01\x01'}),
}
