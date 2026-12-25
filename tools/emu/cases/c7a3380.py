"""0x7A3380 CNetworkWindow::RemoveFromIncomingQueueSpecific(type, subtype,
from&, to&, size&, compressed&).

Walks the incoming queue like 0x7A2370 and takes the first message of the type
out of it.

"MG" hit (0x7A3536): size = entry - 12, but the copy starts 24 bytes into the
entry (`add ebp,edi` 0x7A3418, then `lea esi,[edx+ebp]` 0x7A3588 adds the header
again).  The result lacks the first 12 bytes of the body and ends in 12 bytes
read past the entry.  Ours keeps the result and puts zeros there instead of
reading out of bounds; the sets have zeros after the entry, so the two agree.

"JM" (0x7A3460): from/to are stored even when the type differs.  A hit adds up
the pieces from its own position (no extra bytes per piece), wants "JB" on each
later one (else the misorder report, line 2049), and joins them; not enough
pieces gives NULL.  A miss steps over its pieces, and the end of the queue on
the way ends the search (0x7A34F4).

Ours added SPEC_MSG_HEADER_LENGTH (3) to the size for every piece, tested the
first piece against "JB" because the position never moved, and stepped past the
end of the queue on an incomplete message of another type.
"""
import netqueue_fixture as nq

CASE = {
    'name': 'CNetworkWindow::RemoveFromIncomingQueueSpecific',
    'short': 'take one type of message out of the incoming queue',
    'exe': 0x7A3380,
    'ours': ('map', '?RemoveFromIncomingQueueSpecific@CNetworkWindow@@QAEPAEEEAAI00AAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': nq.SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {**nq.EXTRA, **nq.REMOVERS},
}

T, U = 0x4D, 0x8A                       # the type and subtype looked for
HIT, OTHER = bytes([0xFF, T, U]) + b'payload', bytes([0xFF, T, 0x11]) + b'payload'
LONG = b' 0123456789 abcdefghijklmnopqrstuvwxyz'
JB = nq.jb(b'the next piece')


def queue(*messages):
    return dict(queue=[(0x100 + i, 0x200 + i, m, b'') for i, m in enumerate(messages)],
                type=T, subtype=U)


SETS = {
    'empty': queue(),
    'whole-short': queue(nq.mg(HIT)),
    'whole-long': queue(nq.mg(HIT + LONG, 1)),
    'whole-middle': queue(nq.mg(OTHER + LONG), nq.mg(HIT + LONG), nq.mg(OTHER + LONG)),
    'whole-last': queue(nq.mg(OTHER + LONG), JB, nq.mg(HIT + LONG)),
    'none': queue(nq.mg(OTHER + LONG), nq.mg(bytes([0xFE, T, U]) + LONG),
                  nq.mg(bytes([0xFF, 0x11, U]) + LONG)),
    'one-piece': queue(nq.jm(1, HIT, 1)),
    'three-pieces': queue(nq.jm(3, HIT, 9), nq.jb(b'2nd', 1), JB),
    'pieces-middle': queue(nq.mg(OTHER + LONG), nq.jm(2, HIT), JB, nq.mg(HIT)),
    'incomplete': queue(nq.jm(3, HIT), JB),
    'no-pieces': queue(nq.jm(0, HIT)),
    'count-unsigned': queue(nq.jm(0x80, HIT), JB),
    'piece-misordered': queue(nq.jm(3, HIT), JB, nq.mg(HIT)),
    'other-pieces-then-whole': queue(nq.jm(3, OTHER), JB, JB, nq.mg(HIT + LONG)),
    'other-pieces-only': queue(nq.jm(2, OTHER), JB),
    'other-incomplete': queue(nq.jm(3, OTHER), JB),
    'other-alone': queue(nq.jm(2, OTHER)),
    'other-hides-whole': queue(nq.jm(2, OTHER), nq.mg(HIT + LONG)),
    'other-no-pieces': queue(nq.jm(0, OTHER), nq.mg(HIT + LONG)),
    'body-holds-jm': queue(nq.mg(OTHER + b'JM\x00\x01\x00\x09' + HIT + LONG)),
}


def build(side, inp, pe, addrs, ctx):
    return nq.remover(side, inp, pe, addrs, CASE, ('type', 'subtype'))
