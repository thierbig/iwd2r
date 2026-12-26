"""Case 0x7A86E0 -- CNetwork::UncompressMessage(BYTE*, DWORD&).

exe, two arms on the first byte (0x7A8700 `cmp 0xFF`):
- 0xFF (a specific message): big-endian size at +3, block of size + 3, the
  three header bytes copied, inflate +7 (length - 7) into block + 3, result
  size + 3 (0x7A894F);
- otherwise: size at +0, block of exactly that size (0x7A897F), inflate +4
  (length - 4), result size (0x7A8B8E).
Inflate error -5 (no room) frees the block and tries once more with twice the
room (0x7A8812, 0x7A8A51); any other error, or an error on the second try,
asserts.  After a second try that worked a line naming the unpacked size is
formatted and dropped (0x7A8917 / 0x7A8B4F push the size).

The messages are real zlib streams.  Compared: block sizes, the inflate
arguments, frees, every formatted line, the assertion's expression and text,
the returned block with its bytes, and dwSize.  UtilAssert does not return, so
what the exe does behind it is not driven.
"""
import struct
import zlib

import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::UncompressMessage',
    'short': 'unpack a message, once more with twice the room when it does not fit',
    'exe': 0x7A86E0,
    'ours': ('map', '?UncompressMessage@CNetwork@@QAEPAEPAEAAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': (),
    'field_mapped': False,
    'extra': {
        'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        **lib_model.extra('cstring', 'mem', 'uncompress'),
    },
    'returns': 'ptr',
}

TEXT = b'Ten Towns, Targos, Bremen. ' * 9


def message(inp):
    head = bytes([0xFF, 0x4D, 0x73]) if inp['spec'] else b''
    return head + struct.pack('>I', inp.get('room', len(TEXT))) + zlib.compress(TEXT, 7)


def build(side, inp, pe, addrs, ctx):
    data = message(inp)
    m, lib = network_fixture.machine(side, pe, addrs, ctx, CASE, {},
                                     [('pData', 'ref', data),
                                      ('dwSize', 'ref', struct.pack('<I', len(data)))])
    lib.unc = list(inp.get('results', ()))
    size = m.arg_blocks[1][1]

    def fmt(mach, a):
        ret, _rec = lib.s_format(mach, a)
        return ret, [lib.get(a[0])]

    m.add_stub({'name': 'CString::Format', 'kind': 'code', 'addr': addrs['s_format_' + side],
                'conv': 'cdecl', 'nargs': 6, 'pop': 0, 'action': fmt})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None], 'arg_cstr': [False, False, True, True]})
    m.at_end.append(lambda: ['result', [bytes(m.uc.mem_read(m.ret, lib.u32(size)))]])
    return m


SETS = {}
for _arm, _spec in (('plain', 0), ('specific', 1)):
    SETS[_arm + '-fits'] = dict(spec=_spec)
    SETS[_arm + '-room-to-spare'] = dict(spec=_spec, room=0x12345)
    SETS[_arm + '-second-try'] = dict(spec=_spec, room=len(TEXT) - 1)
    SETS[_arm + '-second-try-fails'] = dict(spec=_spec, room=len(TEXT) // 3)
    SETS[_arm + '-bad-data'] = dict(spec=_spec, results=[-3])
    SETS[_arm + '-then-bad-data'] = dict(spec=_spec, results=[-5, -3])
