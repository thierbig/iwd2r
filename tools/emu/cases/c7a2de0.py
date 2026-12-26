"""0x7A2DE0 CNetworkWindow::RemoveFromIncomingQueue(from&, to&, size&, compressed&).

Takes the message at the head of the incoming queue and returns its body in a
new block.  "MG": the entry minus its 12-byte header.  "JM": a first loop
(0x7A2F50) adds up the sizes of the pieces, reading the entry *at the current
position* each time, minus 16 bytes for the first and 12 for the others, which
must be "JB" (else the misorder report, line 1673); when the count (unsigned
bytes, 0x7A2F16) is in the queue a second loop takes the pieces out and joins
their bodies, otherwise the result is NULL and the queue stays as it was.  "JB"
at the head is the report of line 1807; any other prefix gives NULL.  The byte
at +5 of the first piece is the compressed flag.

Ours read the head entry on every pass of the first loop, so any message of two
or more pieces ran into the misorder report.

new, delete and the locks are recorded; the results, the queue and the returned block are the final state.
"""
import netqueue_fixture as nq

CASE = {
    'name': 'CNetworkWindow::RemoveFromIncomingQueue',
    'short': 'take the message at the head of the incoming queue',
    'exe': 0x7A2DE0,
    'ours': ('map', '?RemoveFromIncomingQueue@CNetworkWindow@@QAEPAEAAI00AAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': nq.SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {**nq.EXTRA, **nq.REMOVERS},
}


def queue(*messages):
    return dict(queue=[(0x100 + i, 0x200 + i, m, b'') for i, m in enumerate(messages)])


SETS = {
    'empty': queue(),
    'whole': queue(nq.mg(b'hello world')),
    'whole-compressed': queue(nq.mg(b'hello world', 1), nq.mg(b'next')),
    'whole-no-body': queue(nq.mg(b'')),
    'one-piece': queue(nq.jm(1, b'only piece')),
    'two-pieces': queue(nq.jm(2, b'first piece'), nq.jb(b'and second')),
    'three-pieces': queue(nq.jm(3, b'first piece', 7), nq.jb(b'2nd', 1), nq.jb(b'the third piece'),
                          nq.mg(b'next')),
    'incomplete': queue(nq.jm(3, b'first piece'), nq.jb(b'and second')),
    'no-pieces': queue(nq.jm(0, b'first piece')),
    'count-unsigned': queue(nq.jm(0x80, b'first piece'), nq.jb(b'and second')),
    'piece-misordered': queue(nq.jm(3, b'first piece'), nq.jb(b'and second'), nq.mg(b'third')),
    'second-misordered': queue(nq.jm(2, b'first piece'), nq.jm(2, b'another')),
    'fragment-first': queue(nq.jb(b'a stray piece'), nq.mg(b'next')),
    'unknown': queue(nq.mg(b'hello').replace(b'MG', b'MX')),
}


def build(side, inp, pe, addrs, ctx):
    return nq.remover(side, inp, pe, addrs, CASE, ())
