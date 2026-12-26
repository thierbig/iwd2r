"""CNetwork::FetchMessage (exe 0x7A7F20) - BYTE* thiscall(INT& from, INT& to, DWORD&
size): the next message for this machine.

  0x7A7F29  the system window first: its messages come from -1
  0x7A7FAB  then the windows of players 0..5 that have a player and are open (both
            flags exactly 1)
  0x7A7F8B  a compressed one is unpacked (0x7A86E0) and the packed data freed
  0x7A7FE1  nothing: NULL, and the three results untouched
"""
import struct

import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetwork::FetchMessage', 'FetchMessage', 0x7A7F20,
    ('map', '?FetchMessage@CNetwork@@QAEPAEAAH0AAI@Z'),
    net_model.extra('checkin', 'removein', 'uncompress'), returns='u32')

SETS = {
    'nothing': dict(),
    'system': dict(has=(None, 1)),
    'system-packed': dict(has=(None,), packed=1),
    'system-shut': dict(has=(None, 1), shut=(None,)),
    'system-flag-2': dict(has=(None, 1), flag=2, flagged=(None,)),
    'system-check-2': dict(has=(None, 1), answer=2),
    'player': dict(has=(3, 4)),
    'player-packed': dict(has=(5,), packed=1),
    'player-packed-ff': dict(has=(0,), packed=0xFF),
    'player-gone': dict(has=(0, 4), gone=(0,)),
    'player-shut': dict(has=(0, 4), shut=(0,)),
    'player-flag-2': dict(has=(0, 4), flag=2, flagged=(0,)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    args = ('nMsgFrom', 'nMsgTo', 'dwSize')
    cells = [blk_alloc(4) for _ in args]
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0,
                [(n, cell, 4, 'ref') for n, cell in zip(args, cells)])
    w = net_model.Net(lib_model.Lib(m, side, addrs), pe, addrs)
    m.this_addr = w.net
    for n in args:
        m.set_arg(n, 0, struct.pack('<I', 0xABCDABCD))
    w.p32(w.net + 0x78A, 4)
    where = {w.window(i): i for i in (None, *range(6))}
    for win, i in where.items():
        flag = inp.get('flag', 1) if i in inp.get('flagged', (i,)) else 1
        w.p8(win, 0 if i in inp.get('shut', ()) else flag)
        if i in inp.get('gone', ()):
            w.p32(w.net + 0x74E + 4 * i, 0)

    def remove(a):
        w.p32(a[1], 0x11)
        w.p32(a[2], 0x22)
        w.p32(a[3], 0x33)
        w.p8(a[4], inp.get('packed', 0))
        return w.data(b'packed')

    def unpack(a):
        w.p32(a[2], w.lib.u32(a[2]) + 0x100)
        return w.data(b'plain')

    w.stub('checkin', lambda a: inp.get('answer', 1) if where.get(a[0]) in inp.get('has', ())
           and a[0] in where else 0)
    w.stub('removein', remove, lambda a: [w.name(a[0])])
    w.stub('uncompress', unpack, lambda a: [w.name(a[0]), w.name(a[1]), hex(w.lib.u32(a[2]))])
    # the queue's answer is stored by a stub, which the write log does not see
    m.at_end.append(lambda: ['results', [hex(w.lib.u32(cell)) for cell in cells]])
    w.snapshot()
    return m
