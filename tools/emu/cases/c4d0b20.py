"""0x4D0B20 CGameSpy::sub_4D0B20

socket / ioctlsocket / closesocket are import cells in the exe and the
platform wrappers of platform/win32_api.h in ours; both are replaced, and
their arguments (the FIONBIO argument by its value) go into the compared
stream.  Exactly 1 asks for a datagram socket; a failed socket or a failed
switch to non-blocking returns 0 and leaves the out parameter alone.
"""
import struct

CASE = {
    'name': 'CGameSpy::sub_4D0B20',
    'short': 'CGameSpy::sub_4D0B20',
    'exe': 0x4D0B20,
    'ours': ('map', '?sub_4D0B20@CGameSpy@@QAEEPAIE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'socket_orig': 0x847570,
        'socket_ours': ('map', '?socket@@YAIHHH@Z'),
        'ioctlsocket_orig': 0x84756C,
        'ioctlsocket_ours': ('map', '?ioctlsocket@@YAHIJPAK@Z'),
        'closesocket_orig': 0x847568,
        'closesocket_ours': ('map', '?closesocket@@YAHI@Z'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import byte_arg, make
    m, _ = make(CASE, side, pe, addrs, ctx, {0: bytes([inp['started']])},
                args=[('pSocket', b'\xA5' * 4), ('bDatagram', byte_arg(inp['datagram']))])
    conv = 'stdcall' if side == 'orig' else 'cdecl'

    def fake(name, nargs, ret, deref=None):
        def action(mm, raw):
            rec = ['%#x' % a for a in raw]
            if deref is not None:
                rec[deref] = '*%#x' % struct.unpack('<I', mm.uc.mem_read(raw[deref], 4))[0]
            return ret, rec
        m.add_stub({'name': name, 'addr': addrs[name + '_' + side], 'conv': conv,
                    'kind': 'iat' if side == 'orig' else 'code', 'nargs': nargs,
                    'pop': 4 * nargs if side == 'orig' else 0, 'action': action})
    fake('socket', 3, inp['sock'])
    fake('ioctlsocket', 3, inp['ioctl'], deref=2)
    fake('closesocket', 1, 0)
    return m


SETS = {
    'not-started': dict(started=0, datagram=0, sock=0x55, ioctl=0),
    'stream':      dict(started=1, datagram=0, sock=0x55, ioctl=0),
    'datagram':    dict(started=1, datagram=1, sock=0x56, ioctl=0),
    'two':         dict(started=1, datagram=2, sock=0x57, ioctl=0),
    'no-socket':   dict(started=1, datagram=0, sock=-1, ioctl=0),
    'ioctl-fails': dict(started=1, datagram=1, sock=0x58, ioctl=-1),
}
