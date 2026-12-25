"""CNetworkWindow::ReceiveCall (exe 0x7A3B50) - void thiscall(BYTE* data, DWORD
size): one frame of the sliding-window protocol has arrived.

  0x7A3B7D  kind 3: straight to the incoming queue (0x7A1F50)
  0x7A3BE1  kind 0: an unexpected frame asks for the expected one once; a frame
            inside the window (0x7A3C04, over the wrap of the word counters too) is
            queued, the two counters go on and the acknowledge timer starts
            (0x7A3CCD, 0 beyond the last tick count)
  0x7A3CF3  kind 2: the frame after the acknowledged one is sent again if it is
            still outstanding
  0x7A3D41  every kind but 3 acknowledges: outstanding frames up to it are freed
  0x7A3DB7  the player's timeout, 25 seconds; data that was not queued is freed
"""
import struct

import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetworkWindow::ReceiveCall', 'ReceiveCall', 0x7A3B50,
    ('map', '?ReceiveCall@CNetworkWindow@@QAEXPAEI@Z'), net_model.extra('addincoming', 'framesend'))

SETS = {
    'raw': dict(kind=3),
    'raw-player-not-visible': dict(kind=3, hidden=1),
    'expected': dict(kind=0),
    'expected-player-not-visible': dict(kind=0, hidden=1),
    'expected-no-nak': dict(kind=0, nak=0),
    'early': dict(kind=0, frame=9),
    'early-already-asked': dict(kind=0, frame=9, nak=0),
    'late': dict(kind=0, frame=4),
    'arrived-already': dict(kind=0, arrived=1),
    'wide-window': dict(kind=0, frame=7, far=10),
    'wrap-expected': dict(kind=0, frame=0xFFFF, expected=0xFFFF, far=0),
    'wrap-after': dict(kind=0, frame=0, expected=0xFFFF, far=2),
    'wrap-far': dict(kind=0, frame=0xFFFE, expected=0xFFFE, far=0xFFFF),
    'ack-timer-late': dict(kind=0, timeout=0xFFFFFFFF - 1024 - 1000 + 1),
    'ack-timer-last': dict(kind=0, timeout=0xFFFFFFFF - 1024 - 1000),
    'ack-frees': dict(kind=1, ack=3),
    'ack-frees-with-frame': dict(kind=0, ack=3),
    'ack-old': dict(kind=1, ack=2),
    'ack-ahead': dict(kind=1, ack=4),
    'ack-no-buffer': dict(kind=1, ack=3, out=None),
    'ack-two': dict(kind=1, ack=4, next=5),
    'ack-wrap': dict(kind=1, ack=0xFFFF, first=0xFFFF, next=0),
    'ack-wrap-two': dict(kind=1, ack=0, first=0xFFFF, next=1),
    'nak-again': dict(kind=2, ack=2),
    'nak-not-outstanding': dict(kind=2, ack=3),
    'nak-wrap': dict(kind=2, ack=0xFFFF, first=0, next=1),
    'nak-0x7fff': dict(kind=2, ack=0x7FFF, first=0x8000, next=0x8001),
    'other-kind': dict(kind=0x80, ack=3),
    'player-timeout-wraps': dict(kind=1, ack=2, ticks=(0xFFFFFFFF - 20000, 1)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0,
                [(n, blk_alloc(4), 4, 'val') for n in ('pData', 'dwSize')])
    w = net_model.Net(lib_model.Lib(m, side, addrs), pe, addrs, inp.get('ticks', (1000, 0)))
    m.this_addr = win = w.window(3)
    w.p8(win + 3, 3)
    w.p8(w.net + 0x766 + 3, inp.get('hidden', 0))
    for off, key, default in ((4, 'first', 3), (6, 'next', 4), (8, 'expected', 5), (0xA, 'far', 6)):
        w.p16(win + off, inp.get(key, default))
    w.p16(win + 0x6E, 2)
    w.p8(win + 0x66, 1)
    w.p32(win + 0x68, 0x777)
    w.p8(win + 0x6C, inp.get('arrived', 0))
    w.p8(win + 0x70, inp.get('nak', 1))
    w.p32(win + 0x72, inp.get('timeout', 3200))
    out = inp.get('out', b'outgoing')
    w.p32(win + 0x16, w.data(out) if out else 0)
    w.p32(win + 0x1A, 8)
    frame, ack = inp.get('frame', inp.get('expected', 5)), inp.get('ack', 2)
    data = w.data(struct.pack('>BHH', inp['kind'], frame, ack) + b'the body')
    m.set_arg('pData', 0, struct.pack('<I', data))
    m.set_arg('dwSize', 0, struct.pack('<I', 13))
    w.stub('addincoming')
    w.stub('framesend')
    w.snapshot()
    return m
