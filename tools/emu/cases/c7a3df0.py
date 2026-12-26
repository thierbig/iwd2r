"""CNetworkWindow::TimeoutCall (exe 0x7A3DF0) - void thiscall(): what a window does
when its time has come.

  0x7A3DFE  the outstanding frame's timer (later than, not equal): its number, bytes
            1 and 2 of the data, is sent again
  0x7A3E42  the acknowledge timer (exactly 1; reached): an acknowledge goes out
  0x7A3E5B  nothing sent for 200 ms: an acknowledge too, not to this machine's own
            player; the timer starts again
  0x7A3EB3  the next event: now if something happened, else the earlier timer that
            is set, else never
"""
import struct

import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetworkWindow::TimeoutCall', 'TimeoutCall', 0x7A3DF0,
    ('map', '?TimeoutCall@CNetworkWindow@@QAEXXZ'), net_model.extra('framesend'))

LATER = 0x7FFFFFFF
SETS = {
    'nothing': dict(),
    'frame-due': dict(out=999),
    'frame-now': dict(out=1000),
    'frame-later': dict(out=LATER),
    'frame-flag-2': dict(out=999, outset=2),
    'frame-flag-2-later': dict(out=LATER, outset=2),
    'ack-due': dict(ack=999),
    'ack-now': dict(ack=1000),
    'ack-later': dict(ack=LATER),
    'ack-flag-2': dict(ack=999, ackset=2),
    'both-frame-first': dict(out=5000, ack=6000),
    'both-ack-first': dict(out=6000, ack=5000),
    'both-same': dict(out=6000, ack=6000),
    'both-due': dict(out=1, ack=1, quiet=1),
    'quiet-due': dict(quiet=999),
    'quiet-now': dict(quiet=1000),
    'quiet-self': dict(quiet=1, player=1),
    'quiet-hidden-player': dict(quiet=1, hidden=1),
    'quiet-wraps': dict(quiet=1, ticks=(0xFFFFFFFF - 100, 0)),
    'happened-before': dict(happened=1),
    'happened-2': dict(happened=2),
    'clock-runs': dict(out=1005, ack=1015, quiet=1025, ticks=(1000, 10)),
    'clock-runs-late': dict(out=999, ack=1010, quiet=1019, ticks=(1000, 10)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0, [])
    w = net_model.Net(lib_model.Lib(m, side, addrs), pe, addrs, inp.get('ticks', (1000, 0)))
    player = inp.get('player', 3)
    m.this_addr = win = w.window(player)
    w.p8(win + 3, player)
    w.p8(w.net + 0x766 + player, inp.get('hidden', 0))
    w.p32(win + 0x16, w.data(b'\x00\x81\xF2rest'))
    w.p8(win + 0x66, inp.get('outset', int('out' in inp)))
    w.p32(win + 0x68, inp.get('out', 0x55))
    w.p8(win + 0x7A, inp.get('ackset', int('ack' in inp)))
    w.p32(win + 0x76, inp.get('ack', 0x66))
    w.p32(win + 0x84, inp.get('quiet', 0xFFFFFFF0))
    w.p8(win + 0x7B, inp.get('happened', 0))
    w.p32(win + 0x7C, 0x12121212)
    w.stub('framesend')
    w.snapshot()
    return m
