"""CNetwork::FetchSpecificMessage (exe 0x7A8060) - BYTE* thiscall(const CString&
player, BYTE type, BYTE subtype, DWORD& size): the next message of one kind.

  0x7A8070  the player by name: visible ones only, not the empty name
  0x7A80D3  its window open (exactly 1) with such a message (0x7A2370, exactly 1)
  0x7A80F3  the message leaves the queue; its size goes to the caller's `size`,
            which ours used to leave alone
  0x7A8126  a compressed one is unpacked, which changes the size again, and the
            packed data freed
"""
import struct

import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetwork::FetchSpecificMessage', 'FetchSpecificMessage', 0x7A8060,
    ('map', '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z'),
    net_model.extra('checkspec', 'removespec', 'uncompress'), returns='u32')

SETS = {
    'plain': dict(),
    'packed': dict(packed=1),
    'packed-ff': dict(packed=0xFF),
    'first-player': dict(name=b'P0'),
    'last-player': dict(name=b'P5'),
    'unknown': dict(name=b'nobody'),
    'other-case': dict(name=b'p3'),
    'empty-name': dict(name=b'', names=(b'',) * 6),
    'hidden': dict(visible=0),
    'same-name': dict(names=(b'x', b'P3', b'P3', b'P3', b'', b'')),
    'shut': dict(flag=0),
    'flag-2': dict(flag=2),
    'none': dict(answer=0),
    'answer-2': dict(answer=2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    size = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0,
                [('sPlayerName', blk_alloc(4), 4, 'ref'), ('type', blk_alloc(4), 4, 'val'),
                 ('subtype', blk_alloc(4), 4, 'val'), ('dwSize', size, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    w = net_model.Net(lib, pe, addrs)
    m.this_addr = w.net
    m.set_arg('sPlayerName', 0, struct.pack('<I', lib.new_chars(inp.get('name', b'P3'))))
    m.set_arg('type', 0, struct.pack('<I', 0x5A5A5A4D))
    m.set_arg('subtype', 0, struct.pack('<I', 0x5A5A5A42))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xABCDABCD))
    names = inp.get('names', [b'P%d' % i for i in range(6)])
    for i in range(6):
        w.p32(w.net + 0x736 + 4 * i, lib.new_chars(names[i]))
        w.p8(w.net + 0x766 + i, inp.get('visible', 1))
        w.p8(w.window(i), inp.get('flag', 1))

    def remove(a):
        w.p32(a[3], 0x11)
        w.p32(a[4], 0x22)
        w.p32(a[5], 0x33)
        w.p8(a[6], inp.get('packed', 0))
        return w.data(b'packed')

    def unpack(a):
        w.p32(a[2], lib.u32(a[2]) + 0x100)
        return w.data(b'plain')

    w.stub('checkspec', inp.get('answer', 1))
    w.stub('removespec', remove, lambda a: [w.name(a[0]), hex(a[1] & 0xFF), hex(a[2] & 0xFF)])
    w.stub('uncompress', unpack, lambda a: [w.name(a[0]), w.name(a[1]), hex(lib.u32(a[2]))])
    # the queue's answer is stored by a stub, which the write log does not see
    m.at_end.append(lambda: ['size', [hex(lib.u32(size))]])
    w.snapshot()
    return m
