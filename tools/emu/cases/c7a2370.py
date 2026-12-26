"""0x7A2370 CNetworkWindow::CheckIncomingQueueSpecific(type, subtype).

Walks the incoming queue for a complete message whose body starts 0xFF, type,
subtype.  A whole message ("MG") matches on its body at +12.  The first piece of
a fragmented one ("JM") matches on its body at +16 and then its count, folded
with signed bytes (0x7A2440), must be in the queue counting from that piece
itself (0x7A24BD); a fragmented message that does not match is stepped over
(0x7A2485).  A whole message that does not match is still tested for "JM", ten
bytes into its body (0x7A2413 uses the moved pointer): `body-holds-jm`.

Ours counted the pieces from the entry after the first one, so a message whose
last piece was the last entry of the queue was never complete.
"""
import netqueue_fixture as nq

CASE = {
    'name': 'CNetworkWindow::CheckIncomingQueueSpecific',
    'short': 'a complete message of one type in the incoming queue',
    'exe': 0x7A2370,
    'ours': ('map', '?CheckIncomingQueueSpecific@CNetworkWindow@@QAEEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': nq.SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': nq.EXTRA,
}

T, U = 0x4D, 0x8A                       # the type and subtype looked for
HIT, OTHER = bytes([0xFF, T, U]) + b'payload', bytes([0xFF, T, 0x11]) + b'payload'
JB = nq.jb(b'the next piece')


def queue(*messages):
    return [(0x100 + i, 0x200 + i, m, b'') for i, m in enumerate(messages)]


SETS = {
    'empty': dict(queue=[]),
    'whole': dict(queue=queue(nq.mg(HIT))),
    'whole-second': dict(queue=queue(nq.mg(OTHER + b'0123456789abcdef'), nq.mg(HIT))),
    'other-subtype': dict(queue=queue(nq.mg(OTHER + b'0123456789abcdef'))),
    'other-type': dict(queue=queue(nq.mg(bytes([0xFF, 0x11, U]) + b'0123456789abcdef'))),
    'no-flag': dict(queue=queue(nq.mg(bytes([0xFE, T, U]) + b'0123456789abcdef'))),
    'jm-complete': dict(queue=queue(nq.jm(3, HIT), JB, JB)),
    'jm-alone': dict(queue=queue(nq.jm(1, HIT))),
    'jm-and-next': dict(queue=queue(nq.jm(2, HIT), JB, nq.mg(OTHER))),
    'jm-short': dict(queue=queue(nq.jm(3, HIT), JB)),
    'jm-second': dict(queue=queue(nq.mg(OTHER + b'0123456789abcdef'), nq.jm(2, HIT), JB)),
    'jm-zero': dict(queue=queue(nq.jm(0, HIT))),
    'jm-128': dict(queue=queue(nq.jm(0x80, HIT), JB), extend=126),
    'jm-384': dict(queue=queue(nq.jm(0x180, HIT), JB), extend=126),
    'jm-other-then-whole': dict(queue=queue(nq.jm(3, OTHER), JB, JB, nq.mg(HIT))),
    'jm-other-incomplete': dict(queue=queue(nq.jm(3, OTHER), JB)),
    'jm-other-hides-whole': dict(queue=queue(nq.jm(3, OTHER), nq.mg(HIT), JB)),
    'jm-other-zero': dict(queue=queue(nq.jm(0, OTHER), nq.mg(HIT))),
    'fragments-skipped': dict(queue=queue(JB, JB, nq.mg(HIT))),
    'body-holds-jm': dict(queue=queue(nq.mg(OTHER + b'JM\x00\x01\x00\x09' + HIT))),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(nq.SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, nq.SIZE,
                [(n, blk_alloc(4), 4, 'val') for n in ('type', 'subtype')])
    m.set_arg('type', 0, bytes([T]) + b'\xCC\xCC\xCC')
    m.set_arg('subtype', 0, bytes([U]) + b'\xCC\xCC\xCC')
    nq.plant(m, side, addrs, this, inp['queue'], extend=inp.get('extend', 0))
    return m
