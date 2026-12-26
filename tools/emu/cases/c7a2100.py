"""0x7A2100 CNetworkWindow::CheckIncomingQueue.

Is a whole message waiting at the head of the incoming queue?  An empty queue
gives FALSE without taking the lock.  "MG" at +10 is a whole message: TRUE.
"JM" starts a fragmented one: its big-endian count is folded with *signed*
bytes (`movsx` 0x7A218F) and the queue must hold that many entries from the
head on.  Anything else is the misorder report, UtilAssert line 541.

`jm-128` and `jm-384` pin the sign extension: 0x0080 reads as -128 (never
complete) and 0x0180 as 128.  Ours read the bytes unsigned.
"""
import netqueue_fixture as nq

CASE = {
    'name': 'CNetworkWindow::CheckIncomingQueue',
    'short': 'whole message at the head of the incoming queue',
    'exe': 0x7A2100,
    'ours': ('map', '?CheckIncomingQueue@CNetworkWindow@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': nq.SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': nq.EXTRA,
}

MG, JB = nq.mg(b'hello'), nq.jb(b'more')


def queue(*messages):
    return [(0x100 + i, 0x200 + i, m, b'') for i, m in enumerate(messages)]


SETS = {
    'empty': dict(queue=[]),
    'whole': dict(queue=queue(MG)),
    'whole-then-more': dict(queue=queue(MG, JB, MG)),
    'jm-complete': dict(queue=queue(nq.jm(3, b'abc'), JB, JB)),
    'jm-and-next': dict(queue=queue(nq.jm(2, b'abc'), JB, MG)),
    'jm-short': dict(queue=queue(nq.jm(3, b'abc'), JB)),
    'jm-alone': dict(queue=queue(nq.jm(1, b'abc'))),
    'jm-zero': dict(queue=queue(nq.jm(0, b'abc'))),
    'jm-128': dict(queue=queue(nq.jm(0x80, b'abc'), JB), extend=126),
    'jm-384': dict(queue=queue(nq.jm(0x180, b'abc'), JB), extend=126),
    'jm-257': dict(queue=queue(nq.jm(0x101, b'abc'), JB), extend=126),
    'fragment-first': dict(queue=queue(JB, MG)),
    'unknown': dict(queue=queue(nq.mg(b'abc').replace(b'MG', b'MX'))),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(nq.SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, nq.SIZE, [])
    nq.plant(m, side, addrs, this, inp['queue'], extend=inp.get('extend', 0))
    return m
