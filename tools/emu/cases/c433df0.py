"""CBaldurMessage::SendDialogRequestToServer (exe 0x433DF0) - BOOLEAN thiscall(BOOLEAN
test): may this machine open a dialog?  Asked again every update until the answer
is there.

  0x433E24  no session: nothing pending, 0
  0x433E3B  the host decides alone: not while paused, not in dialog modes 0x182 and
            0x502 (0); a dialog held by somebody gives the byte 0x84CF57; else the
            host takes it, with an answer "yes" kept for five updates (1)
  0x433F00  a client without a host name: 0
  0x433F5E  a client's first call sends the request and returns the byte 0x84CF56,
            "pending"; so does every call until a reply is there (0x434058)
  0x434015  a reply that was kept is given once
  0x43408F  a reply in the queue is taken: its value (byte 3) for a client in a
            session, else 0; the kept-reply flag ends as 0 and the message is freed
"""
import struct

import lib_model
import msg_model

CASE = msg_model.message(
    0, 'CBaldurMessage::SendDialogRequestToServer', 'SendDialogRequestToServer', 0x433DF0,
    ('map', '?SendDialogRequestToServer@CBaldurMessage@@QAEEE@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), **msg_model.STATIC,
     **msg_model.extra('send', 'peek', 'fetch')}, returns='u8')

SETS = {
    'closed': dict(open_=0),
    'host-takes': dict(host=1),
    'host-paused': dict(host=1, paused=1),
    'host-mode-182': dict(host=1, mode=0x182),
    'host-mode-502': dict(host=1, mode=0x502),
    'host-held': dict(host=1, held=1),
    'host-held-other-byte': dict(host=1, held=2),
    'host-pending': dict(host=1, pending=1),
    'client-first': dict(test=1),
    'client-first-0': dict(test=0),
    'client-no-host': dict(hostname=None, pending=1),
    'client-host-unnamed': dict(hostname=b''),
    'client-kept-yes': dict(pending=1, returned=1, value=1),
    'client-kept-no': dict(pending=1, returned=1, value=0),
    'client-kept-other-byte': dict(pending=1, returned=2, value=1),
    'client-waits': dict(pending=1, peek=0),
    'client-reply-yes': dict(pending=1, reply=1),
    'client-reply-no': dict(pending=1, reply=0),
    'client-reply-held': dict(pending=1, reply=0x57),
    'client-reply-closed': dict(pending=1, reply=1, closes=(0x1032, 0)),
    'client-reply-now-host': dict(pending=1, reply=1, closes=(0x1033, 1)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0,
                [('bTest', blk_alloc(4), 4, 'val')])
    m.set_arg('bTest', 0, struct.pack('<I', 0x7700 | inp.get('test', 1)))
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    m.this_addr = this = w.block('messages', 0xF0, fill=31)
    for off, key in ((0xD3, 'pending'), (0xD4, 'returned'), (0xD5, 'value')):
        w.p8(this + off, inp.get(key, 0))
    world = w.block('world', 0x1200)
    w.p32(w.chitin + 0x1C88, world)
    w.p32(world + 0x13E, inp.get('paused', 0))
    w.p32(w.game + 0x43E2, inp.get('mode', 0x33))
    w.p32(w.game + 0x1C50, 0x99999999)
    w.p32(w.game + 0x1C54, 0x88888888)
    w.p8(w.game + 0x1C58, inp.get('held', 0))
    w.session(**{k: inp[k] for k in ('open_', 'host', 'hostname') if k in inp})
    w.send()
    text = lambda a: [a[0] == w.chitin + 0x952, lib.get(a[1]), hex(a[2] & 0xFF), hex(a[3] & 0xFF)]
    w.stub('peek', inp.get('peek', 1), text)

    def fetch(a):
        if 'closes' in inp:
            w.p8(w.chitin + inp['closes'][0], inp['closes'][1])
        reply = lib.m_new(m, [8])[0]
        m.uc.mem_write(reply, bytes([1, 2, 3, inp.get('reply', 1), 5]))
        w.p32(a[4], 4)
        return reply

    w.stub('fetch', fetch, text)
    w.snapshot()
    return m
