"""0x7A2510 CNetworkWindow::CheckOutgoingQueueForAppendableMsgs(dwSize).

TRUE when the head of the outgoing queue (+0x4A) is a one-piece "JM" message
with room left: 16 < its size < dwSize (both unsigned, `jbe` 0x7A253C and `jb`
0x7A2542), "JM" at +10, count bytes 0 and 1 at +12 and +13 (0x7A2569,
0x7A257E).  No lock and no call.
"""
import struct

import netqueue_fixture as nq

CASE = {
    'name': 'CNetworkWindow::CheckOutgoingQueueForAppendableMsgs',
    'short': 'room in the message at the head of the outgoing queue',
    'exe': 0x7A2510,
    'ours': ('map', '?CheckOutgoingQueueForAppendableMsgs@CNetworkWindow@@QAEEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': nq.SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': nq.EXTRA,
}


def head(message, limit=0x400, *rest):
    return dict(queue=[(1, 2, m, b'') for m in (message, *rest)], limit=limit)


ONE = nq.jm(1, b'abcd')                 # 20 bytes
SETS = {
    'empty': dict(queue=[], limit=0x400),
    'room': head(ONE),
    'room-by-one': head(ONE, 21),
    'exactly-full': head(ONE, 20),
    'over': head(ONE, 19),
    'limit-is-unsigned': head(ONE, 0xFFFFFFFF),
    'header-only': head(nq.jm(1, b'')),
    'header-and-one': head(nq.jm(1, b'a')),
    'whole-message': head(nq.mg(b'\x00\x01abcd')),
    'later-fragment': head(nq.jb(b'\x00\x01abcd')),
    'two-pieces': head(nq.jm(2, b'abcd')),
    'count-high-byte': head(nq.jm(0x101, b'abcd')),
    'count-zero': head(nq.jm(0, b'abcd')),
    'only-the-head': head(nq.jm(2, b'abcd'), 0x400, ONE),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(nq.SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, nq.SIZE,
                [('limit', blk_alloc(4), 4, 'val')])
    m.set_arg('limit', 0, struct.pack('<I', inp['limit']))
    nq.plant(m, side, addrs, this, inp['queue'], 'out')
    return m
