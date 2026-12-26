"""Case 0x7A8250 -- CNetwork::SendMessage_(const CString&, DWORD, BYTE*, DWORD).

exe, up to the DirectPlay call:
- m_nServiceProvider == 0 returns 1 at once (0x7A825C), the single player path;
- without SEND_ALL_PLAYERS (0x7A8275 `test bh,1`) the receiver is looked up by
  name, hidden players only with SEND_JOINING_PLAYERS (0x7A8370 `test bh,8`);
  an empty or unknown name, a hidden player or id 0 returns 0 before the
  buffer is touched (0x7A8381, 0x7A83CC, 0x7A842B);
- without SEND_RAW (0x7A8289 `test bh,4`) and from 0x80 bytes on (0x7A8292)
  the message is compressed at level 7 into STATIC_MESSAGE_BUFFER + 4 with a
  capacity of size + 16 and its size stored big-endian in front (0x7A8337);
  a capacity over 0x8000 (0x7A82A1) and a compression error each assert.
- with no DirectPlay object (0x7A833C) the result is 0.

SKIP-MP: the sends behind the DirectPlay pointer (0x7A8345-0x7A84D0) do not
exist in ours (ADR 0002), so the pointer is NULL in every set.

CUtil::Compress is a stub that compares the destination offset, the capacity,
the message bytes and the level and writes a marker; the buffer compares as
bytes.  UtilAssert ends the run; expression and text compare, the line
numbers differ by design.  In `pack-error` the expression is masked: the exe
prints `err == Z_OK` (0x8B9E28), ours `err == 0`, the same test in other words.
"""
import struct

import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::SendMessage_',
    'short': 'receiver lookup and compression up to the missing DirectPlay object',
    'exe': 0x7A8250,
    'ours': ('map', '?SendMessage_@CNetwork@@QAEEABVCString@@IPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_nServiceProvider', 'm_psPlayerName', 'm_pPlayerID', 'm_pbPlayerVisible'),
    'field_mapped': False,
    'extra': {
        'buf_orig': 0x8FB9D4, 'buf_ours': ('map', '?STATIC_MESSAGE_BUFFER@CNetwork@@2PAEA'),
        'compress_orig': 0x780AD0, 'compress_ours': ('map', '?Compress@CUtil@@SAHPAEPAIPBEIH@Z'),
        'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        **lib_model.extra('cstring'),
    },
    'image': [{'name': 'STATIC_MESSAGE_BUFFER', 'orig': 0x8FB9D4,
               'ours': ('map', '?STATIC_MESSAGE_BUFFER@CNetwork@@2PAEA'), 'size': 0x10}],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    data = bytes((7 * i + 3) & 0xFF for i in range(0x100))
    state = dict(network_fixture.TABLE, m_nServiceProvider=inp.get('provider', 1))
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                      [('sPlayerName', 'str', inp.get('name', b'')),
                                       ('dwFlags', 'val', inp['flags']),
                                       ('pData', 'ref', data), ('dwSize', 'val', inp['size'])])
    buf = addrs['buf_' + side]
    m.uc.mem_write(buf, b'\xA5' * 0x10)

    def compress(mach, a):
        dst, plen, src, size, level = a
        room, = struct.unpack('<I', mach.uc.mem_read(plen, 4))
        mach.uc.mem_write(dst, b'PACKED')
        mach.uc.mem_write(plen, struct.pack('<I', 6))
        return inp.get('err', 0), [dst - buf, room, mach._norm(src),
                                   bytes(mach.uc.mem_read(src, min(size, len(data)))), size, level]

    m.add_stub({'name': 'CUtil::Compress', 'kind': 'code', 'addr': addrs['compress_' + side],
                'conv': 'cdecl', 'nargs': 5, 'pop': 0, 'action': compress})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0 if 'err' in inp else None, None],
                'arg_cstr': [False, False, 'err' not in inp, 'err' not in inp]})
    return m


ALL, RAW, JOINING = 0x100, 0x400, 0x800

SETS = {
    'single-player': dict(provider=0, flags=0, size=200),
    'visible-short': dict(name=b'Drizzt', flags=0, size=127),
    'visible-128': dict(name=b'Drizzt', flags=0, size=128),
    'visible-raw': dict(name=b'Drizzt', flags=RAW, size=200),
    'hidden': dict(name=b'Wulfgar', flags=0, size=200),
    'hidden-joining': dict(name=b'Wulfgar', flags=JOINING, size=200),
    'twice-hidden-first': dict(name=b'Bruenor', flags=0, size=200),
    'flag-2': dict(name=b'Regis', flags=0, size=200),
    'unknown': dict(name=b'Catti-brie', flags=0, size=200),
    'empty': dict(name=b'', flags=0, size=200),
    'empty-joining': dict(name=b'', flags=JOINING, size=200),
    'all': dict(name=b'', flags=ALL, size=256),
    'all-raw': dict(name=b'', flags=ALL | RAW, size=256),
    'size-bytes': dict(name=b'', flags=ALL, size=0x7FF0),
    'too-long': dict(name=b'', flags=ALL, size=0x7FF1),
    'pack-error': dict(name=b'', flags=ALL, size=200, err=-5),
}
